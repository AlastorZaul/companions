import json

from scripts.import_carnet import BUNDLE_FORMAT, load_sources
from tests.conftest import DATA, _load


def test_bundle_file_is_accepted(tmp_path):
    bundle = {"format": BUNDLE_FORMAT, "game": _load("carnet_game.json"),
              "route": _load("carnet_route_cai.json"), "state": _load("carnet_state_cai.json")}
    f = tmp_path / "carnet.json"
    f.write_text(json.dumps(bundle), encoding="utf-8")
    game, route, state = load_sources([str(f)])
    assert route["label"] == "Cai" and "persos" in state and "gifts" in game


def test_three_documents_are_accepted():
    game, route, state = load_sources([str(DATA / n) for n in ("carnet_game.json", "carnet_route_cai.json", "carnet_state_cai.json")])
    assert route["id"] == "cai"
