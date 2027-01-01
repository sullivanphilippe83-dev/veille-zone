# Agent Sécurité – consignes

## ⚠️ Priorité : ces consignes l'emportent sur le prompt de la routine
Le prompt de la routine a été écrit avant certaines mises à jour. En cas de différence, **suis ces consignes**, en particulier :
1. **Commerces aussi** : cherche aussi les cambriolages, braquages, vols à main armée et incendies de **commerces** (requêtes « braquage <commune> », « cambriolage commerce <commune> », « incendie commerce <commune> »), pas seulement les incidents au domicile.
2. **Fichiers à lire en plus** : `appli/data/codes-postaux.json` (code postal + code INSEE de chaque commune) et `appli/data/commerces.json` (`[lat, lng, groupe, nom, type]`).
3. **Champs `cible` et `cible_nom`** obligatoires pour chaque nouvelle alerte (voir plus bas).
4. **Géocodage** : n'utilise **pas** l'adresse `…/search/?q=...&limit=1` du prompt seule, elle peut tomber sur une autre ville du même nom. Utilise celle de la section « Position sur la carte » (code postal + `citycode`), avec la vérification du code INSEE et du score.
5. **Résumé final** : liste au format type – cible – commune – titre, et indique les notifications envoyées.
6. **Publication sur GitHub** : n'utilise **pas** la commande `git add … && git commit … && git push` du prompt. Utilise à la place :
   `bash scripts/publier.sh "<message du commit>" <fichiers modifiés>`
   Le script valide le JSON, commite, pousse sur `main` avec 5 essais, puis **vérifie que GitHub a bien reçu le commit**. N'écris « poussé sur main » dans ton résumé (et n'envoie de notification) **que s'il affiche « PUBLIÉ ET VÉRIFIÉ »**. S'il affiche « ÉCHEC », écris en tête de ton résumé : « ⚠️ ÉCHEC DE PUBLICATION : les nouveautés ne sont pas sur le site » et recopie-les en entier (le JSON) pour qu'on puisse les récupérer.
