"""Propositions de Claude : répartition de l'équipement et composition d'équipe pour un combat."""

import json

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import Chapter, Route
from app.routers.common import get_route
from app.routers.equipment import _check, _current, save_equipment
from app.schemas import Loadout
from app.services.claude import (
    EQUIPMENT_SCHEMA,
    GAME_RULES,
    SYSTEM,
    TEAM_SCHEMA,
    Proposer,
    ProposerUnavailable,
    get_proposer,
)
from app.services.ranks import is_magic

router = APIRouter(prefix="/routes/{route_id}/proposals", tags=["propositions de Claude"])

FOES = {"cav": "Cavalerie", "arm": "Armures", "vol": "Volants", "mag": "Mages", "arc": "Archers",
        "mort": "Morts-vivants", "bete": "Bêtes", "boss": "Boss coriace"}


def _proposer() -> Proposer:
    try:
        return get_proposer()
    except ProposerUnavailable as e:
        raise HTTPException(503, str(e)) from e


def _ask(proposer: Proposer, messages, name, schema) -> dict:
    try:
        return proposer.complete_json(SYSTEM, messages, name, schema)
    except ProposerUnavailable as e:
        raise HTTPException(502, str(e)) from e


def _members(route: Route, absent: set[str] | None = None) -> list[dict]:
    current = _current(route)
    out = []
    for m in sorted(route.roster, key=lambda m: m.position):
        name = m.character.name
        if absent and name in absent:
            continue
        out.append({
            "perso": name,
            "classe": m.class_name, "niveau": m.level, "monture": m.mount,
            "rangs": {r.skill: r.rank for r in m.ranks},
            "armes_de_la_classe": sorted(w.weapon_type for w in m.class_weapons) or "non renseigné",
            "croissance_magie": m.character.mag_growth, "croissance_resistance": m.character.res_growth,
            "plan_de_classes": m.plan, "statut": m.deploy,
            "equipement_actuel": current[name].model_dump(),
        })
    return out


def _convoy(route: Route) -> list[dict]:
    return [{"nom": i.name, "categorie": i.category, "rang": i.rank or "", "quantite": i.quantity,
             "description": i.description or ""} for i in route.convoy]


# ------------------------------------------------------------------ équipement
class EquipmentProposal(BaseModel):
    equipment: dict[str, Loadout]
    notes: dict[str, str]
    resume: str
    warnings: list[str]
    applied: bool = False


@router.post("/equipment", response_model=EquipmentProposal)
def propose_equipment(route_id: str, apply: bool = False, session: Session = Depends(get_session),
                      proposer: Proposer = Depends(_proposer)):
    """Demande à Claude une répartition complète, la contrôle, et l'enregistre seulement si `apply=true`."""
    route = get_route(session, route_id)
    prompt = f"""Répartis l'équipement de l'armée (route « {route.label} », {route.slots} places au combat).

{GAME_RULES}
Règles de répartition :
- Équipe d'abord COMPLÈTEMENT les persos au statut "Oui", puis les "Remplaçant" avec les restes ; "Banc" = tout vide, 0 potion.
- Chaque perso porte d'abord des armes de son meilleur type ; jamais deux fois la même arme ; ses armes se complètent (principale, à distance, efficace ou magique).
- Respecte les quantités du convoi ; répartis toutes les potions, plus pour la première ligne.
- Utilise exactement les noms du convoi, ou "" pour un emplacement vide. Une phrase d'explication par perso dans "notes".

Armée : {json.dumps(_members(route), ensure_ascii=False)}
Convoi : {json.dumps(_convoy(route), ensure_ascii=False)}"""
    answer = _ask(proposer, [{"role": "user", "content": prompt}], "repartition", EQUIPMENT_SCHEMA)
    proposal = {k: Loadout(**{**Loadout().model_dump(), **(v or {})}) for k, v in (answer.get("equip") or {}).items()}
    merged = _current(route) | proposal
    if apply:
        saved = save_equipment(route_id, merged, session)
        equipment, warnings = saved.equipment, saved.warnings
    else:
        result = _check(route, merged)
        equipment = {k: Loadout(**v) for k, v in result.equipment.items()}
        warnings = result.warnings
    return EquipmentProposal(equipment=equipment, notes=answer.get("notes") or {}, resume=answer.get("resume", ""),
                             warnings=warnings, applied=apply)


# ------------------------------------------------------------------ équipe
class CounterProposal(BaseModel):
    titulaires: list[str]
    remplacants: list[str] = []
    remarque: str = ""


