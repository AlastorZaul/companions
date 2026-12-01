[← Tous les companions](../)

# Fortune's Weave Companion

API compagnon pour **Fire Emblem: Fortune's Weave**, née du carnet interactif de la route de Cai.
Elle garde, par route : l'armée (niveaux, classes, rangs, armes autorisées, montures), le convoi,
l'équipement, les recrues, les chapitres avec leurs objectifs et les binômes d'entraînement.

## Pile

FastAPI · Pydantic v2 · SQLAlchemy 2 · Alembic · SDK Anthropic · SQLite par défaut.

| Variable | Rôle |
|---|---|
| `FWC_DATABASE_URL` | URL SQLAlchemy de la base (défaut : `sqlite:///./fortunes_weave.db`) |
| `FWC_ANTHROPIC_API_KEY` | Clé de l'API d'Anthropic, nécessaire aux propositions de Claude |
| `FWC_ANTHROPIC_MODEL` | Modèle utilisé (défaut : `claude-sonnet-5-5`) |
| `FWC_CORS_ORIGINS` | Origines autorisées depuis un navigateur (défaut : le front Angular sur le port 4200) |

## Démarrer

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
alembic upgrade head
python -m scripts.import_carnet data/carnet_game.json data/carnet_route_cai.json data/carnet_state_cai.json
# ou, avec le fichier du bouton « Exporter » du carnet (onglet Suivi) :
python -m scripts.import_carnet carnet-cai-AAAA-MM-JJ.json
uvicorn app.main:app --reload
```

Documentation interactive : http://127.0.0.1:8000/docs (l'adresse racine y redirige).

### Lancer l'API automatiquement

Les scripts `scripts/demarrer_api.ps1` (Windows) et `scripts/demarrer_api.sh` (Linux / macOS) créent le venv au premier lancement, installent les dépendances, appliquent les migrations puis démarrent l'API sur http://127.0.0.1:8000. Ils ne relancent jamais l'import du carnet, qui remplacerait la route.

Windows, au démarrage de la session :

1. Ouvrir le Planificateur de tâches, puis « Créer une tâche » (pas « tâche de base »).
2. Déclencheur : « À l'ouverture de session ».
3. Action : programme `powershell.exe`, arguments `-ExecutionPolicy Bypass -File "C:\chemin\vers\fortunes-weave\scripts\demarrer_api.ps1"`.
4. Cocher « Exécuter même si l'utilisateur n'est pas connecté » si la tâche doit tourner sans session ouverte.

Le fichier `.env` (clé `FWC_ANTHROPIC_API_KEY`, etc.) reste **local** : il est ignoré par Git et ne doit jamais être commité, puisque le dépôt est public.

Linux / macOS : `./scripts/demarrer_api.sh`, ou une unité systemd / un agent launchd qui l'exécute.

## Front

Le front Angular est dans [`frontend/`](frontend/README.md) : écrans Armée, Équipement et Préparer un combat.
Avec l'API lancée : `cd frontend`, `npm install`, `npm start`, puis http://localhost:4200.

## Ce que fait l'API

| Ressource | Points d'entrée |
|---|---|
| Routes | `GET/POST /routes`, `GET/PATCH /routes/{id}` |
| Armée | `GET /routes/{id}/roster`, `POST/PATCH /routes/{id}/roster/{nom}` (niveau, classe, rangs, armes de la classe, statut, potions) |
| Convoi | `GET/POST /routes/{id}/convoy`, `PATCH/DELETE …/{item}`, `POST …/{item}/move?direction=up\|down` |
| Équipement | `GET/PUT /routes/{id}/equipment`, `POST …/equipment/validate` (vérifie sans enregistrer) |
| Recrues | `GET /routes/{id}/recruits?accessible_at=8`, `POST`, `PATCH …/{nom}` (recruter l'ajoute à l'armée) |
| Chapitres | `GET …/chapters`, `GET …/chapters/current`, `PATCH …/{id}`, objectifs `POST/PATCH/DELETE …/{id}/goals` |
| Entraînement | `GET /routes/{id}/trainings` |
| Propositions de Claude | `POST /routes/{id}/proposals/equipment?apply=` (répartition contrôlée), `POST /routes/{id}/proposals/team?apply=` (équipe pour un combat, contre-proposition possible) |

## Règles d'équipement (reprises du carnet)

`app/services/equipment.py` vérifie toute répartition, qu'elle vienne de toi ou d'une proposition de Claude :

- les persos « Oui » sont servis avant les « Remplaçant », ceux du « Banc » sont vidés ;
- jamais plus d'exemplaires que dans le convoi, jamais deux fois la même arme sur un perso ;
- la classe doit autoriser le type d'arme (dans cet opus, le rang ne suffit pas) ;
- le rang de l'arme est exigé, ainsi que le deuxième rang écrit dans sa description (ex. « Haches (Rang C) ») ;
- les gantelets magiques (Breidablik) vont aux utilisateurs de sorts ;
- les potions ne dépassent pas le stock.

## Données

`data/` contient les exports du carnet (documents `jeu/base`, `routes/cai` et l'état de la route).
`scripts/import_carnet.py` les charge ; relancer l'import remplace la route.

## Propositions de Claude

Claude répond via un outil imposé (JSON conforme au schéma), puis la réponse passe par les mêmes règles
que l'équipement saisi à la main. Sans `apply=true`, rien n'est enregistré : tu relis d'abord.
Pour l'équipe, `counter` permet de renvoyer ta contre-proposition (équipe gardée + remarque).

## Tests

```bash
pytest
```

Les appels à Claude sont simulés dans les tests ; l'intégration continue (GitHub Actions) lance migrations, import et tests à chaque push.

## Suite prévue

- Autres écrans du front : convoi, recrues, chapitres et objectifs.
- Routes de Dietrich et de Théodora, puis la Partie III.
