#!/usr/bin/env python3
"""Permis de construire officiels (base Sitadel du ministère, mise à jour chaque mois)
créant au moins 5 logements dans les communes de la zone.
Usage : python3 scripts/permis.py [--jours 120] [--min 3]
Seuls les demandeurs « personnes morales » (promoteurs, bailleurs, SCI…) sont listés :
jamais de particulier."""
import csv, io, json, os, subprocess, sys
from datetime import date, timedelta

RID = "8b35affb-55fc-4c1f-915b-7750f974446a"  # Liste des autorisations d'urbanisme créant des logements
BASE = "https://data.statistiques.developpement-durable.gouv.fr/dido/api/v1/datafiles/" + RID

def arg(nom, defaut):
    return int(sys.argv[sys.argv.index(nom) + 1]) if nom in sys.argv else defaut

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cadastre import centre_parcelles  # noqa: E402


def curl(url):
    r = subprocess.run(["curl", "-s", "-m", "120", "--retry", "3", "--retry-delay", "3", "--retry-all-errors", url], capture_output=True)
    return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else ""

jours, mini = arg("--jours", 120), arg("--min", 3)
depuis = (date.today() - timedelta(days=jours)).isoformat()
cp = json.load(open("appli/data/codes-postaux.json"))
insee = {v["insee"]: c for c, v in cp.items()}
meta = curl(BASE)
try:
    _m = json.loads(meta)
    millesime = _m["millesime"]
    if _m.get("published", "") > date.today().isoformat():  # édition pas encore publiée : prendre le mois précédent
        a, mo = map(int, millesime.split("-")); millesime = f"{a - (mo == 1)}-{(mo - 2) % 12 + 1:02d}"
except Exception:
    print("ÉCHEC : base Sitadel injoignable"); sys.exit(1)
lignes = []
for dep in sorted({i[:2] for i in insee}):
    txt = curl(f"{BASE}/csv?millesime={millesime}&withColumnName=true&withColumnDescription=false&withColumnUnit=false"
               f"&DEP_CODE=eq:{dep}&DATE_REELLE_AUTORISATION=gte:{depuis}")
    lignes += list(csv.DictReader(io.StringIO(txt), delimiter=";"))
res = []
for x in lignes:
    if x.get("COMM") not in insee or (x.get("CJ_DEM") or "1").startswith("1"):
        continue
    try:
        n = int(float(x.get("NB_LGT_TOT_CREES") or 0))
    except ValueError:
        continue
    if n < mini:
        continue
    res.append((x["DATE_REELLE_AUTORISATION"], insee[x["COMM"]], n, x))
res.sort(reverse=True)
print(f"# Base Sitadel, édition {millesime} : {len(res)} permis de {mini}+ logements accordés depuis le {depuis} dans la zone")
etats = {"2": "autorisé", "4": "annulé", "5": "chantier commencé", "6": "travaux terminés"}
for d, commune, n, x in res:
    adr = " ".join(filter(None, [x.get("ADR_NUM_TER"), (x.get("ADR_LIBVOIE_TER") or "").title(), (x.get("ADR_LIEUDIT_TER") or "").title()]))
    detail = f"{x.get('NB_LGT_COL_CREES') or 0} collectifs, {x.get('NB_LGT_IND_CREES') or 0} individuels"
    soc = int(float(x.get("NB_LGT_PRET_LOC_SOCIAL") or 0))
    if soc:
        detail += f", dont {soc} logements sociaux"
    c = centre_parcelles(x)
    pos = f"\n  Position du terrain (cadastre, à utiliser avec precision « parcelle ») : lat {c[0]}, lng {c[1]}" if c else ""
    print(f"\n- {d} — {commune} — {n} logements ({detail}) — {x.get('TYPE_DAU')} n° {x.get('NUM_DAU')} — {etats.get(x.get('ETAT_DAU'), x.get('ETAT_DAU'))}"
          f"\n  Demandeur : {(x.get('DENOM_DEM') or '?').title()} — Adresse du terrain : {adr or '?'}, {x.get('ADR_CODPOST_TER') or ''} {commune}{pos}")
print("\nSource à citer : « Sitadel – SDES (ministère de la Transition écologique) », "
      "https://www.statistiques.developpement-durable.gouv.fr/catalogue?page=datafile&datafileRid=" + RID)
