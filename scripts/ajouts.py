#!/usr/bin/env python3
"""Intègre les relevés terrain envoyés par le propriétaire depuis l'appli (« Envoyer à la veille »).

L'appli ouvre une « issue » GitHub du dépôt avec l'étiquette `ajout-terrain` et un bloc JSON
(type, nom, commune, lat, lng, nombres de maisons / appartements). Ce script lit ces issues et ajoute
(ou met à jour) un élément `immo-terrain-<numéro>` dans appli/data/evenements.json.

Usage : python3 scripts/ajouts.py [--essai]
"""
import json, re, subprocess, sys
from datetime import datetime

REPO = "sullivanphilippe83-dev/veille-zone"
D = "appli/data/"
TYPES = {"programme-neuf", "lotissement", "livraison", "mise-en-vente", "permis", "construction", "residence"}
NOMS = {"programme-neuf": "Programme neuf", "lotissement": "Lotissement", "livraison": "Résidence livrée",
        "mise-en-vente": "Mise en vente", "permis": "Permis de construire", "construction": "En construction",
        "residence": "Résidence existante"}


def issues():
    chemin = f"repos/{REPO}/issues?labels=ajout-terrain&state=all&per_page=100"
    r = subprocess.run(["gh", "api", chemin], capture_output=True, text=True)
    if r.returncode != 0:  # sans gh : API publique
        r = subprocess.run(["curl", "-s", "-m", "30", "https://api.github.com/" + chemin], capture_output=True, text=True)
    try:
        return json.loads(r.stdout)
    except ValueError:
        print("ÉCHEC : issues GitHub illisibles"); return []


def main():
    ev = json.load(open(D + "evenements.json", encoding="utf-8"))
    communes = {c[0] for c in json.load(open(D + "communes.json", encoding="utf-8"))}
    par_id = {e["id"]: e for e in ev}
    n_new = n_maj = 0
    for it in issues():
        if not isinstance(it, dict) or "pull_request" in it:
            continue
        if (it.get("user") or {}).get("login") != REPO.split("/")[0]:
            continue  # seuls les relevés du propriétaire du dépôt sont pris en compte
        m = re.search(r"```json\s*(\{.*?\})\s*```", it.get("body") or "", re.S)
        if not m:
            continue
        try:
            d = json.loads(m.group(1))
            lat, lng = float(d["lat"]), float(d["lng"])
        except (ValueError, KeyError, TypeError):
            continue
        t = d.get("type") if d.get("type") in TYPES else "residence"
        commune = d.get("commune") if d.get("commune") in communes else None
        if not commune:
            continue
        num = lambda k: int(d[k]) if str(d.get(k) or "").isdigit() else None
        mai, app, tot = num("nb_maisons"), num("nb_appartements"), num("nb_logements")
        nom = (d.get("nom") or NOMS[t])[:80]
        compo = ", ".join(x for x in [f"{mai} maisons" if mai else "", f"{app} appartements" if app else ""] if x)
        eid = f"immo-terrain-{it['number']}"
        e = dict(id=eid, agent="immobilier", type=t, cible="residence", cible_nom=nom, titre=f"{NOMS[t]} – {nom}",
                 resume=f"Relevé terrain du propriétaire{(' : ' + compo) if compo else ''}.", commune=commune, lieu="",
                 lat=round(lat, 6), lng=round(lng, 6), precision="adresse", date_evenement=(d.get("date") or it["created_at"])[:10],
                 date_detection=it["created_at"], sources=[{"nom": "Relevé terrain du propriétaire", "url": it["html_url"]}],
                 fiabilite="confirmé", nb_maisons=mai, nb_appartements=app, nb_logements=tot or ((mai or 0) + (app or 0)) or None)
        if it.get("state") == "closed" and eid not in par_id:
            continue  # relevé retiré par le propriétaire avant import
        if eid in par_id:
            ancien = par_id[eid]
            garde = {k: ancien[k] for k in ("resume", "sources", "fiabilite", "maj") if k in ancien and k != "resume"}
            if any(ancien.get(k) != e.get(k) for k in ("type", "cible_nom", "lat", "lng", "nb_maisons", "nb_appartements")):
                ancien.update({k: v for k, v in e.items() if k not in garde and k != "resume"}, maj=datetime.now().astimezone().isoformat(timespec="seconds"))
                n_maj += 1
            continue
        ev.append(e); par_id[eid] = e; n_new += 1
        print(f"+ {commune} – {NOMS[t]} – {nom}")
    ev.sort(key=lambda e: e.get("date_detection", ""), reverse=True)
    print(f"# Relevés terrain : {n_new} ajoutés, {n_maj} mis à jour")
    if "--essai" not in sys.argv and (n_new or n_maj):
        json.dump(ev, open(D + "evenements.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
