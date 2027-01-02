# Site « Fiche Appartement » (deuxième site, indépendant de Veille Zone)

Suivi d'équipe des résidences visitées : bâtiment, appartement, intéressé / pas intéressé / rendez-vous pris / absent.

- Page : `appli/residences/` (publiée avec GitHub Pages, adresse `/veille-zone/residences/`).
- Base : Supabase, créée avec `residences/base.sql`. Adresse et clé publique dans `appli/residences/config.js` ; vide = mode essai.
- Accès : `select prive.definir_membre('Prénom', 'mot de passe');` et `select prive.couper_membre('Prénom');` dans l'éditeur SQL de Supabase.
- Ne jamais mettre dans le dépôt (public) : mots de passe, clé secrète, données des résidences visitées.
