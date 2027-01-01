#!/usr/bin/env python3
"""Délinquance enregistrée par commune (chiffres officiels du ministère de l'Intérieur, SSMSI, publiés chaque
année sur data.gouv.fr) + contours des communes, pour la carte « Délinquance » de l'appli (aide à la prospection).

Écrit appli/data/delinquance.json :
{ "annee": 2025, "source": ..., "communes": { "<nom>": { "insee", "logements", "population",
   "ind": { "<indicateur>": [[annee, nombre|null, taux|null, diffusé], ...] } } },
  "contours": <FeatureCollection des communes de la zone> }

Les petites communes dont le chiffre est couvert par le secret statistique (« ndiff ») n'ont pas de nombre publié :
on l'indique tel quel, sans l'estimer.

Usage : python3 scripts/delinquance.py   (à relancer une fois par an, à la publication du SSMSI, vers juillet)
"""
import csv, gzip, io, json, subprocess, sys

D = "appli/data/"
DATASET = "https://www.data.gouv.fr/api/1/datasets/621df2954fa5a3b5a023e23c/"
PAGE = "https://www.data.gouv.fr/fr/datasets/bases-statistiques-communale-departementale-et-regionale-de-la-delinquance-enregistree-par-la-police-et-la-gendarmerie-nationales/"
CONTOURS = ("https://static.data.gouv.fr/resources/contours-des-communes-de-france-simplifie-avec-regions-et-departement-"
            "doutre-mer-rapproches/20220219-095144/a-com2022.json")
# indicateurs utiles à la prospection (clé courte → libellé SSMSI)
IND = {"camb": "Cambriolages de logement", "armes": "Vols avec armes", "violents": "Vols violents sans arme",
       "degrad": "Destructions et dégradations volontaires", "veh": "Vols de véhicule", "dansveh": "Vols dans les véhicules",
       "sansviol": "Vols sans violence contre des personnes"}


def curl(url, t=600):
    r = subprocess.run(["curl", "-s", "-m", str(t), "--retry", "3", url], capture_output=True)
    if r.returncode:
        print(f"ÉCHEC : {url} injoignable"); sys.exit(1)
    return r.stdout


def nombre(v):
    try:
        return float(v.replace(",", "."))
    except (ValueError, AttributeError):
        return None


def simplifier(anneau, tol=0.0004):
    """Douglas-Peucker simple : contours plus légers pour le téléphone."""
    if len(anneau) < 5:
        return anneau
    def dp(pts):
        if len(pts) < 3:
            return pts
        (x1, y1), (x2, y2) = pts[0], pts[-1]
        dx, dy = x2 - x1, y2 - y1
        n = (dx * dx + dy * dy) ** .5 or 1e-12
        i, dmax = 0, 0
        for k in range(1, len(pts) - 1):
            d = abs(dy * pts[k][0] - dx * pts[k][1] + x2 * y1 - y2 * x1) / n
            if d > dmax:
                i, dmax = k, d
        if dmax > tol:
            return dp(pts[:i + 1])[:-1] + dp(pts[i:])
        return [pts[0], pts[-1]]
    r = dp(anneau)
    return [[round(x, 5), round(y, 5)] for x, y in r] if len(r) >= 4 else [[round(x, 5), round(y, 5)] for x, y in anneau]


def main():
    cp = json.load(open(D + "codes-postaux.json", encoding="utf-8"))
    insee = {v["insee"]: c for c, v in cp.items()}
    meta = json.loads(curl(DATASET, 60))
    res = [r for r in meta["resources"] if r["title"].startswith("COM -") and r["url"].endswith(".csv.gz")]
    if not res:
        print("ÉCHEC : fichier communal introuvable"); sys.exit(1)
    brut = gzip.decompress(curl(res[0]["url"])).decode("utf-8")
    com, annees = {}, set()
    for x in csv.DictReader(io.StringIO(brut), delimiter=";"):
        nom = insee.get(x["CODGEO_2026"])
        cle = next((k for k, v in IND.items() if v == x["indicateur"]), None)
        if not nom or not cle:
            continue
        an = int(x["annee"])
        if an < 2019:
            continue
        annees.add(an)
        c = com.setdefault(nom, {"insee": x["CODGEO_2026"], "ind": {}})
        if an == max(int(a) for a in [x["annee"], c.get("_an", 0)]):
            c["_an"] = an
            c["logements"], c["population"] = int(nombre(x["insee_log"]) or 0), int(nombre(x["insee_pop"]) or 0)
        diff = x["est_diffuse"] == "diff"
        c["ind"].setdefault(cle, []).append([an, int(nombre(x["nombre"])) if diff and nombre(x["nombre"]) is not None else None,
                                            round(nombre(x["taux_pour_mille"]), 2) if diff and nombre(x["taux_pour_mille"]) is not None else None,
                                            1 if diff else 0])
    for c in com.values():
        c.pop("_an", None)
        for v in c["ind"].values():
            v.sort()
    geo = json.loads(curl(CONTOURS))
    feats = []
    for f in geo["features"]:
        nom = insee.get(f["properties"]["codgeo"])
        if not nom:
            continue
        g = f["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        polys = [[simplifier(a) for a in p] for p in polys]
        feats.append({"type": "Feature", "properties": {"n": nom},
                      "geometry": {"type": "MultiPolygon", "coordinates": polys}})
    out = {"annee": max(annees), "source": {"nom": "Ministère de l'Intérieur – SSMSI, délinquance enregistrée par commune", "url": PAGE},
           "indicateurs": IND, "communes": com, "contours": {"type": "FeatureCollection", "features": feats}}
    json.dump(out, open(D + "delinquance.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"# Délinquance {max(annees)} : {len(com)} communes, {len(feats)} contours")


if __name__ == "__main__":
    main()
