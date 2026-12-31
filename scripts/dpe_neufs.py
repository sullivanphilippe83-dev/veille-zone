#!/usr/bin/env python3
"""Résidences livrées récemment, d'après les diagnostics de performance énergétique (DPE) des logements
NEUFS (Ademe, open data mis à jour chaque semaine : data.ademe.fr, jeu « dpe02neuf »).

Chaque logement neuf reçoit un DPE à son achèvement : plusieurs DPE neufs à la même adresse = résidence
qui vient d'être livrée. C'est la source la plus rapide (quelques semaines de délai).

- Appartements : regroupés par adresse (et adresses voisines < 60 m) ; 3 DPE ou plus → résidence.
- Maisons : regroupées par rue (< 200 m) ; 5 DPE ou plus → lotissement livré. Position = milieu du groupe,
  sans numéro (jamais l'adresse d'une maison de particulier).
- Élément immobilier déjà suivi à moins de 150 m : on le complète (nombre de DPE neufs) ; un chantier
  dont au moins la moitié des logements a reçu son DPE passe en « livré ».
- Sinon : nouvel élément `livraison`, id `immo-dpe-<identifiant d'adresse>`.

Usage : python3 scripts/dpe_neufs.py [--mois 12] [--essai]
"""
import json, math, subprocess, sys, time, urllib.parse
from datetime import date, datetime, timedelta

D = "appli/data/"
API = "https://data.ademe.fr/data-fair/api/v1/datasets/dpe02neuf/lines"
PAGE = "https://data.ademe.fr/datasets/dpe02neuf"
IMMO = {"livraison", "construction", "programme-neuf", "permis", "mise-en-vente", "lotissement", "residence"}
CHAMPS = "identifiant_ban,adresse_ban,nom_rue_ban,code_insee_ban,_geopoint,date_etablissement_dpe,type_batiment"


def arg(nom, defaut):
    return sys.argv[sys.argv.index(nom) + 1] if nom in sys.argv else defaut


def km(a, b, c, d):
    return math.hypot((a - c) * 111.2, (b - d) * 111.2 * math.cos(math.radians(a)))


def get(url):
    for i in range(4):
        r = subprocess.run(["curl", "-s", "-m", "90", url], capture_output=True)
        try:
            return json.loads(r.stdout)
        except Exception:
            time.sleep(3 * (i + 1))
    raise RuntimeError("Ademe injoignable")


def lire(dep, depuis):
    q = f"code_departement_ban:{dep} AND date_etablissement_dpe:[{depuis} TO *]"
    url = API + "?" + urllib.parse.urlencode({"size": 1000, "select": CHAMPS, "qs": q})
    out = []
    while url:
        d = get(url)
        out += d.get("results", [])
        url = d.get("next") if d.get("results") else None
    return out


def grouper(lignes, rayon):
    groupes = []
    for x in lignes:
        for g in groupes:
            if g["insee"] == x["insee"] and km(g["lat"], g["lng"], x["lat"], x["lng"]) < rayon:
                g["l"].append(x)
                break
        else:
            groupes.append({"insee": x["insee"], "lat": x["lat"], "lng": x["lng"], "l": [x]})
    return groupes


