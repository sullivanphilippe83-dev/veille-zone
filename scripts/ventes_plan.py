#!/usr/bin/env python3
"""Résidences vendues sur plan (VEFA : vente en l'état futur d'achèvement) d'après les ventes immobilières
officielles DVF (DGFiP, géolocalisées par Etalab, mises à jour chaque semestre sur data.gouv.fr).

La date retenue est celle de la 1re vente sur plan (≈ lancement du chantier).
Une parcelle qui cumule plusieurs ventes sur plan est une résidence neuve en construction (ou livrée
depuis peu). Les parcelles voisines (moins de 80 m) sont regroupées en un seul programme.

- Élément immobilier déjà suivi à moins de 150 m : on lui ajoute le nombre de ventes sur plan et la source.
- Sinon : nouvel élément `construction`, id `immo-vefa-<parcelle>`.

Protection des données : on n'utilise ni les prix, ni les acheteurs (DVF n'en contient pas), seulement
le nombre de ventes, les dates et la position de la parcelle.

Usage : python3 scripts/ventes_plan.py [--min 3] [--essai]
"""
import csv, gzip, io, json, math, re, subprocess, sys
from collections import defaultdict
from datetime import date, datetime

D = "appli/data/"
DATASET = "https://www.data.gouv.fr/api/1/datasets/demandes-de-valeurs-foncieres-geolocalisees/"
PAGE = "https://www.data.gouv.fr/fr/datasets/demandes-de-valeurs-foncieres-geolocalisees/"
IMMO = {"livraison", "construction", "programme-neuf", "permis", "mise-en-vente", "lotissement", "residence"}
ABR = {"AV": "Avenue", "BD": "Boulevard", "CHE": "Chemin", "CH": "Chemin", "RTE": "Route", "IMP": "Impasse", "ALL": "Allée",
       "PL": "Place", "TRA": "Traverse", "RUE": "Rue", "MTE": "Montée", "COR": "Corniche", "LDT": "Lieu-dit", "QUA": "Quartier",
       "CRS": "Cours", "QUAI": "Quai", "RES": "Résidence", "LOT": "Lotissement", "SQ": "Square"}


def arg(nom, defaut):
    return sys.argv[sys.argv.index(nom) + 1] if nom in sys.argv else defaut


def km(a, b, c, d):
    return math.hypot((a - c) * 111.2, (b - d) * 111.2 * math.cos(math.radians(a)))


def voie(s):
    m = (s or "").split()
    if not m:
        return ""
    if m[0] in ABR:
        m[0] = ABR[m[0]]
    t = " ".join(w if w in ABR.values() else w.capitalize() for w in m)
    return re.sub(r"\b(De|Du|Des|La|Le|Les|Et|D|L)\b", lambda x: x.group(1).lower(), t).replace(" d ", " d'").replace(" l ", " l'")


def fichiers():
    d = json.loads(subprocess.run(["curl", "-s", "-m", "60", DATASET], capture_output=True).stdout)
    an = date.today().year
    garde = [r for r in d["resources"] if r["url"].endswith(".csv.gz") and re.search(rf"DVF ({an - 1}|{an})\b", r["title"])]
    return [r["url"] for r in garde]


