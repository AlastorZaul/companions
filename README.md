# Companions

Guides et projets personnels (pour moi et mon frère), regroupés dans un seul dépôt.

## Contenu
- `witcher3/` : The Witcher 3 : Wild Hunt — Remastered (personnages et builds de Geralt). Site statique.
- `dos2/` : Divinity Original Sin 2 (guides, builds, personnages). Site statique.
- `wotr/` : Pathfinder Wrath of the Righteous (builds des compagnons). Site statique.
- `fortunes-weave/` : API compagnon pour Fire Emblem: Fortune's Weave (FastAPI, Alembic, frontend).
- `rs2/` : Romancing SaGa 2 — pas encore migré (le dépôt d'origine est vide).

## Notes de migration
- Les dossiers `.github/workflows` des anciens dépôts sont rangés dans `<projet>/.github-workflows/`. Ils ne s'exécutent pas tels quels dans un sous-dossier : à restaurer à la racine uniquement si on passe ce dépôt entier en GitHub Pages ou en CI.
- Les dépôts d'origine (`dos2-companions`, `pathfinder-wor-companion`, `fortunes-weave-companion`, `rs2-companions`) sont conservés tels quels.

## Publication
Site statique, sans build. GitHub Pages : à configurer par guide (dossier à choisir), ou via un workflow.