def main():
    mois, essai = int(arg("--mois", "12")), "--essai" in sys.argv
    depuis = (date.today() - timedelta(days=int(mois * 30.44))).isoformat()
    cp = json.load(open(D + "codes-postaux.json", encoding="utf-8"))
    insee = {v["insee"]: c for c, v in cp.items()}
    lignes = []
    for dep in sorted({i[:2] for i in insee}):
        for x in lire(dep, depuis):
            if x.get("code_insee_ban") in insee and x.get("_geopoint"):
                la, ln = map(float, x["_geopoint"].split(","))
                lignes.append(dict(x, insee=x["code_insee_ban"], lat=la, lng=ln))
    if not lignes:
        print("ÉCHEC : aucun DPE lu"); sys.exit(1)
    apparts = grouper(sorted([x for x in lignes if x.get("type_batiment") in ("appartement", "immeuble")],
                             key=lambda x: x.get("identifiant_ban") or ""), 0.06)
    maisons = grouper([x for x in lignes if x.get("type_batiment") == "maison"], 0.2)
    progs = [("appartements", g) for g in apparts if len(g["l"]) >= 3] + [("maisons", g) for g in maisons if len(g["l"]) >= 5]

    ev = json.load(open(D + "evenements.json", encoding="utf-8"))
    connus = {i for e in ev for i in e.get("dpe", [])} | {e["id"][9:] for e in ev if e["id"].startswith("immo-dpe-")}
    immo = [e for e in ev if e.get("type") in IMMO and e.get("lat") is not None]
    maintenant = datetime.now().astimezone().isoformat(timespec="seconds")
    src = {"nom": "DPE des logements neufs (Ademe)", "url": PAGE}
    nouveaux = enrichis = livres = 0
    for genre, g in sorted(progs, key=lambda t: -len(t[1]["l"])):
        ids = sorted({x.get("identifiant_ban") or f"{x['insee']}_{x['lat']:.4f}_{x['lng']:.4f}" for x in g["l"]})
        if any(i in connus for i in ids):
            continue
        n = len(g["l"])
        la = sum(x["lat"] for x in g["l"]) / n
        ln = sum(x["lng"] for x in g["l"]) / n
        commune = insee[g["insee"]]
        d1 = min(x["date_etablissement_dpe"] for x in g["l"])
        d2 = max(x["date_etablissement_dpe"] for x in g["l"])
        rue = max((x.get("nom_rue_ban") or "" for x in g["l"]), key=len)
        texte = f"{n} DPE de {genre} neufs établis entre le {d1} et le {d2}"
        proche = sorted(((km(la, ln, e["lat"], e["lng"]), e) for e in immo if e.get("commune") == commune), key=lambda t: t[0])
        if proche and proche[0][0] < 0.15:
            e = proche[0][1]
            e["dpe"] = sorted(set(e.get("dpe", [])) | set(ids))
            e["dpe_neufs"] = (e.get("dpe_neufs") or 0) + n
            if not any(s.get("url") == PAGE for s in e.get("sources", [])):
                e.setdefault("sources", []).append(src)
            e["resume"] = (e.get("resume", "") + f" Diagnostics énergie : {texte}.").strip()
            if e.get("type") in ("construction", "permis", "programme-neuf") and e.get("agent") != "moi" \
                    and e["dpe_neufs"] >= max(3, 0.5 * (e.get("nb_logements") or 0)):
                e.update(type="livraison", date_evenement=d2,
                         titre=e.get("titre", "").replace("En construction", "Livré").replace("Résidence vendue sur plan", "Résidence livrée"))
                livres += 1
                print(f"✓ {commune} : {e['id']} passe en « livré » ({e['dpe_neufs']} DPE neufs)")
            e["maj"] = maintenant
            connus |= set(ids); enrichis += 1
            continue
        e = dict(id=f"immo-dpe-{ids[0]}", agent="immobilier", type="livraison", cible="residence",
                 cible_nom=f"Livré {d2[5:7]}/{d2[:4]} – {n} {genre}" + (f" – {rue}" if rue else ""),
                 titre=f"Livré – {n} {genre} neufs à {commune}",
                 resume=(f"{texte[0].upper() + texte[1:]} : logements neufs achevés, résidence livrée récemment. "
                         "Nombre de logements = nombre de DPE publiés (peut être inférieur au total réel)."),
                 commune=commune, lieu=rue, lat=round(la, 5), lng=round(ln, 5),
                 precision="adresse" if genre == "appartements" else "rue",
                 date_evenement=d2, date_detection=maintenant, sources=[src], fiabilite="confirmé",
                 nb_logements=n, **({"nb_appartements": n} if genre == "appartements" else {"nb_maisons": n}),
                 dpe_neufs=n, dpe=ids)
        ev.append(e); immo.append(e); connus |= set(ids); nouveaux += 1
        print(f"+ {d2} {commune} – {e['cible_nom']}")
    print(f"\n# DPE neufs depuis le {depuis} : {len(lignes)} logements, {len(progs)} résidences/lotissements : "
          f"{nouveaux} ajoutés, {enrichis} éléments enrichis dont {livres} passés en « livré »")
    if not essai and (nouveaux or enrichis):
        ev.sort(key=lambda e: e.get("date_detection", ""), reverse=True)
        json.dump(ev, open(D + "evenements.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
