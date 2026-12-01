from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import Character, Recruit, RosterMember
from app.routers.common import get_route
from app.schemas import RecruitIn, RecruitOut, RecruitPatch

router = APIRouter(prefix="/routes/{route_id}/recruits", tags=["recrues"])

PRIORITIES = ["Priorité 1", "Priorité 2", "Favori", "Paralogue", "Optionnel", "À éviter"]
# Rang de tri : Priorité 1 et Favori d'abord, puis paralogues, puis Priorité 2, optionnels, à éviter
PRIORITY_RANK = [0, 2, 0, 1, 3, 4]


@router.get("", response_model=list[RecruitOut])
def list_recruits(route_id: str, accessible_at: int | None = None, session: Session = Depends(get_session)):
    """Recrues dans l'ordre conseillé. `accessible_at` filtre celles qu'on peut viser à cette renommée."""
    rows = get_route(session, route_id).recruits
    if accessible_at is not None:
        rows = [r for r in rows if not r.recruited and r.renown <= accessible_at and r.priority in (0, 1, 2, 3)]
    return sorted(rows, key=lambda r: (PRIORITY_RANK[r.priority], r.renown, r.id))


@router.post("", response_model=RecruitOut, status_code=201)
def add_recruit(route_id: str, body: RecruitIn, session: Session = Depends(get_session)):
    route = get_route(session, route_id)
    if any(r.name == body.name for r in route.recruits):
        raise HTTPException(409, "Cette recrue existe déjà")
    recruit = Recruit(route=route, **body.model_dump())
    session.add(recruit)
    session.commit()
    return recruit


@router.patch("/{name}", response_model=RecruitOut)
def update_recruit(route_id: str, name: str, body: RecruitPatch, session: Session = Depends(get_session)):
    route = get_route(session, route_id)
    recruit = next((r for r in route.recruits if r.name == name), None)
    if recruit is None:
        raise HTTPException(404, "Recrue introuvable")
    data = body.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(recruit, k, v)
    # Une recrue recrutée rejoint l'armée (sur le banc)
    if data.get("recruited"):
        character = session.scalar(select(Character).where(Character.name == name)) or Character(name=name)
        if not any(m.character is character or m.character.name == name for m in route.roster):
            route.roster.append(RosterMember(character=character, position=len(route.roster)))
    session.commit()
    return recruit