def main():
    mini, essai = int(arg("--min", "3")), "--essai" in sys.argv
    cp = json.load(open(D + "codes-postaux.json", encoding="utf-8"))
    insee = {v["insee"]: c for c, v in cp.items()}
    urls = fichiers()
    if not urls:
        print("ÉCHEC : fichiers DVF introuvables"); sys.exit(1)
    parc = defaultdict(lambda: {"mut": set(), "dates": [], "voies": set()})
    for u in urls:
        p = subprocess.Popen(["curl", "-s", "-m", "1200", "--retry", "3", u], stdout=subprocess.PIPE)
        for x in csv.DictReader(io.TextIOWrapper(gzip.GzipFile(fileobj=p.stdout), encoding="utf-8", errors="replace")):
            if x["code_commune"] in insee and x["nature_mutation"].startswith("Vente en l") and x.get("latitude"):
                g = parc[(x["code_commune"], x["id_parcelle"])]
                g["mut"].add(x["id_mutation"]); g["dates"].append(x["date_mutation"])
                if x["adresse_nom_voie"]:
                    g["voies"].add(x["adresse_nom_voie"])
                g["ll"] = (float(x["latitude"]), float(x["longitude"]))
        p.wait()
    # regroupe les parcelles voisines (même commune, < 80 m) en programmes
    progs = []
    for (com, idp), g in sorted(parc.items(), key=lambda t: -len(t[1]["mut"])):
        for pr in progs:
            if pr["com"] == com and km(*pr["ll"], *g["ll"]) < 0.08:
                pr["mut"] |= g["mut"]; pr["dates"] += g["dates"]; pr["voies"] |= g["voies"]; pr["parcelles"].append(idp)
                break
        else:
            progs.append({"com": com, "ll": g["ll"], "mut": set(g["mut"]), "dates": list(g["dates"]), "voies": set(g["voies"]), "parcelles": [idp]})
    progs = [p for p in progs if len(p["mut"]) >= mini]
    ev = json.load(open(D + "evenements.json", encoding="utf-8"))
    connus = {i for e in ev for i in e.get("vefa", [])} | {e["id"][11:] for e in ev if e["id"].startswith("immo-vefa-")}
    immo = [e for e in ev if e.get("type") in IMMO and e.get("lat") is not None]
    maintenant = datetime.now().astimezone().isoformat(timespec="seconds")
    src = {"nom": "Ventes immobilières DVF (DGFiP, data.gouv.fr)", "url": PAGE}
    nouveaux = enrichis = 0
    for p in sorted(progs, key=lambda p: -len(p["mut"])):
        if any(i in connus for i in p["parcelles"]):
            continue
        commune, n, (la, ln) = insee[p["com"]], len(p["mut"]), p["ll"]
        d1, d2 = min(p["dates"]), max(p["dates"])
        rue = voie(sorted(p["voies"], key=len)[-1]) if p["voies"] else ""
        texte = f"{n} ventes sur plan (VEFA) enregistrées entre le {d1} et le {d2}"
        proche = sorted(((km(la, ln, e["lat"], e["lng"]), e) for e in immo if e.get("commune") == commune), key=lambda t: t[0])
        if proche and proche[0][0] < 0.15:
            e = proche[0][1]
            e["vefa"] = sorted(set(e.get("vefa", [])) | set(p["parcelles"]))
            e["ventes_plan"] = (e.get("ventes_plan") or 0) + n
            if not any(s.get("url") == PAGE for s in e.get("sources", [])):
                e.setdefault("sources", []).append(src)
            e["resume"] = (e.get("resume", "") + f" Ventes DVF : {texte}.").strip()
            e["maj"] = maintenant
            connus |= set(p["parcelles"]); enrichis += 1
            print(f"~ {commune} : {e['id']} ← {n} ventes sur plan ({round(proche[0][0] * 1000)} m)")
            continue
        e = dict(id=f"immo-vefa-{p['parcelles'][0]}", agent="immobilier", type="construction", cible="residence",
                 cible_nom=f"Vendu sur plan – {n} logements" + (f" – {rue}" if rue else ""),
                 titre=f"Résidence vendue sur plan – {n} logements à {commune}",
                 resume=(f"{texte.capitalize()} sur cette parcelle : résidence neuve en construction ou livrée depuis peu. "
                         "Le nombre réel de logements peut être plus élevé (ventes non encore publiées)."),
                 commune=commune, lieu=rue, lat=round(la, 5), lng=round(ln, 5), precision="rue",
                 date_evenement=d1, date_detection=maintenant, sources=[src], fiabilite="confirmé",
                 nb_logements=n, ventes_plan=n, vefa=p["parcelles"])
        ev.append(e); immo.append(e); connus |= set(p["parcelles"]); nouveaux += 1
        print(f"+ {d2} {commune} – {e['cible_nom']}")
    print(f"\n# DVF ({len(urls)} fichiers) : {len(progs)} programmes vendus sur plan ({mini}+ ventes) : "
          f"{nouveaux} ajoutés, {enrichis} éléments existants enrichis")
    if not essai and (nouveaux or enrichis):
        ev.sort(key=lambda e: e.get("date_detection", ""), reverse=True)
        json.dump(ev, open(D + "evenements.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
