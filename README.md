# Veille Zone

Appli web (installable sur iPhone) : carte de la zone La Ciotat – Saint-Tropez, alertes et bilan quotidien.

- `appli/` : le site publié (GitHub Pages, via `.github/workflows/pages.yml`).
- `appli/data/evenements.json` : alertes ajoutées par les agents.
- `appli/data/bilans.json` : bilans quotidiens.
- `residences/` et `appli/residences/` : deuxième site, suivi d'équipe des résidences visitées (voir `residences/README.md`).
- `agents/` : consignes de l'agent sécurité, de l'agent immobilier et du bilan quotidien.

Sources des données de fond : communes (geo.api.gouv.fr / IGN), commerces (© contributeurs OpenStreetMap, licence ODbL), fonds de carte Esri.
