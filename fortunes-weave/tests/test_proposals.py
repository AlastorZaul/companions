import json

import pytest

from app.routers.proposals import _proposer
from app.main import app


class FakeProposer:
    """Remplace Claude : renvoie une réponse fixée et garde les messages reçus."""

    def __init__(self, answer):
        self.answer = answer
        self.calls = []

    def complete_json(self, system, messages, name, schema):
        self.calls.append((name, messages))
        return self.answer


@pytest.fixture
def fake(client):
    holder = {}

    def use(answer):
        holder["p"] = FakeProposer(answer)
        app.dependency_overrides[_proposer] = lambda: holder["p"]
        return holder["p"]

    return use


def test_equipment_proposal_is_checked_not_saved(client, fake):
    client.patch("/routes/cai/roster/Noctula", json={"deploy": "Oui", "class_weapons": ["Gantelets"]})
    p = fake({"equip": {"Noctula": {"a1": "Hache de fer", "a2": "", "a3": "", "ecu": "", "acc": "", "pot": 1}},
              "notes": {"Noctula": "test"}, "resume": "ok"})
    before = client.get("/routes/cai/equipment").json()
    res = client.post("/routes/cai/proposals/equipment").json()
    assert res["equipment"]["Noctula"]["a1"] == ""
    assert any("interdit à sa classe" in w for w in res["warnings"])
    assert res["applied"] is False
    assert client.get("/routes/cai/equipment").json() == before
    name, messages = p.calls[0]
    assert name == "repartition" and "Convoi" in messages[0]["content"]


def test_team_proposal_respects_slots_absent_and_forced(client, fake):
    fake({"lecture": "Plage.", "titulaires": ["Ultand", "Halvin", "Lilian", "Inconnu", "Tialla", "Noctula", "Guzran", "Ninae"],
          "remplacants": ["Peter"], "raisons": {"Halvin": "Arc de chasseur."}, "conseils": ["Avance groupé."]})
    body = {"slots": 6, "foes": ["bete"], "absent": ["Ultand"], "forced": ["Alexandra"], "note": "plage"}
    res = client.post("/routes/cai/proposals/team", json=body, params={"apply": True}).json()
    assert "Ultand" not in res["titulaires"] and "Inconnu" not in res["titulaires"]
    assert res["titulaires"][0] == "Alexandra" and len(res["titulaires"]) == 6
    assert "Ninae" in res["remplacants"] or "Guzran" in res["remplacants"]
    roster = {m["name"]: m["deploy"] for m in client.get("/routes/cai/roster").json()}
    assert roster["Alexandra"] == "Oui" and roster["Ultand"] == "Banc"


def test_counter_proposal_is_sent_to_claude(client, fake):
    p = fake({"lecture": "J'ai remplacé Ninae.", "titulaires": ["Alexandra"], "remplacants": [], "raisons": {}, "conseils": []})
    body = {"slots": 1, "counter": {"titulaires": ["Ninae"], "remarque": "remplace Ninae par Alexandra"}}
    client.post("/routes/cai/proposals/team", json=body)
    _, messages = p.calls[0]
    assert len(messages) == 3 and "remplace Ninae" in messages[2]["content"]
    assert json.loads(messages[1]["content"])["titulaires"] == ["Ninae"]


def test_without_api_key_returns_503(client, monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "anthropic_api_key", None)
    assert client.post("/routes/cai/proposals/equipment").status_code == 503
