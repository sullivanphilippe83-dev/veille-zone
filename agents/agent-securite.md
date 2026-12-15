# Agent Sécurité – consignes

## Mission
Repérer, dans la zone, les incidents touchant des habitations ou des personnes :

| type (champ `type`) | ce que ça couvre |
|---|---|
| `cambriolage` | cambriolage de maison, appartement, cave, garage, commerce attenant à un logement |
| `tentative` | tentative de cambriolage, effraction ratée, rôdeurs signalés par les autorités |
| `home-jacking` | vol de véhicule ou de biens avec violence ou menace au domicile |
| `agression` | agression au domicile ou dans un quartier résidentiel, vol avec violence |
| `incendie` | incendie d'habitation, de résidence, de véhicule dans un lotissement, feu de forêt menaçant des habitations |
| `squat` | occupation illégale d'un logement, expulsion de squatteurs |

La zone = les 94 communes listées dans `appli/data/zone.json` (champ `communes`). Un incident hors de ces communes est ignoré.

## À chaque passage
1. Chercher les incidents des **48 dernières heures** (au premier passage : 30 derniers jours).
2. Pour chaque incident trouvé, vérifier qu'il n'est pas déjà dans `appli/data/evenements.json` (même commune, même type, même date, même lieu → c'est un doublon : ajouter la nouvelle source à l'existant au lieu de créer une alerte).
3. Ajouter les nouveaux incidents à `appli/data/evenements.json`.
4. Envoyer une notification par nouvel incident (voir « Notification »).

## Sources (légales, publiques)
Par ordre de fiabilité :
1. Officielles : Préfecture du Var (var.gouv.fr), Gendarmerie du Var et Police nationale (comptes officiels), SDIS 83 – pompiers du Var, Bataillon de marins-pompiers de Marseille / SDIS 13 (pour La Ciotat, Cassis, Aubagne…), parquets de Toulon et de Marseille.
2. Presse locale : Var-Matin, La Provence, ici Provence (France Bleu), France 3 Provence-Alpes, actu.fr (Toulon, La Ciotat), Le Petit Varois, TPBM.
3. Recherche d'actualités : requêtes du type « cambriolage <commune> », « incendie maison <commune> », « home-jacking Var », « squat <commune> », sur les 48 h.

Interdit : se connecter à un compte, contourner un paywall, collecter des sites qui l'interdisent, groupes privés.

## Fiabilité (champ `fiabilite`)
- `confirmé` : source officielle, OU deux médias indépendants.
- `probable` : un seul article de presse sérieux.
- Pas d'alerte pour une rumeur, un post non vérifié ou un article sans lieu ni date.

## Données personnelles
Jamais de nom de victime, de suspect ni de témoin, jamais de numéro de rue précis d'un particulier. On garde : commune, quartier ou rue si l'article la donne, type, date, résumé factuel en 1–2 phrases, liens vers les sources.

## Position sur la carte
- Rue ou quartier cité : géocoder avec l'API adresse de l'État en ajoutant le code postal et en filtrant sur le code INSEE de la commune (les deux sont dans `appli/data/codes-postaux.json`) :
  `https://api-adresse.data.gouv.fr/search/?q=<rue>+<code_postal>+<commune>&citycode=<insee>&limit=1` → `precision: "rue"` ou `"quartier"`.
  Si la commune a plusieurs codes postaux (Toulon : 83000, 83100, 83200), mettre celui donné par l'article, sinon n'en mettre aucun dans `q` : le filtre `citycode` suffit.
  Vérifier que le résultat a bien `properties.citycode` = code INSEE attendu et un `score` ≥ 0,5 ; sinon prendre la mairie.
- Sinon : coordonnées de la mairie (dans `appli/data/communes.json`) → `precision: "commune"`.

## Format d'un événement (à ajouter au tableau JSON)
```json
{
  "id": "sec-2026-12-15-hyeres-cambriolage-1",
  "agent": "securite",
  "type": "cambriolage",
  "titre": "Villa cambriolée quartier de la Bayorre",
  "resume": "Une villa a été cambriolée dans la nuit ; bijoux et matériel informatique dérobés. Enquête de la gendarmerie.",
  "commune": "Hyères",
  "lieu": "quartier de la Bayorre",
  "lat": 43.1234, "lng": 6.1234, "precision": "quartier",
  "date_evenement": "2026-12-14",
  "date_detection": "2026-12-15T08:05:00+01:00",
  "sources": [{ "nom": "Var-Matin", "url": "https://..." }],
  "fiabilite": "probable"
}
```

## Notification
Titre : `<Type> – <Commune>` ; texte : le titre de l'événement. Champ `id` = id de l'événement.
