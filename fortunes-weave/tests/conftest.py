import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401
from app.db import Base, get_session, make_engine
from app.main import app
from app.services.importer import import_carnet

DATA = Path(__file__).resolve().parent.parent / "data"


def _load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


@pytest.fixture
def session_factory():
    engine = make_engine("sqlite://")
    engine.pool = StaticPool(engine.pool._creator)  # une seule connexion pour la base en mémoire
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, expire_on_commit=False)


@pytest.fixture
def client(session_factory):
    with session_factory() as s:
        import_carnet(s, _load("carnet_game.json"), _load("carnet_route_cai.json"), _load("carnet_state_cai.json"))

    def override():
        with session_factory() as s:
            yield s

    app.dependency_overrides[get_session] = override
    yield TestClient(app)
    app.dependency_overrides.clear()
