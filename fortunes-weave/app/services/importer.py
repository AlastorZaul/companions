"""Import des données du carnet interactif (documents de sa base : jeu/base, routes/<id>, état de la route)."""

import re
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Chapter,
    Character,
    ClassWeapon,
    ConvoyItem,
    EquipmentSlot,
    Goal,
    Recruit,
    RosterMember,
    Route,
    Training,
    WeaponRank,
)
from app.services.equipment import SPELLS

CATS = ["Épées", "Lances", "Haches", "Arcs", "Gantelets", "Écus", "Accessoires", "Potions"]
_RANK_PART = re.compile(r"^(.+?)\s+([EDCBAS]\+?)$")


def _parse_ranks(text: str | None) -> dict[str, str]:
    out = {}
    for part in (text or "").split(","):
        m = _RANK_PART.match(part.strip())
        if m:
            out[m.group(1)] = m.group(2)
    return out


def _character(session: Session, cache: dict[str, Character], name: str, game: dict) -> Character:
    if name in cache:
        return cache[name]
    c = session.scalar(select(Character).where(Character.name == name))
    if c is None:
        c = Character(name=name)
        session.add(c)
    mag, res = game.get("magGrowth", {}).get(name), game.get("resGrowth", {}).get(name)
    if mag is not None:
        c.mag_growth = mag
    if res is not None:
        c.res_growth = res
    cache[name] = c
    return c


def import_carnet(session: Session, game: dict[str, Any], route: dict[str, Any], state: dict[str, Any]) -> Route:
    """Crée (ou remplace) une route à partir des trois documents du carnet."""
    route_id = route.get("id", "cai")
    old = session.get(Route, route_id)
    if old is not None:
        session.delete(old)
        session.flush()

    r = Route(id=route_id, label=route.get("label", route_id), renown=state.get("renown"), slots=state.get("slots") or 6)
    session.add(r)
    cache: dict[str, Character] = {}

    # --- convoi : objets de base (avec retouches et suppressions) + objets ajoutés, dans l'ordre choisi
    edits, removed, qty = state.get("itemEdits", {}), state.get("removed", {}), state.get("qty", {})
    items: list[dict] = []
    for cat, name, rank, quantity, desc in route.get("convoy", []):
        if removed.get(name):
            continue
        it = {"key": name, "category": cat, "name": name, "rank": rank, "quantity": quantity, "description": desc}
        e = edits.get(name, {})
        it.update({k2: e[k1] for k1, k2 in (("name", "name"), ("cat", "category"), ("rank", "rank"), ("desc", "description")) if k1 in e})
        items.append(it)
    for name, x in state.get("extraItems", {}).items():
        if not any(i["name"] == name for i in items):
            items.append({"key": name, "category": x.get("cat"), "name": name, "rank": x.get("rank"),
                          "quantity": x.get("qty", 1), "description": x.get("desc")})
    order = state.get("itemOrder", {})
    by_name: dict[str, ConvoyItem] = {}
    for cat in CATS:
        rows = [i for i in items if i["category"] == cat]
        ref = order.get(cat, [])
        rows.sort(key=lambda i: ref.index(i["key"]) if i["key"] in ref else 1000 + items.index(i))
        for pos, i in enumerate(rows):
            ci = ConvoyItem(route=r, name=i["name"], category=cat, rank=i["rank"] or None,
                            quantity=qty.get(i["name"], i["quantity"]), description=i["description"] or None, position=pos)
            session.add(ci)
            by_name[ci.name] = ci

    # --- armée : équipe de départ + recrues recrutées
    team = {t[0]: t for t in route.get("team", [])}
    plans = {c[0]: " → ".join(c[1:]) for c in route.get("classes", [])}
    base = list(route.get("baseTeam", []))
    for name, cls, ranks, status, eq in route.get("team", []):
        if name not in base and state.get("recruited", {}).get(name):
            base.append(name)
    recruited = [x["name"] for x in route.get("recruits", []) if state.get("recruited", {}).get(x["name"])]
    roster_names = list(dict.fromkeys([*route.get("order", []), *base, *recruited]))
    roster_names = [n for n in roster_names if n in base or n in recruited]

    persos, deploy, equip = state.get("persos", {}), state.get("deploy", {}), state.get("equip", {})
    for pos, name in enumerate(roster_names):
        t = team.get(name)
        p = persos.get(name, {})
        default_eq = t[4] if t else {}
        member = RosterMember(
            route=r, character=_character(session, cache, name, game), position=pos,
            level=p.get("lvl") or None, class_name=p.get("cls") or (t[1] if t else None), mount=p.get("mount") or None,
            deploy=deploy.get(name) or (t[3] if t else "Banc"), plan=plans.get(name),
            potions=int((equip.get(name) or default_eq).get("pot", 0) or 0),
        )
        ranks = _parse_ranks(t[2] if t else None) | {k: v for k, v in p.get("ranks", {}).items() if v}
        member.ranks = [WeaponRank(skill=k, rank=v) for k, v in ranks.items()]
        member.class_weapons = [ClassWeapon(weapon_type=w) for w, on in p.get("weapons", {}).items() if on]
        loadout = default_eq | equip.get(name, {})
        for slot in ("a1", "a2", "a3", "ecu", "acc"):
            v = loadout.get(slot) or ""
            member.equipment.append(EquipmentSlot(slot=slot, spells=v == SPELLS, item=by_name.get(v) if v != SPELLS else None))
        session.add(member)

    # --- recrues
    prio = state.get("prio", {})
    for x in route.get("recruits", []):
        r.recruits.append(Recruit(name=x["name"], priority=prio.get(x["name"], x["prio"]), renown=x["renown"],
                                  support=x["support"], condition=x.get("cond"), with_leda=bool(x.get("leda")),
                                  recruited=bool(state.get("recruited", {}).get(x["name"]))))

    # --- chapitres et objectifs
    goals_done, ch_done, ch_goals = state.get("goals", {}), state.get("chapters", {}), route.get("chGoals", {})
    for i, (num, title, title_en, objective, notes) in enumerate(route.get("chapters", [])):
        ch = Chapter(position=i, number=num, title=title, title_en=title_en, objective=objective,
                     notes=notes, done=bool(ch_done.get(str(i))))
        g = ch_goals.get(str(i), {})
        for moment in ("avant", "pendant"):
            for key, text in g.get(moment, []):
                ch.goals.append(Goal(key=key, moment=moment, text=text, done=bool(goals_done.get(key)),
                                     custom=key.startswith("u-")))
        r.chapters.append(ch)

    for ex, skills, pair, why in route.get("training", []):
        r.trainings.append(Training(exercise=ex, skills=skills, pair=pair, why=why))

    session.commit()
    return r
