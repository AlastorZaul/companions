# Front Angular

Interface de Fortune's Weave Companion (Angular 21, composants autonomes, signaux).
Le carnet interactif sert de maquette : même thème, mêmes règles.

## Écrans

- **Armée** : fiches des persos (niveau, classe, statut, monture, armes autorisées par la classe, rangs). Chaque champ s'enregistre dès qu'on le quitte.
- **Équipement** : tableau groupé par statut (au combat, remplaçants, banc), menus filtrés par catégorie et par classe, objets épuisés signalés. « Enregistrer » fait vérifier la répartition par l'API ; « Proposer avec Claude » affiche une proposition à appliquer ou annuler.
- **Préparer un combat** : chapitre ou quête, places, objectif, ennemis, obligatoires, absents, note. La proposition de Claude se retouche (rôles, ajouts), se renvoie avec une contre-proposition, puis s'applique aux statuts.

## Lancer en local

L'API doit tourner sur http://127.0.0.1:8000 (voir le README à la racine), puis :

```powershell
cd frontend
npm install
npm start
```

Ouvre http://localhost:4200. L'API autorise cette origine (CORS, `FWC_CORS_ORIGINS`).
Pour viser une autre adresse d'API, fournis `API_URL` dans `src/app/app.config.ts`.

## Commandes

| Commande | Rôle |
|---|---|
| `npm start` | serveur de développement |
| `npm run build` | build de production dans `dist/` |
| `npm test -- --watch=false` | tests (Vitest) |

`.npmrc` active `legacy-peer-deps` : certaines versions de npm 10 plantent sinon pendant l'installation (« Cannot read properties of null (reading 'edgesOut') »).