7. **Géocodage** : si l'API `api-adresse.data.gouv.fr` ne répond pas (HTTP 000, délai dépassé), réessaie 3 fois en attendant quelques secondes (`curl -s -m 20 --retry 3 --retry-delay 3 --retry-all-errors …`) avant de te rabattre sur la mairie.
8. **Flux d'actualités (à faire en premier)** : lance `python3 scripts/flux.py securite`. Il lit les flux RSS d'ici Provence, ici Azur, France 3 Var, France 3 Provence-Alpes, Var Actu, Presse Agence, Var-Matin et actu.fr, et liste les articles des 48 dernières heures qui citent une commune de la zone avec un mot-clé d'incident. C'est un pré-tri : ouvre chaque article qui semble pertinent, puis complète avec tes recherches web habituelles.
9. **Sites lisibles directement (WebFetch)** : www.ici.fr, france3-regions.franceinfo.fr, www.varactu.fr, presseagence.fr, www.var.gouv.fr (préfecture 83), www.bouches-du-rhone.gouv.fr (préfecture 13), www.sdis83.fr et www.sdis13.fr (pompiers), www.toulon.fr, www.hyeres.fr, www.la-seyne.fr, www.laciotat.com, www.aubagne.fr, metropoletpm.fr, www.data.gouv.fr. www.laprovence.com et actu.fr sont lisibles (articles gratuits seulement, ne jamais contourner un abonnement). Var-Matin (www.varmatin.com → www.nicematin.com) refuse l'ouverture directe de ses pages par les robots ; son flux RSS, lu par `scripts/flux.py`, marche par intermittence. Quand il échoue, utilise les extraits du moteur de recherche (WebSearch), cite le lien de l'article et recoupe avec une autre source.
10. **Recoupement** : pour chaque nouvelle alerte, cherche activement une **deuxième source indépendante** (autre média, préfecture, pompiers, mairie). Trouvée → `fiabilite: "confirmé"` avec les deux sources. Pas trouvée → publie quand même en `"probable"`. À chaque passage, relis aussi les alertes `probable` des 3 derniers jours et passe-les en `confirmé` si une deuxième source est apparue (sans renvoyer de notification).
11. **Apprentissage (mémoire de l'agent)** : au **début** de chaque passage, lis `agents/memoire-securite.md` et applique-la (requêtes qui marchent, sources fiables ou inutiles, faux positifs à ne plus remonter, pièges de géocodage). À la **fin**, mets-la à jour : ajoute seulement ce que tu as appris de **durable** (une ligne datée par leçon, concrète et réutilisable, dans la bonne rubrique), corrige ou supprime ce qui s'est révélé faux, et garde le fichier **sous 60 lignes** en fusionnant les leçons proches. Le compte rendu du passage (« rien de nouveau », articles lus) va dans le journal (`--note`), **jamais** dans la mémoire. Si rien de durable n'a été appris, ne touche pas à la mémoire. Publie-la avec tes données (voir « Journal de veille »). N'y mets jamais de nom de personne.
12. **Affiner les éléments récents** : à chaque passage, reprends les éléments de ton agent détectés ces 7 derniers jours et cherche à les préciser : rue ou adresse exacte (géocodage plus précis), nom du commerce ou de la résidence, nouvelles sources, suites (interpellation, chiffres, étape du chantier, date de livraison). Mets à jour l'élément existant (jamais de doublon) et ajoute dans son objet un champ `maj` (date ISO) quand tu le modifies. Pas de notification pour une simple mise à jour.
13. **Retours du propriétaire** : lis `agents/retours.md` s'il existe. Ce sont des corrections écrites par le propriétaire de l'appli (erreur de lieu, faux positif, source à privilégier…) : elles priment sur tout, applique-les et reporte la leçon dans ta mémoire.
14. **Faire évoluer tes outils** : tu peux améliorer `scripts/flux.py` toi-même : ajouter un flux RSS que tu as découvert et vérifié (il doit répondre et contenir des `<item>`), ajouter un mot-clé qui t'aurait fait trouver un incident manqué, retirer un flux qui échoue plus d'une journée entière (flux.py l'affiche lui-même dans une ligne « ALERTE » : applique-la ; une ligne « ATTENTION » signale une panne passagère : garde le flux). Après chaque modification, relance le script : s'il plante ou ne trouve plus rien, annule ta modification (`git checkout scripts/flux.py`). Note chaque changement dans ta mémoire et publie le script avec le reste (`bash scripts/publier.sh "<message>" … scripts/flux.py`). Ne touche pas aux autres scripts. Depuis le 01/01/2027, le réseau est ouvert à tout internet : tu peux ouvrir n'importe quel site public sans autorisation. Si un site refuse les robots ou demande un abonnement, n'insiste pas et ne contourne jamais : note-le dans ta mémoire, rubrique « Sites qui refusent », et passe à une autre source.
15. **Contrôle qualité (automatique)** : `scripts/publier.sh` lance `scripts/verifier.py` avant de publier `evenements.json`. Une **ERREUR** bloque la publication : corrige-la (commune hors zone, point à plus de 15 km de la commune, « confirmé » sans source officielle ni deuxième site, numéro de rue d'un particulier, doublon, lien invalide…) puis relance. Les points **ATTENTION** ne bloquent pas : traite en priorité ceux de ton agent à chaque passage (préciser une position à la mairie, trouver une deuxième source). Tu peux lancer `python3 scripts/verifier.py` à tout moment.
16. **Journal de veille (à chaque passage, obligatoire)** : juste avant de publier, ajoute une ligne au journal affiché dans l'appli : `python3 scripts/journal.py --agent securite --nouveaux <N> --maj <M> --lus "<sources lues>" --echecs "<sources en échec>" --note "<une phrase factuelle>"`. Pour `--lus` et `--echecs`, reprends **mot pour mot** la dernière ligne « Pour le journal » affichée par `scripts/flux.py` (chaque flux est une source), puis ajoute à `--lus` chaque site que tu as ouvert en plus (ex. « Préfecture du Var ») et à `--echecs` chaque site qui n'a pas répondu. Puis publie tout ensemble, **même sans nouveauté** : `bash scripts/publier.sh "<message>" appli/data/evenements.json appli/data/journal.json agents/memoire-securite.md` (ajoute `scripts/flux.py` si tu l'as modifié). Le propriétaire voit ainsi dans l'appli que la veille a bien tourné ; sans journal, il croit que l'agent est en panne.
17. **Résidences livrées (notification, à chaque passage)** : tu es le seul agent qui a le canal ntfy. Après ta publication, lance `python3 scripts/livres_notif.py --canal <canal du prompt>` : il envoie une notification « Résidence livrée – <commune> » pour chaque résidence qui vient d'être livrée (nouvelle livraison ou chantier passé en livré par l'agent immobilier), au plus 10 par passage, et mémorise celles déjà signalées dans `appli/data/livraisons-notifiees.json`. Si ce fichier a changé, publie-le : `bash scripts/publier.sh "Résidences livrées : notifications" appli/data/livraisons-notifiees.json`. Indique dans ton résumé le nombre de notifications « résidence livrée » envoyées. N'écris jamais le canal dans un fichier.

## Mission
Repérer, dans la zone, les incidents touchant des habitations, des commerces ou des personnes :

| type (champ `type`) | ce que ça couvre |
|---|---|
| `cambriolage` | cambriolage de maison, appartement, cave, garage, ou de commerce (boutique, restaurant, pharmacie, bureau de tabac…) |
| `tentative` | tentative de cambriolage, effraction ratée, rôdeurs signalés par les autorités |
| `home-jacking` | vol de véhicule ou de biens avec violence ou menace au domicile |
| `agression` | agression au domicile, dans un commerce (braquage, vol à main armée) ou dans un quartier résidentiel, vol avec violence |
| `incendie` | incendie d'habitation, de résidence, de commerce, de véhicule dans un lotissement, feu de forêt menaçant des habitations |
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

## Commerce ou résidence touché (champs `cible` et `cible_nom`)
- `cible` : `"commerce"` si l'incident vise un commerce, `"residence"` s'il vise un logement (maison, appartement, immeuble, résidence).
- `cible_nom` : le nom du commerce (enseigne, ex. « Boulangerie du Port ») ou de la résidence (ex. « Résidence Les Pins ») **seulement s'il est cité dans la source**. Sinon une description courte : « Bureau de tabac », « Villa », « Immeuble d'habitation ». Jamais le nom d'un particulier.
- Pour un commerce : le chercher dans `appli/data/commerces.json` (format `[lat, lng, groupe, nom, type]`) par nom et proximité de la commune ; s'il y est, prendre ses coordonnées → `precision: "adresse"`.
- L'onglet « Alertes » de la carte affiche les alertes du jour avec ce nom à côté du point.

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
  "cible": "residence",
  "cible_nom": "Villa",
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

## Notification (ntfy)
Une notification par **nouvelle** alerte (pas pour une simple source ajoutée à une alerte existante), envoyée **après** le `git push` réussi.
L'adresse du canal ntfy (`https://ntfy.sh/<canal>`) est donnée dans le prompt de la routine : ne jamais l'écrire dans un fichier du dépôt (il est public).
Envoi en JSON (gère les accents) :
```bash
python3 - <<'PY'
import json, urllib.request
msg = {
  "topic": "<canal>",
  "title": "<Type> – <Commune>",          # ex. « Incendie – La Crau »
  "message": "<titre de l'événement>",
  "tags": ["<emoji>"],                     # fire, house, lock, rotating_light, car
  "priority": 4,
  "click": "https://sullivanphilippe83-dev.github.io/veille-zone/#alerte=<id>"
}
req = urllib.request.Request("https://ntfy.sh/", data=json.dumps(msg).encode(), headers={"Content-Type": "application/json"})
print(urllib.request.urlopen(req, timeout=20).status)
PY
```
Emoji (`tags`) : incendie → `fire`, cambriolage / tentative → `lock`, home-jacking → `car`, squat → `house`, agression → `rotating_light`.
Si l'envoi échoue, le signaler dans le résumé final (l'alerte reste publiée).

## Recherche web efficace (leçons de la semaine du 16 au 21/12)
Les recherches génériques (« cambriolage Var », « braquage commerce ») ne renvoient que des archives ou d'autres départements. À chaque passage, après `flux.py` :
1. Fais **3 recherches par commune**, en tournant sur les grandes communes d'un passage à l'autre (ex. 6 h : Toulon, La Seyne ; 9 h : Hyères, La Garde ; 12 h : La Ciotat, Aubagne ; 15 h : Six-Fours, Sanary, Bandol ; 18 h : Brignoles, Saint-Maximin, Cuers ; 21 h : Sainte-Maxime, Saint-Tropez, Cogolin, Le Lavandou), sous la forme « cambriolage <commune> », « incendie <commune> », « braquage <commune> ».
2. Filtre ces recherches sur la presse locale avec le paramètre `allowed_domains` : `["varactu.fr","presseagence.fr","ici.fr","france3-regions.franceinfo.fr"]` : les résultats sont alors tous locaux (testé le 21/12). Ne mets **pas** varmatin.com, nicematin.com, laprovence.com ni actu.fr dans ce filtre : l'outil de recherche refuse toute la requête (ces sites bloquent les robots). Les résultats ne sont pas triés par date : vérifie la date de chaque article.
3. N'ajoute ni « OR » ni date dans la requête (non gérés). Ne retiens que les articles dont la **date des faits** tombe dans les 7 derniers jours.
