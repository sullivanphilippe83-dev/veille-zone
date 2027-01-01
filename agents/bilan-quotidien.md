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
Publie avec `bash scripts/publier.sh "Bilan du JJ/MM" appli/data/bilans.json appli/data/journal.json appli/data/prospection.json` (au lieu d'un `git push` direct). Le script vérifie que GitHub a bien reçu le commit : s'il affiche « ÉCHEC », écris-le en tête de ton résumé.

## Tournée conseillée (section obligatoire du bilan, juste après « À retenir »)
Lance `python3 scripts/prospection.py` puis lis `appli/data/prospection.json`. Ajoute la section `{ "titre": "Tournée conseillée", "points": [...] }` avec les **3 premiers secteurs** (champ `rang`), un point par secteur, au format : « <Commune – lieu> (<résidentiel / professionnel / résidentiel + pro>) : <raison principale> → <conseil> ». S'il y a un secteur professionnel dans le top 10, garde-en au moins un dans les 3. Publie aussi `appli/data/prospection.json` avec le bilan. N'écris jamais qu'il faut démarcher la victime elle-même : on vise le quartier et les commerces voisins.

## Résidentiel : toutes les sources (section « Immobilier », obligatoire)
Compte les éléments immobiliers ajoutés ou mis à jour depuis le bilan précédent (`date_detection` ou `maj`) et cite-les **par source**, avec commune, nom de la résidence (`nom_residence` s'il existe), nombre de logements et date :
- **Résidences livrées** : `immo-livre-…` (Sitadel, fin de travaux), `immo-dpe-…` (DPE des logements neufs, Ademe : livraison très récente), `immo-copro-…` (registre des copropriétés : résidence neuve et son nom) ;
- **En construction** : `immo-chantier-…` (chantier ouvert, Sitadel), `immo-vefa-…` (ventes sur plan, DVF) ;
- **Passés en « livré »** : éléments dont le `type` est devenu `livraison` (chantier ou permis désormais livré) : ce sont les meilleurs prospects du moment, mets-les en premier ;
- **Programmes, mises en vente, lotissements** trouvés par l'agent sur les sites des promoteurs, bailleurs sociaux, mairies et dans la presse ;
- **Relevés terrain** du propriétaire intégrés (`immo-terrain-…`).
Dans « Chiffres », ajoute « résidences livrées » et « chantiers en cours » (nombre total dans evenements.json) et le nombre de nouveautés immobilières. Rien de nouveau : un seul point « Aucune nouvelle résidence depuis hier (sources consultées : Sitadel, DPE Ademe, copropriétés, ventes DVF, sites promoteurs et bailleurs) ».

## Commerces (le lundi, ou quand une mise à jour a eu lieu depuis le dernier bilan)
Lis `appli/data/commerces-bilan.json` (mis à jour chaque dimanche soir à partir du répertoire officiel des entreprises SIRENE). Si sa `date` est postérieure au bilan précédent, ajoute une section `{ "titre": "Commerces de la semaine", "points": [...] }` : nombre de commerces ajoutés et fermés, total, communes qui gagnent le plus de commerces (`par_commune`), et les 5 commerces ouverts le plus récemment (`nouveaux_ouverts` : nom, type, commune, date d'ouverture) — ce sont des prospects professionnels à visiter tôt. S'il manque des pages (`ATTENTION` dans le journal), dis-le.

## Fiabilité de la veille (section obligatoire du bilan)
Ajoute à chaque bilan une dernière section `{ "titre": "Fiabilité de la veille", "points": [...] }`, construite à partir de faits vérifiables :
1. `appli/data/journal.json` : nombre de passages de l'agent sécurité sur les dernières 24 h (6 attendus : 6 h, 9 h, 12 h, 15 h, 18 h, 21 h) et de l'agent immobilier (1 attendu, vers 5 h). Signale tout passage manquant. Pour l'agent immobilier, vérifie aussi dans le journal que ses scripts de sources ont tourné (livraisons.py, dpe_neufs.py, coproprietes.py, et ventes_plan.py le lundi) : cite toute source en échec.
2. Sources en échec plusieurs passages de suite (champ `sources_echec` du journal) : cite chaque source en échec sur 2 passages ou plus, même si la veille est par ailleurs complète.
3. `python3 scripts/verifier.py` : nombre d'erreurs (doit être 0) et principaux points d'attention (alertes encore « probable », positions à la mairie).
4. Rubrique « Sites qui refusent » de `agents/memoire-securite.md` et `agents/memoire-immobilier.md` : cite les nouveaux (pour information ; le réseau est ouvert à tout internet, plus rien à faire autoriser).
Si tout va bien, un seul point suffit : « Veille complète : 6 passages sécurité, 1 passage immobilier, aucune erreur de données. »
Ajoute aussi ta ligne au journal : `python3 scripts/journal.py --agent bilan --note "<résumé en une phrase>"`.

## Délinquance officielle (repère, pas d'alerte)
`appli/data/delinquance.json` contient les chiffres officiels annuels par commune (ministère de l'Intérieur, SSMSI) : pour chaque commune et indicateur (`camb` = cambriolages de logement, `armes`, `violents`, `degrad`…), la liste `[année, nombre, taux ‰, diffusé]`. Dans « Secteurs à surveiller », quand tu cites une commune, tu peux ajouter son taux de cambriolages de la dernière année (ex. « 8,7 ‰ logements cambriolés en 2025, parmi les plus élevés de la zone »). Ne présente jamais ces chiffres comme des faits récents.