class TeamRequest(BaseModel):
    chapter_id: int | None = Field(default=None, description="Chapitre de l'histoire ; vide pour une quête ou une escarmouche")
    slots: int | None = Field(default=None, ge=1, le=15)
    foes: list[str] = Field(default_factory=list, description="cav, arm, vol, mag, arc, mort, bete, boss")
    goal: str = "Vaincre tous les ennemis"
    forced: list[str] = []
    absent: list[str] = []
    note: str = ""
    counter: CounterProposal | None = Field(default=None, description="Contre-proposition du joueur à revoir")


class TeamProposal(BaseModel):
    lecture: str
    titulaires: list[str]
    remplacants: list[str]
    raisons: dict[str, str]
    conseils: list[str]
    applied: bool = False


@router.post("/team", response_model=TeamProposal)
def propose_team(route_id: str, body: TeamRequest, apply: bool = False, session: Session = Depends(get_session),
                 proposer: Proposer = Depends(_proposer)):
    """Propose une équipe pour un combat. Avec `apply=true`, met à jour les statuts (Oui / Remplaçant / Banc)."""
    route = get_route(session, route_id)
    slots = body.slots or route.slots
    chapter = session.get(Chapter, body.chapter_id) if body.chapter_id else None
    if chapter and chapter.route_id != route_id:
        raise HTTPException(404, "Chapitre introuvable")
    absent = set(body.absent)
    names = [m.character.name for m in route.roster if m.character.name not in absent]
    combat = (f"chapitre {chapter.number} « {chapter.title} ». Objectif du jeu : {chapter.objective}. À retenir : {chapter.notes}"
              if chapter else "une quête, une escarmouche ou un paralogue : base-toi uniquement sur la description du joueur")
    prompt = f"""Prépare l'équipe d'un combat.
Combat : {combat}.
Objectif choisi : {body.goal}. Places : {slots}. Ennemis signalés : {", ".join(FOES.get(f, f) for f in body.foes) or "non précisé"}.
Note du joueur : {body.note or "—"}. Obligatoires : {", ".join(body.forced) or "aucun"}.

{GAME_RULES}
Règles d'équipe :
- Exactement {slots} titulaires (moins s'il n'y a pas assez de persos), dont les obligatoires. 1 à 3 remplaçants.
- Garde au moins un soigneur ; avec un seul, privilégie des persos qui se soignent seuls ou très résistants.
- Terrain : en général le sable et la forêt ralentissent les cavaliers ; les volants passent partout mais craignent les arcs.
- Contre les mages : forte croissance de Résistance. Utilise les armes efficaces du convoi contre les ennemis signalés.
- Progression : 1 ou 2 persos en retard seulement si le combat est abordable, encadrés ; la sécurité passe avant l'expérience.
- "lecture" : une phrase qui résume ta compréhension du combat. Une raison pour chaque perso choisi.

Persos disponibles : {json.dumps(_members(route, absent), ensure_ascii=False)}
Objets spéciaux du convoi : {json.dumps([i for i in _convoy(route) if "efficace" in i["description"].lower() or is_magic(i["description"])], ensure_ascii=False)}"""
    messages = [{"role": "user", "content": prompt}]
    if body.counter:
        messages += [
            {"role": "assistant", "content": json.dumps({"titulaires": body.counter.titulaires, "remplacants": body.counter.remplacants}, ensure_ascii=False)},
            {"role": "user", "content": f"Le joueur garde cette équipe pour l'instant et remarque : « {body.counter.remarque or 'vérifie et complète'} ». "
                                        "Revois la proposition ; s'il impose un perso, garde-le. Dans « lecture », dis ce que tu as changé et pourquoi."},
        ]
    answer = _ask(proposer, messages, "equipe", TEAM_SCHEMA)

    titulaires = list(dict.fromkeys(n for n in answer.get("titulaires", []) if n in names))
    for f in body.forced:
        if f in names and f not in titulaires:
            titulaires.insert(0, f)
    overflow, titulaires = titulaires[slots:], titulaires[:slots]
    remplacants = [n for n in dict.fromkeys([*answer.get("remplacants", []), *overflow]) if n in names and n not in titulaires][:3]

    if apply:
        for m in route.roster:
            n = m.character.name
            m.deploy = "Oui" if n in titulaires else "Remplaçant" if n in remplacants else "Banc"
        route.slots = slots
        session.commit()
    return TeamProposal(lecture=answer.get("lecture", ""), titulaires=titulaires, remplacants=remplacants,
                        raisons=answer.get("raisons") or {}, conseils=answer.get("conseils") or [], applied=apply)
