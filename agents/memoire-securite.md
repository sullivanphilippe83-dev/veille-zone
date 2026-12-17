# Mémoire de l'agent sécurité

Leçons apprises au fil des passages. Lue au début de chaque passage, mise à jour à la fin (120 lignes max).

## Sources
- 2026-12-16 : le flux RSS de Var-Matin (nicematin.com/var/rss) a marché le matin puis répond 406 (refus des robots) l'après-midi. Ne pas chercher à contourner ; s'il échoue 3 passages de suite, le retirer de scripts/flux.py.
- 2026-12-16 : `python3 scripts/flux.py securite` est la meilleure entrée : flux RSS d'ici Provence, France 3 Var, Var Actu, Presse Agence, actu.fr et Var-Matin.
- 2026-12-16 : Var Actu et France 3 Var publient vite et donnent souvent le quartier ou la rue. Les communiqués des pompiers (SDIS 83) sont repris par Var Actu.
- 2026-12-16 : la page faits-divers d'ici Provence (`/theme/faits-divers`) répond 404 : passer par les flux RSS.
- 2026-12-16 : TPBM (redirigé vers mesinfos.fr) et les pages de Var-Matin bloquent les robots : ne pas insister, Var-Matin est lu via son flux RSS.

## Périmètre et faux positifs
- 2026-12-16 : un incendie de bateaux (port Saint-Pierre, Hyères, 15/12) n'est pas une alerte : ni logement ni commerce.
- 2026-12-16 : les conventions de sécurité, bilans de délinquance et arrestations pour des faits anciens (> 7 jours) ne sont pas des alertes.
- Saint-Raphaël, Fréjus, Draguignan et Marseille ne sont pas dans la zone (vérifier toujours dans `appli/data/zone.json`).

- 2026-12-16 : Var Actu « deux hommes armés surgissent » (Toulon) : faits du 18/11, annoncés le 15/12 par la police après interpellation → trop ancien, pas d'alerte. Toujours lire la date des faits dans l'article, pas celle de publication.

## Géocodage
- Toulon a 3 codes postaux (83000, 83100, 83200) : sans code dans l'article, n'en mettre aucun et filtrer avec `citycode=83137`.

## Requêtes utiles
- « cambriolage <commune> », « braquage <commune> », « incendie appartement <commune> », « home-jacking Var ».

## Sites à faire autoriser
- (aucun pour l'instant)

- 2026-12-16 (passage 15h) : Var Actu + Presse Agence recoupent bien les incendies d'immeuble (Hyères, traverse du Béal). Géocodage « traverse du Béal 83400 Hyères » + citycode OK. Toulon « hommes armés » du 18/11 revu : toujours trop ancien.
- 2026-12-16 (passage 17h) : flux = rien de nouveau (Hyères immeuble déjà publié, Toulon braquage du 18/11 trop ancien). WebSearch générique ne renvoie que des bilans/archives : les flux RSS restent la meilleure source.
- 2026-12-16 (passage 21h) : flux + 2 recherches web = rien de nouveau dans la zone ; la recherche web ne renvoie que des archives (Six-Fours mars 2026) ou d'autres départements.
- 2026-12-17 (passage 6h) : flux (11 articles, tous déjà traités ou hors critères) + 3 recherches web = rien de nouveau ; la recherche « cambriolage Var <date> » renvoie des spoilers de série TV (Un si grand soleil) : l'éviter.
