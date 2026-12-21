# Mémoire de l'agent immobilier

Leçons apprises au fil des passages. Lue au début de chaque passage, mise à jour à la fin (120 lignes max).

## Sources
- 2026-12-16 : `python3 scripts/permis.py` (base Sitadel officielle, mise à jour vers le 20 de chaque mois) est la source la plus fiable : numéro de permis, adresse, nombre de logements, demandeur.
- 2026-12-16 : Immoneuf bloque les robots (Cloudflare). Explorimmo, Plan Immobilier et Le Site Immo donnent les mêmes informations.
- 2026-12-16 : Nexity répond normalement ; Cogedim et Bouygues Immobilier ont des pages programmes lisibles.
- 2026-12-16 : les sites d'annonces donnent rarement l'adresse exacte : la chercher sur la page du promoteur ou dans Sitadel (même promoteur, même commune).

## Sitadel
- 2026-12-17 : 1er import de 20 permis (≥5 logements, août-oct 2026) en `immo-permis-<n° PC>`. Les accents des adresses Sitadel sont corrompus (« RaãÂPublique ») : corriger à la main. Ne pas mettre de n° de rue dans `lieu`. À rapprocher des programmes existants (ex. Cogedim La Seyne 69 logts, Bouygues Six-Fours 80 logts) pour trouver le nom commercial.

## Géocodage
- 2026-12-16 : l'API adresse peut ne pas répondre (HTTP 000) : réessayer avant de se rabattre sur la mairie.

## Programmes suivis (à compléter)
- Cap Méditerranée (La Ciotat, Bouygues, 915 av. Fernand Gassion) : nombre de logements inconnu.
- Les Bastides Ensoleillées (Carcès, Daprom) : adresse exacte inconnue.

## Sites à faire autoriser
- (aucun pour l'instant)
- 2026-12-17 : flux d'actualités du jour sans programme neuf nouveau (surtout incendies/logement social) ; pistes à creuser : Ollioules (promoteur centre-village), Cogolin (12 logements sociaux).
- 2026-12-18 : passage sans nouveauté : Sitadel (13 permis déjà importés), flux sans programme neuf. Pistes non vérifiées (annonces seulement) : L'Oustau Ollioules (Vinci, livraison 2028), 15 lots Cogolin (T3 2027) : chercher une page promoteur/mairie avant d'ajouter.
- 2026-12-19 : passage sans nouveauté : Sitadel (20 permis, tous déjà importés), flux = Noël/urbanisme seulement. Recherches Aubagne/Brignoles/Saint-Maximin/Hyères/Bormes : que des pages d'annonces sans date ni adresse (non retenues). Piste : Villa Terracotta (Bormes, 23 logts), Clos Azur Hyères (Promogim, 85 logts, livré 2024 : ancien).
- 2026-12-20 : ajout Hélio Marin (Hyères, Ingeprim, ~80 logts, livraison 2028) via flux Var-Matin ; adresse à préciser (sources discordantes : bd de la Marine / ch. de la Villette). Sitadel : aucun nouveau permis. API adresse n'a rien renvoyé pour « Boulevard de la Marine Hyères ».
- 2026-12-21 : passage sans nouveauté : Sitadel (20 permis, tous déjà importés), flux = permis de louer Brignoles, démolition Hélio-Marin (déjà suivi). Recherche générique « programmes neufs Var livraison » : seulement des agrégateurs sans date fiable (non retenus). Piste : Bouygues Le Domaine des Violettes (Hyères, livraison T4 2026), L'Ariel et Bleu Calade (Toulon) : vérifier sur bouygues-immobilier.com.
