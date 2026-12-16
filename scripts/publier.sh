#!/usr/bin/env bash
# Publie les données sur main et VÉRIFIE que GitHub les a bien reçues.
# Usage : bash scripts/publier.sh "Message du commit" fichier1 [fichier2 ...]
# Code de sortie 0 = publié et vérifié ; 1 = échec (le dire dans le résumé).
set -u
msg="$1"; shift
[ $# -gt 0 ] || { echo "ÉCHEC : aucun fichier à publier"; exit 1; }
for f in "$@"; do
  case "$f" in *.json) python3 -m json.tool "$f" >/dev/null || { echo "ÉCHEC : $f n'est pas un JSON valide"; exit 1; };; esac
done
for f in "$@"; do
  case "$f" in */evenements.json)
    python3 scripts/verifier.py "$f" || { echo "ÉCHEC : le contrôle qualité a trouvé des ERREURS (voir ci-dessus). Corrige-les puis relance."; exit 1; };;
  esac
done
# Le classement des secteurs à prospecter suit toujours les dernières données
case " $* " in *evenements.json*)
  python3 scripts/prospection.py -q && set -- "$@" appli/data/prospection.json || echo "ATTENTION : classement de prospection non recalculé";;
esac
git add -- "$@"
if git diff --cached --quiet; then echo "Rien à publier (aucun changement)."; exit 0; fi
git commit -m "$msg" || { echo "ÉCHEC : commit impossible"; exit 1; }
d=2
for i in 1 2 3 4 5; do
  git pull --rebase origin main || { git rebase --abort 2>/dev/null; echo "Conflit au pull (essai $i)"; }
  if git push origin HEAD:main; then
    git fetch origin main
    if [ "$(git rev-parse HEAD)" = "$(git rev-parse FETCH_HEAD)" ]; then
      echo "PUBLIÉ ET VÉRIFIÉ : $(git log --oneline -1)"; exit 0
    fi
    echo "Push annoncé mais main ne contient pas le commit (essai $i)"
  else
    echo "Push refusé ou coupé (essai $i)"
  fi
  sleep $d; d=$((d*2))
done
echo "ÉCHEC : les données ne sont PAS sur GitHub après 5 essais."
exit 1
