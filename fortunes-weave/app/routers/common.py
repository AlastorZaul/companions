from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Character, ConvoyItem, RosterMember, Route
from app.schemas import MemberOut


def get_route(session: Session, route_id: str) -> Route:
    route = session.get(Route, route_id)
    if route is None:
        raise HTTPException(404, f"Route « {route_id} » introuvable")
    return route


def get_member(session: Session, route_id: str, name: str) -> RosterMember:
    member = session.scalar(
        select(RosterMember).join(Character).where(RosterMember.route_id == route_id, Character.name == name)
    )
    if member is None:
        raise HTTPException(404, f"{name} n'est pas dans l'armée de cette route")
    return member


def get_item(session: Session, route_id: str, item_id: int) -> ConvoyItem:
    item = session.get(ConvoyItem, item_id)
    if item is None or item.route_id != route_id:
        raise HTTPException(404, "Objet introuvable dans ce convoi")
    return item


def member_out(m: RosterMember) -> MemberOut:
    return MemberOut(
        name=m.character.name,
        level=m.level,
        class_name=m.class_name,
        mount=m.mount,
        deploy=m.deploy,
        potions=m.potions,
        plan=m.plan,
        ranks={r.skill: r.rank for r in m.ranks},
        class_weapons=sorted(w.weapon_type for w in m.class_weapons),
    )
