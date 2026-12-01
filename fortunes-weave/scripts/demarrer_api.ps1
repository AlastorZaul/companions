# Démarre l'API Fortune's Weave (Windows PowerShell).
# Crée l'environnement virtuel au premier lancement, applique les migrations,
# puis lance uvicorn. Le fichier .env du dossier racine est lu automatiquement.
# Ne relance PAS l'import du carnet : il remplacerait la route existante.

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if (-not (Test-Path ".venv")) {
    python -m venv .venv
}
$py = Join-Path $root ".venv\Scripts\python.exe"

& $py -m pip install -q -e ".[dev]"
& $py -m alembic upgrade head
& $py -m uvicorn app.main:app --host 127.0.0.1 --port 8000
