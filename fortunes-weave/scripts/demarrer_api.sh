#!/usr/bin/env bash
# Démarre l'API Fortune's Weave (Linux / macOS).
# Crée l'environnement virtuel au premier lancement, applique les migrations,
# puis lance uvicorn. Le fichier .env du dossier racine est lu automatiquement.
# Ne relance PAS l'import du carnet : il remplacerait la route existante.

set -euo pipefail
cd "$(dirname "$0")/.."

[ -d .venv ] || python3 -m venv .venv
. .venv/bin/activate

pip install -q -e ".[dev]"
alembic upgrade head
exec uvicorn app.main:app --host 127.0.0.1 --port 8000
