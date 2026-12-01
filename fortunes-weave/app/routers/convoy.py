from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import ConvoyItem
from app.routers.common import get_item, get_route
from app.schemas import ItemIn, ItemOut, ItemPatch

router = APIRouter(prefix="/routes/{route_id}/convoy", tags=["convoi"])


def _in_category(route, category: str) -> list[ConvoyItem]:
    return sorted((i for i in route.convoy if i.category == category), key=lambda i: i.position)


@router.get("", response_model=list[ItemOut])
def list_items(route_id: str, category: str | None = None, session: Session = Depends(get_session)):
    items = get_route(session, route_id).convoy
    return [i for i in items if category is None or i.category == category]


@router.post("", response_model=ItemOut, status_code=201)
def add_item(route_id: str, body: ItemIn, session: Session = Depends(get_session)):
    route = get_route(session, route_id)
    if any(i.name == body.name for i in route.convoy):
        raise HTTPException(409, "Un objet porte déjà ce nom")
    item = ConvoyItem(route=route, position=len(_in_category(route, body.category)), **body.model_dump())
    session.add(item)
    session.commit()
    return item


@router.patch("/{item_id}", response_model=ItemOut)
def update_item(route_id: str, item_id: int, body: ItemPatch, session: Session = Depends(get_session)):
    item = get_item(session, route_id, item_id)
    data = body.model_dump(exclude_unset=True)
    if "rank" in data and data["rank"]:
        data["rank"] = data["rank"].upper()
    if "category" in data and data["category"] != item.category:
        item.position = len(_in_category(item.route, data["category"]))
    for k, v in data.items():
        setattr(item, k, v)
    session.commit()
    return item


@router.delete("/{item_id}", status_code=204)
def delete_item(route_id: str, item_id: int, session: Session = Depends(get_session)):
    """Supprime l'objet ; les emplacements qui le portaient se vident (ON DELETE SET NULL)."""
    item = get_item(session, route_id, item_id)
    session.delete(item)
    session.commit()


@router.post("/{item_id}/move", response_model=list[ItemOut])
def move_item(route_id: str, item_id: int, direction: Literal["up", "down"], session: Session = Depends(get_session)):
    item = get_item(session, route_id, item_id)
    rows = _in_category(item.route, item.category)
    i = rows.index(item)
    j = i - 1 if direction == "up" else i + 1
    if 0 <= j < len(rows):
        rows[i], rows[j] = rows[j], rows[i]
    for pos, row in enumerate(rows):
        row.position = pos
    session.commit()
    return rows
