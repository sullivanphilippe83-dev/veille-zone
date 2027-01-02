#!/usr/bin/env python3
"""Position d'un permis Sitadel sur ses parcelles cadastrales (API Carto de l'IGN, cadastre officiel).

Sitadel ne donne souvent que le nom de la rue du terrain : le géocodage tombe alors au milieu de la rue,
parfois à plusieurs centaines de mètres du chantier. Sitadel donne aussi jusqu'à 3 parcelles
(SEC_CADASTRE1..3 / NUM_CADASTRE1..3) : leur centre est la vraie position du terrain.

Usage en module : from cadastre import centre_parcelles ; centre_parcelles(ligne_sitadel) → (lat, lng) ou None
Usage direct    : python3 scripts/cadastre.py [--essai]
    recale les éléments Sitadel déjà publiés (immo-permis-, immo-chantier-, immo-livre-) placés « à la rue »
    ou « à la mairie » sur le centre de leurs parcelles (precision « parcelle »).
"""
import csv, io, json, math, subprocess, sys, time, urllib.parse
from datetime import date

API = "https://apicarto.ign.fr/api/cadastre/parcelle?"
RID = "8b35affb-55fc-4c1f-915b-7750f974446a"
BASE = "https://data.statistiques.developpement-durable.gouv.fr/dido/api/v1/datafiles/" + RID


def curl(url, t=60):
    r = subprocess.run(["curl", "-s", "-m", str(t), "--retry", "3", "--retry-delay", "2", "--retry-all-errors", url], capture_output=True)
    return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else ""


def _parcelle(insee, sec, num):
    sec = (sec or "").strip().upper()
    num = "".join(c for c in (num or "") if c.isdigit())
    if not sec or not num:
        return None
    q = {"code_insee": insee, "section": sec.zfill(2), "numero": num.zfill(4)}
    for _ in range(2):
        try:
            f = json.loads(curl(API + urllib.parse.urlencode(q), 30))["features"]
            break
        except Exception:
            time.sleep(1)
    else:
        return None
    if not f:
        return None
    pts = [p for poly in f[0]["geometry"]["coordinates"] for p in poly[0]]
    aire = float(f[0]["properties"].get("contenance") or 1)
    return sum(p[1] for p in pts) / len(pts), sum(p[0] for p in pts) / len(pts), aire


def centre_parcelles(x):
    """x : ligne Sitadel (dict). Centre des parcelles trouvées, pondéré par leur surface ; None si aucune."""
    insee = x.get("COMM")
    ps = [_parcelle(insee, x.get(f"SEC_CADASTRE{i}"), x.get(f"NUM_CADASTRE{i}")) for i in (1, 2, 3)]
    ps = [p for p in ps if p]
    if not ps:
        return None
    # parcelles éloignées les unes des autres (> 400 m) : on garde la plus grande seule
    la0, ln0, _ = max(ps, key=lambda p: p[2])
    ps = [p for p in ps if math.hypot((p[0] - la0) * 111000, (p[1] - ln0) * 81000) < 400]
    s = sum(p[2] for p in ps)
    return round(sum(p[0] * p[2] for p in ps) / s, 5), round(sum(p[1] * p[2] for p in ps) / s, 5)


def main():
    essai = "--essai" in sys.argv
    ev = json.load(open("appli/data/evenements.json", encoding="utf-8"))
    cibles = {}
    for e in ev:
        for pre in ("immo-permis-", "immo-chantier-", "immo-livre-"):
            if e["id"].startswith(pre) and e.get("precision") in ("rue", "commune", "quartier"):
                cibles[e["id"][len(pre):]] = e
    print(f"# {len(cibles)} éléments Sitadel placés à la rue ou à la mairie")
    if not cibles:
        return
    meta = json.loads(curl(BASE))
    mil = meta["millesime"]
    if meta.get("published", "") > date.today().isoformat():
        a, mo = map(int, mil.split("-")); mil = f"{a - (mo == 1)}-{(mo - 2) % 12 + 1:02d}"
    lignes = {}
    for dep in ("13", "83"):
        txt = curl(f"{BASE}/csv?millesime={mil}&withColumnName=true&withColumnDescription=false&withColumnUnit=false"
                   f"&DEP_CODE=eq:{dep}&NB_LGT_TOT_CREES=gte:3&DATE_REELLE_AUTORISATION=gte:2018-01-01", 600)
        for x in csv.DictReader(io.StringIO(txt), delimiter=";"):
            if x.get("NUM_DAU") in cibles:
                lignes[x["NUM_DAU"]] = x
    print(f"# {len(lignes)} retrouvés dans Sitadel {mil}")
    bouge = introuvable = 0
    for num, e in cibles.items():
        x = lignes.get(num)
        c = centre_parcelles(x) if x else None
        if not c:
            introuvable += 1
            continue
        d = math.hypot((c[0] - e["lat"]) * 111000, (c[1] - e["lng"]) * 81000)
        if d > 15000:  # sécurité : jamais à plus de 15 km de l'ancienne position
            introuvable += 1
            continue
        print(f"  {e['commune']:<24} {e.get('nb_logements')} lgts  déplacé de {round(d)} m  ({e['id']})")
        e["lat"], e["lng"], e["precision"] = c[0], c[1], "parcelle"
        e["maj"] = date.today().isoformat()
        bouge += 1
    print(f"# {bouge} recalés sur leurs parcelles, {introuvable} sans parcelle exploitable (gardés à la rue)")
    if not essai and bouge:
        json.dump(ev, open("appli/data/evenements.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
