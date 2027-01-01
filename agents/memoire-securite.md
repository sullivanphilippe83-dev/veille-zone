# Mémoire de l'agent sécurité

Leçons apprises au fil des passages. Lue au début de chaque passage, mise à jour à la fin (120 lignes max).

## Sources
- 2026-12-16 : le flux RSS de Var-Matin (nicematin.com/var/rss) a marché le matin puis répond 406 (refus des robots) l'après-midi. Ne pas chercher à contourner (pas de changement d'identité du navigateur).
- 2026-12-16 : `python3 scripts/flux.py securite` est la meilleure entrée : flux RSS d'ici Provence, France 3 Var, Var Actu, Presse Agence, Var-Matin (intermittent) et actu.fr.
- 2026-12-17 : le flux Var-Matin est intermittent (406 à 15 h, 18 h, 21 h et 6 h, mais lu à 5 h et à 8 h) : on le garde, flux.py retente une fois après 20 s. Quand il échoue, passe par les extraits du moteur de recherche (WebSearch) et recoupe avec une autre source. flux.py affiche « ATTENTION » après 3 échecs de suite (on garde la source) et « ALERTE » après plus d'une journée d'échecs (on la retire).
- 2026-12-16 : Var Actu et France 3 Var publient vite et donnent souvent le quartier ou la rue. Les communiqués des pompiers (SDIS 83) sont repris par Var Actu.
- 2026-12-16 : la page faits-divers d'ici Provence (`/theme/faits-divers`) répond 404 : passer par les flux RSS.
- 2026-12-16 : TPBM (redirigé vers mesinfos.fr) et les pages de Var-Matin bloquent les robots : ne pas insister, Var-Matin est lu via son flux RSS.

- 2026-12-21 : ajout dans flux.py des flux France 3 par commune (Toulon, Hyères, La Seyne, La Garde, Six-Fours, Brignoles, Saint-Tropez, Sainte-Maxime, La Ciotat, Aubagne) : environ 20 articles locaux de plus que le flux Var seul. Les flux faits-divers d'ici, de La Provence et d'actu.fr par commune n'existent pas (404).

- 2026-12-31 : Var-Matin retiré de flux.py (échecs sur 7 passages de suite, ALERTE). À réessayer seulement si le site change.

## Périmètre et faux positifs
- 2026-12-16 : un incendie de bateaux (port Saint-Pierre, Hyères, 15/12) n'est pas une alerte : ni logement ni commerce.
- 2026-12-16 : les conventions de sécurité, bilans de délinquance et arrestations pour des faits anciens (> 7 jours) ne sont pas des alertes.
- Saint-Raphaël, Fréjus, Draguignan et Marseille ne sont pas dans la zone (vérifier toujours dans `appli/data/zone.json`).

- 2026-12-16 : Var Actu « deux hommes armés surgissent » (Toulon) : faits du 18/11, annoncés le 15/12 par la police après interpellation → trop ancien, pas d'alerte. Toujours lire la date des faits dans l'article, pas celle de publication.

## Géocodage
- Toulon a 3 codes postaux (83000, 83100, 83200) : sans code dans l'article, n'en mettre aucun et filtrer avec `citycode=83137`.

## Requêtes utiles
- « cambriolage <commune> », « braquage <commune> », « incendie appartement <commune> », « home-jacking Var ».
- Leçons du 16 au 21/12 (résumé de 30 passages) : les recherches web génériques (« cambriolage Var », « braquage commerce ») ne renvoient que des archives, d'autres départements, des brocantes ou des spoilers de série (« Un si grand soleil ») ; ajouter une date ne marche pas ; WebSearch ne gère pas « OR ». Faire plutôt des recherches par commune, filtrées sur la presse locale (voir la consigne « Recherche web efficace »). Les flux RSS restent la meilleure source.
- Hors critères vus souvent : manifestations, tirs policiers après refus d'obtempérer (La Garde), trafics de stupéfiants, accidents de la route, conseils de prévention (vols de colis) → pas d'alerte.
- Un même incendie peut être décrit avec deux adresses (Hyères : « traverse du Béal » et « rue de Limans ») : comparer date, heure et nombre d'évacués avant de créer une alerte → ajouter la source, pas de doublon.

## Sites qui refusent (robots interdits ou abonnement : ne pas contourner)
- (réseau ouvert à tout internet depuis le 01/01/2027 : plus aucun site à faire autoriser)

## Règle d'écriture de cette mémoire
- Le compte rendu de chaque passage va dans le journal (`scripts/journal.py --note`), PAS ici.
- Ici, seulement des leçons durables (une source qui change, un piège, une requête qui marche), rangées dans la bonne rubrique, 1 à 2 lignes chacune, 60 lignes max au total.
