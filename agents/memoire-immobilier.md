# Mémoire de l'agent immobilier

Leçons apprises au fil des passages. Lue au début de chaque passage, mise à jour à la fin (120 lignes max).

## Sources
- 2026-12-16 : `python3 scripts/permis.py` (base Sitadel officielle, mise à jour vers le 20 de chaque mois) est la source la plus fiable : numéro de permis, adresse, nombre de logements, demandeur.
- 2026-12-16 : Immoneuf bloque les robots (Cloudflare). Explorimmo, Plan Immobilier et Le Site Immo donnent les mêmes informations.
- 2026-12-16 : Nexity répond normalement ; Cogedim et Bouygues Immobilier ont des pages programmes lisibles.
- 2026-12-16 : les sites d'annonces donnent rarement l'adresse exacte : la chercher sur la page du promoteur ou dans Sitadel (même promoteur, même commune).

## Sitadel
- 2026-12-17 : 1er import de 20 permis (≥5 logements, août-oct 2026) en `immo-permis-<n° PC>`. Les accents des adresses Sitadel sont corrompus (« RaãÂPublique ») : corriger à la main. Ne pas mettre de n° de rue dans `lieu`. À rapprocher des programmes existants (ex. Cogedim La Seyne 69 logts, Bouygues Six-Fours 80 logts) pour trouver le nom commercial.

- 2026-12-24 : fin de mois, l'édition Sitadel « du mois » n'est publiée que ~le 30 : permis.py et livraisons.py (corrigés) prennent l'édition précédente. 28/12 : livraisons.py ne géocode plus que les nouvelles livraisons (≈ 15 s au lieu de 8 min) et ne réécrit evenements.json que s'il y a du nouveau.

## Géocodage
- 2026-12-16 : l'API adresse peut ne pas répondre (HTTP 000) : réessayer avant de se rabattre sur la mairie.

## Pistes non vérifiées (à confirmer sur une page promoteur, mairie ou Sitadel avant d'ajouter)
- L'Oustau, Ollioules (Vinci, livraison 2028) ; 15 lots, Cogolin (T3 2027) ; Villa Terracotta, Bormes (23 logts) ; Le Domaine des Violettes, Hyères (Bouygues, livraison T4 2026) ; L'Ariel et Bleu Calade, Toulon (Bouygues).
- Les recherches génériques « programmes neufs Var livraison » ne donnent que des agrégateurs sans date fiable : chercher plutôt par promoteur (pages programmes Bouygues, Nexity, Cogedim, Vinci) et par commune.

## Programmes suivis (à compléter)
- Hélio Marin (Hyères, Ingeprim, ~80 logts, livraison 2028) : adresse trouvée 28/12 : 590 bd de la Marine (ex-institut Hélio Marin), géocodée.
- Cap Méditerranée (La Ciotat, Bouygues, 915 av. Fernand Gassion) : nombre de logements inconnu.
- Les Bastides Ensoleillées (Carcès, Daprom) : adresse exacte inconnue.

- Terrasses du Fort (Six-Fours) : adresse trouvée 22/12 (av. Laënnec, Les Nouveaux Constructeurs). Clos des Palmiers (Hyères, Promogim) : 22/12 seule adresse trouvée = agence (263 av. Jean Moulin), non retenue ; livraison 2028.

- Carqueiranne La Trélette (Cogedim, ~134 logts dont 35 sociaux) : ajouté 24/12 en mairie, adresse/chemin à trouver (géocodage « chemin de la Trélette » sans résultat). 26/12 : sources discordantes (info.fr parle de « La Trenette », 171 logts, permis préfet juin 2026 ; Cogedim a une page « chemin de la Grillonne » 76 logts, autre programme ?) : non tranché, ne pas modifier sans source officielle. 27/12 : 2 sources (Var-Matin + Var Actu) = 134 logts/35 sociaux, permis modificatif signé par le préfet (SRU) → passé « confirmé » ; adresse toujours à trouver.

## Tour des sources (date de dernière visite, la plus ancienne en premier)
- 2027-01-01 : découvert bouygues-immobilier-corporate.com/press-release (communiqués de livraison, PDF) et galivel.com (communiqués Promogim) : utiles ; WebFetch ne lit pas les PDF, les télécharger puis `pdftotext`. Bouygues corporate a renvoyé 503 (réessayer).
- (aucune visitée pour l'instant : commencer par Var Habitat, Toulon Habitat Méditerranée, Nexity, Bouygues Immobilier)

## Rattrapage (dernière recherche complète par commune)
- 2027-01-01 : Solliès-Pont, Sanary-sur-Mer. 2027-01-02 : Toulon, Brignoles, Saint-Maximin, Cuers (rien de nouveau ; WebSearch ne renvoie que des agrégateurs).
- 2027-01-01 : Sitadel relancé sur fenêtres glissantes (livraisons 400 j, chantiers 3 ans, permis 3+ logements) : +1 livraison, +31 chantiers, +3 permis.

## Sites qui refusent (robots interdits ou abonnement : ne pas contourner)
- (réseau ouvert à tout internet depuis le 01/01/2027 : plus aucun site à faire autoriser)

## Règle d'écriture de cette mémoire
- Le compte rendu de chaque passage va dans le journal (`scripts/journal.py --note`), PAS ici.
- Ici, seulement des leçons durables et les pistes à vérifier, rangées dans la bonne rubrique, 60 lignes max au total.
