# Mémoire de l'agent immobilier

Leçons apprises au fil des passages. Lue au début de chaque passage, mise à jour à la fin (120 lignes max).

## Sources
- 2026-12-16 : `python3 scripts/permis.py` (base Sitadel officielle, mise à jour vers le 20 de chaque mois) est la source la plus fiable : numéro de permis, adresse, nombre de logements, demandeur.
- 2026-12-16 : Immoneuf bloque les robots (Cloudflare). Explorimmo, Plan Immobilier et Le Site Immo donnent les mêmes informations.
- 2026-12-16 : Nexity répond normalement ; Cogedim et Bouygues Immobilier ont des pages programmes lisibles.
- 2026-12-16 : les sites d'annonces donnent rarement l'adresse exacte : la chercher sur la page du promoteur ou dans Sitadel (même promoteur, même commune).

## Géocodage
- 2026-12-16 : l'API adresse peut ne pas répondre (HTTP 000) : réessayer avant de se rabattre sur la mairie.

## Programmes suivis (à compléter)
- Cap Méditerranée (La Ciotat, Bouygues, 915 av. Fernand Gassion) : nombre de logements inconnu.
- Les Bastides Ensoleillées (Carcès, Daprom) : adresse exacte inconnue.

## Sites à faire autoriser
- (aucun pour l'instant)
