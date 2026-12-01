from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import EquipmentSlot, Route, Slot
from app.routers.common import get_route
from app.schemas import EquipmentResult, Loadout
from app.services.equipment import SPELLS, Item, Member, validate

router = APIRouter(prefix="/routes/{route_id}/equipment", tags=["équipement"])


def _current(route: Route) -> dict[str, Loadout]:
    out = {}
    for m in route.roster:
        slots = {s.slot: (SPELLS if s.spells else (s.item.name if s.item else "")) for s in m.equipment}
        out[m.character.name] = Loadout(**{k: slots.get(k, "") for k in ("a1", "a2", "a3", "ecu", "acc")}, pot=m.potions)
    return out


def _check(route: Route, proposal: dict[str, Loadout]):
    members = [
        Member(
            name=m.character.name,
            deploy=m.deploy,
            ranks={r.skill: r.rank for r in m.ranks},
            class_weapons={w.weapon_type for w in m.class_weapons},
        )
        for m in route.roster
    ]
    items = [Item(i.name, i.category, i.rank, i.quantity, i.description) for i in route.convoy]
    return validate(members, items, {k: v.model_dump() for k, v in proposal.items()})


@router.get("", response_model=dict[str, Loadout])
def read_equipment(route_id: str, session: Session = Depends(get_session)):
    return _current(get_route(session, route_id))


@router.post("/validate", response_model=EquipmentResult)
def validate_equipment(route_id: str, proposal: dict[str, Loadout], session: Session = Depends(get_session)):
    """Vérifie une répartition sans l'enregistrer (utile pour contrôler une proposition de Claude)."""
    result = _check(get_route(session, route_id), proposal)
    return EquipmentResult(equipment={k: Loadout(**v) for k, v in result.equipment.items()}, warnings=result.warnings)


@router.put("", response_model=EquipmentResult)
def save_equipment(route_id: str, proposal: dict[str, Loadout], session: Session = Depends(get_session)):
    """Vérifie puis enregistre la répartition. Les persos absents de la proposition gardent leur équipement."""
    route = get_route(session, route_id)
    merged = _current(route) | proposal
    result = _check(route, merged)
    items = {i.name: i for i in route.convoy}
    for m in route.roster:
        loadout = result.equipment.get(m.character.name)
        if loadout is None:
            continue
        existing = {s.slot: s for s in m.equipment}
        for slot in Slot:
            value = loadout.get(slot.value, "")
            row = existing.get(slot.value) or EquipmentSlot(slot=slot.value)
            row.spells = value == SPELLS
            row.item = None if row.spells or not value else items.get(value)
            if row not in m.equipment:
                m.equipment.append(row)
        m.potions = int(loadout.get("pot", 0))
    session.commit()
    return EquipmentResult(equipment=_current(route), warnings=result.warnings)
