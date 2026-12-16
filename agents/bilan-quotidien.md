# Bilan quotidien – consignes

Chaque jour à 7 h, à partir de `appli/data/evenements.json`, ajouter en tête de `appli/data/bilans.json` un bilan des dernières 24 h (le lundi : depuis vendredi 7 h).

```json
{
  "date": "2026-12-15",
  "periode": "Du 14 décembre 7 h au 15 décembre 7 h",
  "chiffres": [
    { "valeur": "4", "label": "cambriolages et tentatives" },
    { "valeur": "1", "label": "incendie d'habitation" },
    { "valeur": "2", "label": "programmes immobiliers repérés" }
  ],
  "sections": [
    { "titre": "À retenir", "points": ["Trois cambriolages en deux jours à Six-Fours, quartier du Brusc."] },
    { "titre": "Incidents", "points": ["Hyères – cambriolage d'une villa, quartier de la Bayorre (Var-Matin)."] },
    { "titre": "Immobilier", "points": ["La Crau – résidence de 42 logements livrée, chemin de …"] },
    { "titre": "Secteurs à surveiller", "points": ["Six-Fours / Sanary : série de cambriolages."] }
  ]
}
```

Règles : uniquement des faits présents dans `evenements.json`, jamais de nom de personne, « À retenir » = 1 à 3 points, « Secteurs à surveiller » = les communes ou quartiers qui cumulent plusieurs incidents sur 7 jours, ou un incident près d'un programme neuf. Garder les 60 derniers bilans.

Notification de 7 h : titre « Bilan du jour », texte = le premier point de « À retenir ».

## Publication sur GitHub
Publie avec `bash scripts/publier.sh "Bilan du JJ/MM" appli/data/bilans.json` (au lieu d'un `git push` direct). Le script vérifie que GitHub a bien reçu le commit : s'il affiche « ÉCHEC », écris-le en tête de ton résumé.
