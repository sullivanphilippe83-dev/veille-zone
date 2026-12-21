# Mémoire de l'agent sécurité

Leçons apprises au fil des passages. Lue au début de chaque passage, mise à jour à la fin (120 lignes max).

## Sources
- 2026-12-16 : le flux RSS de Var-Matin (nicematin.com/var/rss) a marché le matin puis répond 406 (refus des robots) l'après-midi. Ne pas chercher à contourner (pas de changement d'identité du navigateur).
- 2026-12-16 : `python3 scripts/flux.py securite` est la meilleure entrée : flux RSS d'ici Provence, France 3 Var, Var Actu, Presse Agence, Var-Matin (intermittent) et actu.fr.
- 2026-12-17 : le flux Var-Matin est intermittent (406 à 15 h, 18 h, 21 h et 6 h, mais lu à 5 h et à 8 h) : on le garde, flux.py retente une fois après 20 s. Quand il échoue, passe par les extraits du moteur de recherche (WebSearch) et recoupe avec une autre source. flux.py affiche « ATTENTION » après 3 échecs de suite (on garde la source) et « ALERTE » après plus d'une journée d'échecs (on la retire).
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
- 2026-12-17 (passage 9h) : flux (La Garde tirs de police après refus d'obtempérer = pas logement/commerce, ignoré) + 3 recherches web = rien de nouveau ; les requêtes génériques renvoient brocantes/stats.
- 2026-12-17 (passage 12h) : flux (La Garde tirs policiers, Hyères arme+drogue, trafics centre Var = hors critères) + 2 recherches web = rien de nouveau ; « cambriolage Var <date> » renvoie encore Un si grand soleil, « braquage commerce » renvoie des brocantes.
- 2026-12-17 (passage 15h) : flux (La Garde tirs policiers, Hyères arme+drogue, Barjols trafics = hors critères) + 3 recherches web = rien de nouveau ; le titre « incendie d'immeuble Toulon » vu en recherche n'a pas pu être lu ni daté : à recouper au prochain passage.
- 2026-12-17 (passage 18h) : flux (La Garde tirs policiers, Hyères arme+drogue/brigades, Barjols trafics = hors critères) + 2 recherches web = rien de nouveau ; l'incendie d'immeuble Toulon vu au passage 15h reste introuvable/non daté (probablement archive) ; La Crau 12/12 déjà publié.
- 2026-12-17 (passage 21h) : flux (La Garde tirs policiers, Hyères brigades/arme, Barjols trafics = hors critères) + 2 recherches web (cambriolage/braquage commerce Var, incendie appartement Toulon/La Seyne/Hyères) = rien de nouveau, que des archives. ALERTE flux.py sur Var-Matin (3 échecs) : conservé car il répond par intermittence (lu à 5 h et 8 h le 17/12).
- 2026-12-18 (passage 6h) : flux (23 articles : tirs policiers La Garde, Hyères arme/brigades, manifestations Aubagne = hors critères) + 1 recherche web = rien de nouveau. Var-Matin « feu d'appartement rue de Limans, Hyères, 16/12 » = même incendie que traverse du Béal (12h30, 12 évacués) : source ajoutée, pas de doublon.

- 2026-12-18 : Var-Matin a échoué à 9 h, 15 h, 18 h et 21 h le 17/12 mais a marché à 12 h et à 6 h le 18/12 (il a permis de compléter l'incendie de Hyères) : source intermittente à garder.
- 2026-12-18 (passage 9h) : flux (tirs policiers La Garde, Hyères arme/brigades, interdictions manif Toulon = hors critères) + 2 recherches web (cambriolage Var, incendie/braquage Toulon-La Seyne-Hyères) = rien de nouveau ; Var-Matin lu ce passage.
- 2026-12-18 (passage 12h) : flux (23 articles : tirs policiers La Garde, Hyères arme/brigades, Barjols trafics = hors critères) + 3 recherches web = rien de nouveau ; Var-Matin en échec ; cambriolages Ehpad (Arles, 10/12) hors zone/trop ancien.
- 2026-12-18 (passage 15h) : flux (manifestations Toulon/Aubagne, tirs policiers La Garde, Hyères arme = hors critères) + 1 recherche web + presseagence « Toulon 4 confinés » (daté 2024, archive) = rien de nouveau ; Var-Matin en échec.
- 2026-12-18 (passage 18h) : flux (manifestations Toulon/Aubagne, tirs policiers La Garde, Hyères arme/brigades = hors critères) + 2 recherches web = rien de nouveau ; Var-Matin lu ; les requêtes avec « OR » ne sont pas gérées par WebSearch.
- 2026-12-18 (passage 21h) : flux (14 articles : tirs policiers La Garde, Hyères arme/brigades, manifestations Toulon/Aubagne = hors critères) + 3 recherches web = rien de nouveau ; incendie maison Fréjus 17/12 hors zone ; Var-Matin en échec.
- 2026-12-19 (passage 6h) : flux (22 articles : tirs policiers La Garde, manifestations Toulon/Aubagne, Hyères arme/brigades = hors critères) + 3 recherches web (cambriolage Var, braquage commerce, incendie appartement) = rien de nouveau ; Var-Matin lu ; « vols de colis boîtes aux lettres » (Var Actu 18/12) = conseil de prévention, pas un incident.
- 2026-12-19 (passage 9h) : flux (tirs policiers La Garde, manifestations 19/12 Toulon/Aubagne, gendarmes Saint-Tropez = hors critères) + 3 recherches web (cambriolage Var, incendie, braquage commerce) = rien de nouveau ; Var-Matin lu ; braquage domicile Toulon (interpellations 01/12) trop ancien.
- 2026-12-19 (passage 12h) : flux (motard La Seyne, tirs policiers La Garde, manifestations, gendarmes Saint-Tropez = hors critères) + 2 recherches web (cambriolage Var, incendie appartement) = rien de nouveau ; Var-Matin lu ; recherches web = archives presseagence non datées.
- 2026-12-19 (passage 15h) : flux (10 articles : motard La Seyne, tirs policiers La Garde, manifestations Toulon/Aubagne = hors critères) + 3 recherches web (cambriolage Var, incendie appartement, braquage commerce) = rien de nouveau ; Var-Matin en échec ; recherches = archives (Hyères août, La Seyne octobre).
- 2026-12-19 (passage 18h) : flux (9 articles : manifestations Toulon, motard La Seyne, tirs policiers La Garde = hors critères) + 3 recherches web (cambriolage Var, incendie, braquage commerce) = rien de nouveau ; Var-Matin en échec ; Hyères immeuble déjà publié.
- 2026-12-19 (passage 21h) : flux (manifestations interdites Toulon 19/12, tirs policiers La Garde, motard La Seyne, dette de stupéfiants Brignoles = hors critères) + 2 recherches web = rien de nouveau ; recherches web ne renvoient que archives.
- 2026-12-20 (passage 6h) : flux (17 articles : manifestations Toulon 19/12, motard La Seyne, tirs policiers La Garde, Nans-les-Pins stupéfiants = hors critères) + 3 recherches web (cambriolage Var, incendie appartement, braquage commerce) = rien de nouveau ; Var-Matin lu ; recherches = archives.
- 2026-12-20 (passage 9h) : flux (9 articles : manifestations Toulon, motard La Seyne, tirs policiers La Garde = hors critères) + 3 recherches web (cambriolage Var, braquage commerce, incendie appartement) = rien de nouveau ; Var-Matin en échec ; recherches = archives non datées.
- 2026-12-20 (passage 12h) : flux (15 articles : manifestations Toulon 19/12, motard La Seyne, tirs policiers La Garde, Nans-les-Pins stupéfiants = hors critères) + 3 recherches web (cambriolage Var, incendie appartement, braquage commerce) = rien de nouveau ; Var-Matin lu ; recherches = archives.
- 2026-12-20 (passage 15h) : flux (7 articles : manifestations Toulon, motard La Seyne, tirs policiers La Garde, agendas = hors critères) + 3 recherches web (cambriolage Var, braquage commerce, incendie appartement) = rien de nouveau ; Var-Matin en échec ; recherches = autres départements/archives.
- 2026-12-20 (passage 18h) : flux (accident DN7 Tourves, manifestations, agendas = hors critères) + 3 recherches web (cambriolage Var, incendie appartement, braquage commerce) = rien de nouveau ; Var-Matin lu ; recherches = archives/brocantes.
- 2026-12-20 (passage 21h) : flux (13 articles : accident DN7 Tourves, manifestations Toulon, motard La Seyne = hors critères) + 3 recherches web (cambriolage Var, incendie appartement, braquage commerce) = rien de nouveau ; Var-Matin lu ; recherches = archives (feu spa Le Beausset 10/12 trop ancien).
- 2026-12-21 (passage 6h) : flux (6 articles : accident DN7 Tourves, manifestations Toulon, motard La Seyne, agenda = hors critères) + 3 recherches web (cambriolage Var, incendie appartement, braquage commerce) = rien de nouveau ; Var-Matin en échec ; recherches = archives.
- 2026-12-21 (passage 9h) : flux (manifestations Toulon 19/12, motard La Seyne, Nans-les-Pins stupéfiants, fête foraine Hyères = hors critères) + 3 recherches web (cambriolage Var, incendie appartement, braquage commerce) = rien de nouveau ; Var-Matin lu ; recherches = archives.
