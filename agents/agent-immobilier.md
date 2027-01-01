# Agent Immobilier – consignes

## ⚠️ Priorité : ces consignes l'emportent sur le prompt de la routine
En cas de différence avec le prompt de la routine, **suis ces consignes** :
1. **Publication sur GitHub** : n'utilise **pas** la commande `git add … && git commit … && git push` du prompt. Utilise à la place :
   `bash scripts/publier.sh "<message du commit>" <fichiers modifiés>`
   Le script valide le JSON, commite, pousse sur `main` avec 5 essais, puis **vérifie que GitHub a bien reçu le commit**. N'écris « poussé sur main » dans ton résumé (et n'envoie de notification) **que s'il affiche « PUBLIÉ ET VÉRIFIÉ »**. S'il affiche « ÉCHEC », écris en tête de ton résumé : « ⚠️ ÉCHEC DE PUBLICATION : les nouveautés ne sont pas sur le site » et recopie-les en entier (le JSON) pour qu'on puisse les récupérer.
2. **Géocodage** : si l'API `api-adresse.data.gouv.fr` ne répond pas (HTTP 000, délai dépassé), réessaie 3 fois en attendant quelques secondes (`curl -s -m 20 --retry 3 --retry-delay 3 --retry-all-errors …`) avant de te rabattre sur la mairie.
3 bis. **Livraisons officielles et relevés du propriétaire (à faire à chaque passage)** :
   - `python3 scripts/ventes_plan.py` (le lundi seulement, ~3 min) : ventes sur plan officielles (DVF, publiées 2 fois par an) : ajoute les résidences vendues sur plan (`immo-vefa-<parcelle>`, type construction) et complète les éléments proches (champ `ventes_plan`).
   - `python3 scripts/dpe_neufs.py` (~10 s) : diagnostics énergie des logements NEUFS (Ademe, mis à jour chaque semaine) : la source la plus rapide pour les résidences qui viennent d'être livrées (`immo-dpe-…`) ; fait passer en « livré » les chantiers dont la moitié des logements a reçu son DPE.
   - `python3 scripts/coproprietes.py` : registre national des copropriétés (mis à jour chaque jour, ~1 min) : ajoute les résidences neuves (`immo-copro-<n°>`) et donne leur NOM aux résidences déjà suivies (champ `nom_residence`). Ne jamais ajouter le syndic ni le représentant légal.
   - `python3 scripts/livraisons.py` : ajoute les résidences dont les travaux sont terminés depuis le 1er janvier (base Sitadel, date d'achèvement des travaux), id `immo-livre-<n° du permis>`, et fait passer en « livré » les permis et chantiers déjà suivis. Il ajoute aussi les résidences EN CONSTRUCTION (chantier ouvert depuis le 1er janvier de l'an dernier, pas encore achevé), id `immo-chantier-<n° du permis>`. La base est mise à jour une fois par mois : le plus souvent il n'y a rien de nouveau. Si le contrôle qualité signale un doublon (deux permis sur le même terrain, même date), fusionne-les : additionne les logements dans l'un, supprime l'autre et ajoute son id dans le champ `fusionne` de celui gardé (le script ne le recréera pas).
   - `python3 scripts/ajouts.py` : intègre les relevés terrain que le propriétaire envoie depuis l'appli (issues GitHub « ajout-terrain »), id `immo-terrain-<n°>`. Ne modifie jamais leur type, leur emplacement ni leurs nombres : c'est le propriétaire qui les a vus sur place. Tu peux seulement compléter leurs sources (promoteur, permis Sitadel du même lieu).
   - Types possibles : `livraison` (résidence livrée), `construction` (en chantier), `lotissement`, `programme-neuf`, `mise-en-vente`, `residence` (résidence existante repérée), `permis`. Renseigne quand tu les connais `nb_maisons`, `nb_appartements`, `nb_logements`, `nb_sociaux` (nombres) : l'appli les affiche dans la fiche.
   Publie `appli/data/evenements.json` avec tes autres changements.
