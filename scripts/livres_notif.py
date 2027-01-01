#!/usr/bin/env python3
"""Notifie les résidences qui viennent d'être livrées (nouvelle livraison, ou chantier / permis passé en « livré »).

Lancé par l'agent sécurité à chaque passage (il est le seul à avoir le canal ntfy, qui ne doit jamais être écrit
dans le dépôt) :
    python3 scripts/livres_notif.py --canal <canal>        → envoie une notification par nouvelle livraison
    python3 scripts/livres_notif.py                        → montre seulement ce qui serait envoyé
    python3 scripts/livres_notif.py --init                 → marque tout l'existant comme déjà signalé (sans envoi)

Mémorise les éléments déjà signalés dans appli/data/livraisons-notifiees.json (à publier avec publier.sh).
Seules les livraisons de moins de 6 mois sont signalées (une vieille copropriété découverte après coup n'est pas
une « nouvelle livraison »).
"""
import argparse, datetime as dt, json, sys, urllib.request

D = "appli/data/"
ETAT = D + "livraisons-notifiees.json"
SITE = "https://sullivanphilippe83-dev.github.io/veille-zone/"
MAX_PAR_PASSAGE = 10


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--canal")
    ap.add_argument("--init", action="store_true")
    a = ap.parse_args()
    ev = json.load(open(D + "evenements.json", encoding="utf-8"))
    try:
        deja = set(json.load(open(ETAT, encoding="utf-8"))["ids"])
    except (OSError, ValueError, KeyError):
        deja = set()
    livres = [e for e in ev if e.get("type") == "livraison" and e.get("agent") == "immobilier"]
    if a.init:
        deja |= {e["id"] for e in livres}
        json.dump({"ids": sorted(deja)}, open(ETAT, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        print(f"# {len(deja)} livraisons marquées comme déjà signalées")
        return
    lim = (dt.date.today() - dt.timedelta(days=183)).isoformat()
    neufs = [e for e in livres if e["id"] not in deja and (e.get("date_evenement") or "9999")[:10] >= lim]
    neufs.sort(key=lambda e: e.get("date_evenement") or "", reverse=True)
    if not neufs:
        print("# Aucune nouvelle livraison à signaler")
        return
    envoyes, echecs = 0, 0
    for e in neufs[:MAX_PAR_PASSAGE]:
        nb = e.get("nb_logements") or e.get("logements")
        txt = (e.get("cible_nom") or e.get("titre") or "Résidence") + (f" · {nb} logements" if nb else "")
        if e.get("date_evenement"):
            txt += " · livrée le " + dt.date.fromisoformat(e["date_evenement"][:10]).strftime("%d/%m/%Y")
        msg = {"title": f"Résidence livrée – {e.get('commune', '')}", "message": txt, "tags": ["house_with_garden"],
               "priority": 4, "click": SITE + "#alerte=" + e["id"]}
        print("→", msg["title"], "|", txt)
        if not a.canal:
            continue
        msg["topic"] = a.canal
        try:
            req = urllib.request.Request("https://ntfy.sh/", data=json.dumps(msg).encode(),
                                         headers={"Content-Type": "application/json"})
            urllib.request.urlopen(req, timeout=20)
            deja.add(e["id"]); envoyes += 1
        except Exception as x:  # l'alerte reste publiée, on retentera au prochain passage
            print("  échec :", x); echecs += 1
    if a.canal:
        # au-delà de MAX_PAR_PASSAGE (gros import), on ne bombarde pas : le reste est marqué sans notification
        for e in neufs[MAX_PAR_PASSAGE:]:
            deja.add(e["id"])
        json.dump({"ids": sorted(deja)}, open(ETAT, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        print(f"# {envoyes} notification(s) envoyée(s), {echecs} échec(s), {max(0, len(neufs) - MAX_PAR_PASSAGE)} marquée(s) sans envoi")
    else:
        print(f"# {len(neufs)} livraison(s) à signaler (aperçu, rien envoyé)")


if __name__ == "__main__":
    main()
