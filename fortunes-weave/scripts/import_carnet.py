"""Importe une route depuis le carnet.

Deux formes possibles :
    # le fichier unique produit par le bouton « Exporter » du carnet
    python -m scripts.import_carnet carnet-cai-2026-10-27.json
    # ou les trois documents séparés
    python -m scripts.import_carnet data/carnet_game.json data/carnet_route_cai.json data/carnet_state_cai.json
"""

import argparse
import json

from app.db import SessionLocal
from app.services.importer import import_carnet

BUNDLE_FORMAT = "fortunes-weave-carnet/1"


def _load(path: str):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    # un document exporté depuis la base est parfois enveloppé : {"id", "data", "version"}
    if isinstance(data, dict) and "data" in data and "version" in data:
        return data["data"]
    return data


def load_sources(paths: list[str]) -> tuple[dict, dict, dict]:
    if len(paths) == 1:
        bundle = _load(paths[0])
        if bundle.get("format") != BUNDLE_FORMAT:
            raise SystemExit(f"Format inconnu : attendu « {BUNDLE_FORMAT} »")
        return bundle["game"], bundle["route"], bundle["state"]
    if len(paths) == 3:
        return tuple(_load(p) for p in paths)  # type: ignore[return-value]
    raise SystemExit("Donne soit le fichier exporté du carnet, soit les trois documents (jeu, route, état).")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="+", help="fichier exporté du carnet, ou jeu + route + état")
    args = parser.parse_args()
    game, route, state = load_sources(args.paths)
    with SessionLocal() as session:
        r = import_carnet(session, game, route, state)
        print(f"Route « {r.label} » importée : {len(r.roster)} persos, {len(r.convoy)} objets, "
              f"{len(r.recruits)} recrues, {len(r.chapters)} chapitres.")


if __name__ == "__main__":
    main()
