# Veille Zone – règles pour Claude

## Autonomie (décision du propriétaire, 16/12/2026)
Le propriétaire veut un outil 100 % autonome. Claude applique lui-même les améliorations
(appli, scripts, consignes et mémoires des agents, données) et les **pousse directement sur `main`
sans demander l'autorisation**, après les avoir testées. Il informe ensuite le propriétaire,
en français simple, de ce qu'il a fait.

Restent du ressort du propriétaire (lui demander ou lui expliquer quoi faire) :
1. réglages de l'environnement (fenêtre de validation). Depuis le 01/01/2027 le réseau est ouvert à tout internet (choix du propriétaire) : plus de site à faire autoriser ;
2. modifier le prompt des routines (sécurité, immobilier, bilan) : passer plutôt par les consignes `agents/*.md`, qui priment ;
3. décisions sensibles : supprimer des alertes vérifiées, changer la visibilité du site ou du dépôt.

## À ne jamais faire
- Écrire le canal ntfy dans le dépôt (il est public).
- Mettre un nom de personne ou une adresse précise de particulier dans les données.
- Contourner une protection anti-robots, un paywall ou un refus d'accès d'un site.

## Repères techniques
- Appli : `appli/index.html` (MapLibre + OpenFreeMap), service worker `appli/sw.js` (incrémenter `V` à chaque changement de l'appli).
- Données : `appli/data/*.json` ; contrôle qualité `scripts/verifier.py` ; publication `scripts/publier.sh` (vérifie que main a reçu le commit, recalcule `prospection.json`).
- Agents : consignes `agents/agent-*.md`, mémoires `agents/memoire-*.md`, retours du propriétaire `agents/retours.md`.
- Point d'amélioration automatique chaque lundi à 9 h 37 (heure de Paris).
- Toujours répondre en français.
