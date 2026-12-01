import secrets

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import Chapter, Goal
from app.routers.common import get_route
from app.schemas import ChapterOut, ChapterPatch, GoalIn, GoalOut, GoalPatch

router = APIRouter(prefix="/routes/{route_id}/chapters", tags=["chapitres"])


def _chapter(session: Session, route_id: str, chapter_id: int) -> Chapter:
    chapter = session.get(Chapter, chapter_id)
    if chapter is None or chapter.route_id != route_id:
        raise HTTPException(404, "Chapitre introuvable")
    return chapter


@router.get("", response_model=list[ChapterOut])
def list_chapters(route_id: str, session: Session = Depends(get_session)):
    return get_route(session, route_id).chapters


@router.get("/current", response_model=ChapterOut | None)
def current_chapter(route_id: str, session: Session = Depends(get_session)):
    """Premier chapitre non terminé : celui dont les objectifs comptent maintenant."""
    return next((c for c in get_route(session, route_id).chapters if not c.done), None)


@router.patch("/{chapter_id}", response_model=ChapterOut)
def update_chapter(route_id: str, chapter_id: int, body: ChapterPatch, session: Session = Depends(get_session)):
    chapter = _chapter(session, route_id, chapter_id)
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(chapter, k, v)
    session.commit()
    return chapter


@router.post("/{chapter_id}/goals", response_model=GoalOut, status_code=201)
def add_goal(route_id: str, chapter_id: int, body: GoalIn, session: Session = Depends(get_session)):
    chapter = _chapter(session, route_id, chapter_id)
    goal = Goal(chapter=chapter, key="u-" + secrets.token_hex(4), moment=body.moment, text=body.text, custom=True)
    session.add(goal)
    session.commit()
    return goal


@router.patch("/{chapter_id}/goals/{goal_id}", response_model=GoalOut)
def update_goal(route_id: str, chapter_id: int, goal_id: int, body: GoalPatch, session: Session = Depends(get_session)):
    chapter = _chapter(session, route_id, chapter_id)
    goal = next((g for g in chapter.goals if g.id == goal_id), None)
    if goal is None:
        raise HTTPException(404, "Objectif introuvable")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(goal, k, v)
    session.commit()
    return goal


@router.delete("/{chapter_id}/goals/{goal_id}", status_code=204)
def delete_goal(route_id: str, chapter_id: int, goal_id: int, session: Session = Depends(get_session)):
    chapter = _chapter(session, route_id, chapter_id)
    goal = next((g for g in chapter.goals if g.id == goal_id), None)
    if goal is None:
        raise HTTPException(404, "Objectif introuvable")
    if not goal.custom:
        raise HTTPException(400, "Seuls les objectifs ajoutés à la main peuvent être supprimés")
    session.delete(goal)
    session.commit()
