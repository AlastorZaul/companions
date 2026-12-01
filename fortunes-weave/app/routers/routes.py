from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import Character, ClassWeapon, RosterMember, Route, WeaponRank
from app.routers.common import get_member, get_route, member_out
from app.schemas import MemberOut, MemberPatch, RouteIn, RouteOut, RoutePatch, TrainingOut

router = APIRouter(prefix="/routes", tags=["routes"])


@router.get("", response_model=list[RouteOut])
def list_routes(session: Session = Depends(get_session)):
    return session.scalars(select(Route).order_by(Route.id)).all()


@router.post("", response_model=RouteOut, status_code=201)
def create_route(body: RouteIn, session: Session = Depends(get_session)):
    if session.get(Route, body.id):
        raise HTTPException(409, "Cette route existe déjà")
    route = Route(**body.model_dump())
    session.add(route)
    session.commit()
    return route


@router.get("/{route_id}", response_model=RouteOut)
def read_route(route_id: str, session: Session = Depends(get_session)):
    return get_route(session, route_id)


@router.patch("/{route_id}", response_model=RouteOut)
def update_route(route_id: str, body: RoutePatch, session: Session = Depends(get_session)):
    route = get_route(session, route_id)
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(route, k, v)
    session.commit()
    return route


@router.get("/{route_id}/roster", response_model=list[MemberOut])
def list_roster(route_id: str, session: Session = Depends(get_session)):
    route = get_route(session, route_id)
    return [member_out(m) for m in sorted(route.roster, key=lambda m: m.position)]


@router.post("/{route_id}/roster/{name}", response_model=MemberOut, status_code=201)
def add_member(route_id: str, name: str, session: Session = Depends(get_session)):
    route = get_route(session, route_id)
    character = session.scalar(select(Character).where(Character.name == name))
    if character is None:
        character = Character(name=name)
        session.add(character)
        session.flush()
    if any(m.character_id == character.id for m in route.roster):
        raise HTTPException(409, f"{name} est déjà dans l'armée")
    member = RosterMember(route=route, character=character, position=len(route.roster))
    session.add(member)
    session.commit()
    return member_out(member)


@router.patch("/{route_id}/roster/{name}", response_model=MemberOut)
def update_member(route_id: str, name: str, body: MemberPatch, session: Session = Depends(get_session)):
    member = get_member(session, route_id, name)
    data = body.model_dump(exclude_unset=True)
    ranks = data.pop("ranks", None)
    weapons = data.pop("class_weapons", None)
    for k, v in data.items():
        setattr(member, k, v)
    if ranks is not None:
        current = {r.skill: r for r in member.ranks}
        for skill, rank in ranks.items():
            if not rank:
                if skill in current:
                    member.ranks.remove(current[skill])
            elif skill in current:
                current[skill].rank = rank.upper()
            else:
                member.ranks.append(WeaponRank(skill=skill, rank=rank.upper()))
    if weapons is not None:
        member.class_weapons.clear()
        session.flush()
        member.class_weapons.extend(ClassWeapon(weapon_type=w) for w in sorted(set(weapons)))
    session.commit()
    return member_out(member)


@router.get("/{route_id}/trainings", response_model=list[TrainingOut])
def list_trainings(route_id: str, session: Session = Depends(get_session)):
    return get_route(session, route_id).trainings