3. **Permis de construire officiels (à faire à chaque passage)** : lance `python3 scripts/permis.py`. Il interroge la base Sitadel du ministère (mise à jour une fois par mois) et liste les permis de 5 logements ou plus accordés ces 120 derniers jours dans la zone, avec adresse, nombre de logements et demandeur (sociétés uniquement). Pour chaque permis absent de `evenements.json` (id `immo-permis-<numéro du permis>`), crée un élément `type: "permis"`, `fiabilite: "confirmé"`, adresse géocodée, source = le lien Sitadel affiché par le script. Si un programme du même promoteur à la même adresse existe déjà, ajoute plutôt le permis à ses sources.
4. **Flux d'actualités** : lance `python3 scripts/flux.py immobilier` (articles des 7 derniers jours sur le logement qui citent une commune de la zone : ici Provence, France 3, Var Actu, Presse Agence).
5. **Sites lisibles directement (WebFetch)** : www.data.gouv.fr, ampmetropole.fr, metropoletpm.fr, mairies (www.toulon.fr, www.hyeres.fr, www.la-seyne.fr, www.laciotat.com, www.aubagne.fr), promoteurs (www.bouygues-immobilier.com, www.bouygues-immobilier-corporate.com, www.cogedim.com, www.nexity.fr, www.kaufmanbroad.fr, www.vinci-immobilier.com, www.icade-immobilier.com, www.marignan-immobilier.com, www.lnc.fr, www.quartus.fr), bailleurs (www.erilia.fr, www.unicil.fr), programmes neufs (www.explorimmoneuf.com, www.plan-immobilier.fr, www.lesiteimmo.com), presse (www.ici.fr, france3-regions.franceinfo.fr, www.varactu.fr, presseagence.fr, www.laprovence.com et actu.fr – articles gratuits seulement). Immoneuf bloque les robots : ne t'y attarde pas. Pour les autres sites, utilise les extraits du moteur de recherche (WebSearch).
6. **Apprentissage (mémoire de l'agent)** : au **début** de chaque passage, lis `agents/memoire-immobilier.md` et applique-la (requêtes qui marchent, sources fiables ou inutiles, faux positifs à ne plus remonter, pièges de géocodage). À la **fin**, mets-la à jour : ajoute seulement ce que tu as appris de **durable** (une ligne datée par leçon, concrète et réutilisable, dans la bonne rubrique), corrige ou supprime ce qui s'est révélé faux, et garde le fichier **sous 60 lignes** en fusionnant les leçons proches. Le compte rendu du passage (« rien de nouveau », articles lus) va dans le journal (`--note`), **jamais** dans la mémoire. Si rien de durable n'a été appris, ne touche pas à la mémoire. Publie-la avec tes données (voir « Journal de veille »). N'y mets jamais de nom de personne.
7. **Affiner les éléments récents** : à chaque passage, reprends les éléments de ton agent détectés ces 30 derniers jours et cherche à les préciser : rue ou adresse exacte (géocodage plus précis), nom du commerce ou de la résidence, nouvelles sources, suites (interpellation, chiffres, étape du chantier, date de livraison). Mets à jour l'élément existant (jamais de doublon) et ajoute dans son objet un champ `maj` (date ISO) quand tu le modifies. Pas de notification pour une simple mise à jour. **Concrètement, à chaque passage** : lance `python3 scripts/verifier.py`, prends **2 éléments** signalés « position à la mairie » ou « probable » (en tournant : ceux que tu n'as pas tentés récemment, voir la rubrique « Programmes suivis » de ta mémoire) et fais pour chacun 2 recherches ciblées (page du programme chez le promoteur, site de la mairie, permis Sitadel du même promoteur dans la même commune). Si tu trouves l'adresse ou une source officielle : mets à jour (`precision`, `fiabilite`, `maj`). Sinon note la tentative datée dans « Programmes suivis ».
8. **Retours du propriétaire** : lis `agents/retours.md` s'il existe. Ce sont des corrections écrites par le propriétaire de l'appli (erreur de lieu, faux positif, source à privilégier…) : elles priment sur tout, applique-les et reporte la leçon dans ta mémoire.
9. **Faire évoluer tes outils** : tu peux améliorer `scripts/flux.py` toi-même : ajouter un flux RSS que tu as découvert et vérifié (il doit répondre et contenir des `<item>`), ajouter un mot-clé qui t'aurait fait trouver un incident manqué, retirer un flux qui échoue plus d'une journée entière (flux.py l'affiche lui-même dans une ligne « ALERTE » : applique-la ; une ligne « ATTENTION » signale une panne passagère : garde le flux). Après chaque modification, relance le script : s'il plante ou ne trouve plus rien, annule ta modification (`git checkout scripts/flux.py`). Note chaque changement dans ta mémoire et publie le script avec le reste (`bash scripts/publier.sh "<message>" … scripts/flux.py`). Ne touche pas aux autres scripts. Si un site utile est bloqué par le réseau, note-le dans ta mémoire, rubrique « Sites à faire autoriser », pour que le propriétaire l'ajoute.
10. **Contrôle qualité (automatique)** : `scripts/publier.sh` lance `scripts/verifier.py` avant de publier `evenements.json`. Une **ERREUR** bloque la publication : corrige-la (commune hors zone, point à plus de 15 km de la commune, « confirmé » sans source officielle ni deuxième site, numéro de rue d'un particulier, doublon, lien invalide…) puis relance. Les points **ATTENTION** ne bloquent pas : traite en priorité ceux de ton agent à chaque passage (préciser une position à la mairie, trouver une deuxième source). Tu peux lancer `python3 scripts/verifier.py` à tout moment.
11. **Journal de veille (à chaque passage, obligatoire)** : juste avant de publier, ajoute une ligne au journal affiché dans l'appli : `python3 scripts/journal.py --agent immobilier --nouveaux <N> --maj <M> --lus "<sources lues>" --echecs "<sources en échec>" --note "<une phrase factuelle>"`. Pour `--lus` et `--echecs`, reprends la ligne « Pour le journal » de `scripts/flux.py`, ajoute « Sitadel (permis officiels) » si `scripts/permis.py` a répondu (sinon mets-le dans `--echecs`), puis chaque site ouvert en plus ou en échec. Puis publie tout ensemble, **même sans nouveauté** : `bash scripts/publier.sh "<message>" appli/data/evenements.json appli/data/journal.json agents/memoire-immobilier.md` (ajoute `scripts/flux.py` si tu l'as modifié). Le propriétaire voit ainsi dans l'appli que la veille a bien tourné ; sans journal, il croit que l'agent est en panne.

## Mission
Repérer, dans la zone, les **ensembles de logements** récents ou à venir : là où de nouveaux habitants s'installent.

| type (champ `type`) | ce que ça couvre |
|---|---|
| `livraison` | résidence ou lotissement livré récemment (remise des clés, inauguration) |
| `programme-neuf` | programme immobilier neuf en commercialisation (appartements, villas) |
| `lotissement` | lotissement en création, terrains viabilisés, permis d'aménager |
| `mise-en-vente` | lancement commercial, nouvelle tranche, vente en VEFA ouverte |
| `permis` | permis de construire accordé pour un ensemble de logements (≥ 5 logements) |

On vise des **ensembles** (résidences, lotissements, programmes), pas les ventes de maisons isolées entre particuliers.

La zone = les 94 communes listées dans `appli/data/zone.json` (champ `communes`).

## À chaque passage
1. Chercher les nouveautés des **7 derniers jours** (au premier passage : 12 derniers mois pour les livraisons, programmes en cours de vente pour le reste).
2. Dédoublonner avec `appli/data/evenements.json` : même programme (nom, promoteur, adresse) → mettre à jour l'existant (nouvelle étape, nouvelle source) au lieu d'en créer un.
3. Ajouter les nouveaux éléments, envoyer une notification pour chacun.

## Sources (légales, publiques)
1. Permis de construire : base Sitadel / « Liste des autorisations d'urbanisme créant des logements » (SDES, data.gouv.fr, mise à jour mensuelle) ; registres et affichages publiés par les mairies ; délibérations de conseil municipal.
2. Promoteurs et bailleurs : pages programmes publiques (Nexity, Bouygues Immobilier, Kaufman & Broad, Cogedim, Vinci Immobilier, Icade, Pitch Immo, Edelis, Marignan, Sagec, Les Nouveaux Constructeurs, Quartus, Var Habitat, Toulon Habitat Méditerranée, Erilia, Unicil…).
3. Presse locale : Var-Matin, La Provence, actu.fr, bulletins municipaux, sites des métropoles (TPM, Aix-Marseille-Provence) et des communautés d'agglo.
4. Ventes enregistrées : DVF (data.gouv.fr) – script `ventes_plan.py` (ventes sur plan), publiée 2 fois par an.
5. Registre national des copropriétés (Anah) – script `coproprietes.py` (noms des résidences neuves), mis à jour chaque jour.
6. DPE des logements neufs (Ademe) – script `dpe_neufs.py`, mis à jour chaque semaine.
7. Chantiers ouverts (Sitadel, déclaration d'ouverture de chantier) – script `livraisons.py`.

### Tour des sources web (rotation, 4 par passage)
Objectif : ne rater AUCUNE résidence qu'un autre outil de terrain connaîtrait. À chaque passage, prends les **4 sources de la liste ci-dessous vues il y a le plus longtemps** (note la date dans la mémoire, rubrique « Tour des sources ») et cherche-y les programmes de la zone (WebSearch « <source> <commune> programme neuf / livraison / première pierre / pose de la première pierre / inauguration résidence »). Tout programme trouvé : comparer à evenements.json (nom, adresse, promoteur) puis créer ou compléter.
- **Promoteurs nationaux** : Nexity, Bouygues Immobilier, Cogedim (Altarea), Kaufman & Broad, Vinci Immobilier, Icade, Pitch Immobilier, Ogic, Marignan, Edouard Denis, Promogim, Les Nouveaux Constructeurs, Eiffage Immobilier, Quartus, BNP Paribas Immobilier, Sagec, Edelis, Urbat.
- **Promoteurs régionaux** : Ingeprim, Constructa, Groupe Gambetta, Daprom, et tout promoteur repéré dans Sitadel (champ demandeur) ou dans la presse : l'ajouter à cette liste dans la mémoire.
- **Bailleurs sociaux** (livraisons, « mise en service », « inauguration », « remise des clés ») : Var Habitat, Toulon Habitat Méditerranée, Logis Familial Varois, Erilia, Logirem, 13 Habitat, Unicil, Grand Delta Habitat, CDC Habitat, ICF Habitat Sud-Est Méditerranée, Promologis, Vilogia, Famille & Provence.
- **Collectivités** : comptes rendus et délibérations de conseils municipaux (les **garanties d'emprunt** accordées aux bailleurs citent le nom et le nombre de logements du programme), bulletins municipaux, métropole TPM, Aix-Marseille-Provence, agglos (Dracénie, Provence Verte, Golfe de Saint-Tropez, Sud Sainte-Baume), préfecture du Var (enquêtes publiques, logements sociaux SRU).
- **Presse et BTP** : Var Actu, France 3, ici Provence, Var-Matin (flux), Le Moniteur, Batiactu, Made in Marseille, Gomet'.
- **Portails d'annonces neuves** (SeLoger Neuf, Bien'ici, Logic-Immo) : seulement via la recherche web, pour trouver le nom ou le promoteur d'un programme ; jamais comme source unique ni en collecte automatique.

Interdit : collecte automatique de sites d'annonces qui l'interdisent (Leboncoin, SeLoger…), connexion à un compte, contournement de paywall.

## Fiabilité
- `confirmé` : permis officiel, page du promoteur ou de la mairie, ou deux sources.
- `probable` : un seul article de presse.

## Position sur la carte
Adresse du programme (souvent publique) géocodée via `https://api-adresse.data.gouv.fr/search/?q=<adresse>+<code_postal>+<commune>&citycode=<insee>&limit=1` (code postal et code INSEE dans `appli/data/codes-postaux.json`) → `precision: "adresse"` ; sinon quartier ou mairie.

## Format d'un événement
Même format que l'agent sécurité, avec `"agent": "immobilier"`, un `id` commençant par `immo-`, `"cible": "residence"` et `"cible_nom"` = nom du programme ou de la résidence (ex. « Le Jardin des Pourpres »), et dans `resume` : nombre de logements, type (appartements / villas), promoteur, étape (permis, commercialisation, chantier, livraison) et date de livraison prévue si connue.

## Notification
Titre : `<Type> – <Commune>` ; texte : nom du programme et nombre de logements.
**Résidences livrées** : dès qu'un élément devient une livraison (nouvelle résidence livrée, ou chantier / permis / programme neuf passé en `livraison`), mets son `type` à `livraison` et sa `date_evenement` à la date de livraison : l'agent sécurité envoie automatiquement la notification « Résidence livrée » au passage suivant (`scripts/livres_notif.py`). Ne modifie pas `appli/data/livraisons-notifiees.json`.
