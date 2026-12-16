#!/usr/bin/env python3
"""Ajoute une ligne au journal de veille (appli/data/journal.json), affiché dans l'appli.
Usage :
  python3 scripts/journal.py --agent securite --nouveaux 1 --maj 2 \
     --lus "ici Provence,France 3 Var,Var Actu" --echecs "TPBM" --note "RAS sur Toulon"
"""
import argparse, json, os
from datetime import datetime
from zoneinfo import ZoneInfo

p = argparse.ArgumentParser()
p.add_argument("--agent", required=True, choices=["securite", "immobilier", "bilan"])
p.add_argument("--nouveaux", type=int, default=0)
p.add_argument("--maj", type=int, default=0)
p.add_argument("--lus", default="")
p.add_argument("--echecs", default="")
p.add_argument("--note", default="")
a = p.parse_args()
F = "appli/data/journal.json"
j = json.load(open(F)) if os.path.exists(F) else []
liste = lambda s: [x.strip() for x in s.split(",") if x.strip()]
j.insert(0, {"agent": a.agent, "date": datetime.now(ZoneInfo("Europe/Paris")).isoformat(timespec="seconds"),
             "nouveaux": a.nouveaux, "mises_a_jour": a.maj, "sources_lues": liste(a.lus),
             "sources_echec": liste(a.echecs), "note": a.note[:300]})
json.dump(j[:300], open(F, "w"), ensure_ascii=False, indent=1)
open(F, "a").write("\n")
print("Journal mis à jour :", j[0]["date"], a.agent)
