#!/usr/bin/env python3
"""Lit les flux RSS de la presse locale et liste les articles récents qui parlent
d'une commune de la zone. Usage :
  python3 scripts/flux.py securite      (incidents, 48 h par défaut)
  python3 scripts/flux.py immobilier    (logement, 7 jours par défaut)
  python3 scripts/flux.py securite --heures 24
"""
import json, re, subprocess, sys, time, unicodedata, html
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
import xml.etree.ElementTree as ET

FLUX = {
    "ici Provence (à la une)": "https://www.ici.fr/rss/provence/a-la-une.xml",
    "ici Provence (infos)": "https://www.ici.fr/rss/provence/rubrique/infos.xml",
    "ici Provence (vie quotidienne)": "https://www.ici.fr/rss/provence/rubrique/vie-quotidienne.xml",
    "ici Azur (infos)": "https://www.ici.fr/rss/azur/rubrique/infos.xml",
    "France 3 Var": "https://france3-regions.franceinfo.fr/provence-alpes-cote-d-azur/var/rss",
    "France 3 Provence-Alpes": "https://france3-regions.franceinfo.fr/provence-alpes-cote-d-azur/rss",
    "France 3 Toulon": "https://france3-regions.franceinfo.fr/provence-alpes-cote-d-azur/var/toulon/rss",
    "France 3 Hyères": "https://france3-regions.franceinfo.fr/provence-alpes-cote-d-azur/var/hyeres/rss",
    "France 3 La Seyne": "https://france3-regions.franceinfo.fr/provence-alpes-cote-d-azur/var/la-seyne-sur-mer/rss",
    "France 3 La Garde": "https://france3-regions.franceinfo.fr/provence-alpes-cote-d-azur/var/la-garde/rss",
    "France 3 Six-Fours": "https://france3-regions.franceinfo.fr/provence-alpes-cote-d-azur/var/six-fours-les-plages/rss",
    "France 3 Brignoles": "https://france3-regions.franceinfo.fr/provence-alpes-cote-d-azur/var/brignoles/rss",
    "France 3 Saint-Tropez": "https://france3-regions.franceinfo.fr/provence-alpes-cote-d-azur/var/saint-tropez/rss",
    "France 3 Sainte-Maxime": "https://france3-regions.franceinfo.fr/provence-alpes-cote-d-azur/var/sainte-maxime/rss",
    "France 3 La Ciotat": "https://france3-regions.franceinfo.fr/provence-alpes-cote-d-azur/bouches-du-rhone/la-ciotat/rss",
    "France 3 Aubagne": "https://france3-regions.franceinfo.fr/provence-alpes-cote-d-azur/bouches-du-rhone/aubagne/rss",
    "Var Actu": "https://www.varactu.fr/feed/",
    "Presse Agence": "https://presseagence.fr/feed/",
    "Var-Matin": "https://www.nicematin.com/var/rss",
    "actu.fr Provence-Alpes-Côte d'Azur": "https://actu.fr/provence-alpes-cote-d-azur/rss.xml",
}
MOTS = {
    "securite": r"cambriol|vol |vols |volé|braqu|agress|home.?jacking|car.?jacking|incendi|feu |pompier|squat|effraction|cambrioleur|vol à main|arm[eé]|interpell|gendarm|police|dégradation|vandal|explosion|rixe|tir |fusillade",
    "immobilier": r"logement|résidence|lotissement|programme|immobili|promoteur|permis de construire|construction|chantier|livraison|bailleur|HLM|habitat|appartement|villas?\b|quartier neuf|ZAC|inaugur",
}
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36"

def sans_accents(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").lower()

def lire(url):
    r = subprocess.run(["curl", "-sL", "-m", "25", "--retry", "2", "-A", UA, url], capture_output=True)
    return r.stdout if r.returncode == 0 else None

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in MOTS else "securite"
    heures = 48 if mode == "securite" else 24 * 7
    if "--heures" in sys.argv:
        heures = int(sys.argv[sys.argv.index("--heures") + 1])
    communes = json.load(open("appli/data/zone.json"))["communes"]
    # motif par commune (« Hyères » ou « Hyeres », « La Seyne » pour La Seyne-sur-Mer…)
    motifs = []
    for c in communes:
        n = sans_accents(c).replace("-", "[- ]")
        motifs.append((c, re.compile(r"\b" + n + r"\b")))
        court = sans_accents(c).split("-sur-")[0].split("-les-")[0]
        if court != sans_accents(c) and len(court) > 5:
            motifs.append((c, re.compile(r"\b" + court.replace("-", "[- ]") + r"\b")))
    mots = re.compile(MOTS[mode], re.I)
    limite = datetime.now(timezone.utc) - timedelta(hours=heures)
    vus, res, echecs = set(), [], []
    for nom, url in FLUX.items():
        racine = None
        for essai in range(2):  # une seconde tentative 20 s plus tard (pannes passagères)
            try:
                racine = ET.fromstring(lire(url)); break
            except Exception:
                if essai == 0: time.sleep(20)
        if racine is None:
            echecs.append(nom); continue
        for it in racine.iter("item"):
            t = html.unescape(it.findtext("title") or "").strip()
            lien = (it.findtext("link") or "").strip()
            desc = re.sub("<[^>]+>", " ", html.unescape(it.findtext("description") or ""))
            try:
                d = parsedate_to_datetime(it.findtext("pubDate"))
            except Exception:
                d = None
            if d and d < limite:
                continue
            texte = sans_accents(t + " " + desc)
            if not mots.search(t + " " + desc):
                continue
            touchees = sorted({c for c, m in motifs if m.search(texte)})
            if not touchees or lien in vus:
                continue
            vus.add(lien)
            res.append((d, nom, t, lien, touchees, " ".join(desc.split())[:250]))
    res.sort(key=lambda x: x[0] or limite, reverse=True)
    print(f"# {len(res)} article(s) {mode} sur les {heures} dernières heures dans la zone")
    for d, nom, t, lien, touchees, desc in res:
        quand = d.astimezone(timezone(timedelta(hours=1))).strftime("%d/%m %H:%M") if d else "?"
        print(f"\n- [{quand}] {nom} — {t}\n  Communes : {', '.join(touchees)}\n  {lien}\n  {desc}")
    lus = [n for n in FLUX if n not in echecs]
    print("\nPour le journal : --lus \"" + ",".join(lus) + "\" --echecs \"" + ",".join(echecs) + "\"")
    # Sources en échec plusieurs passages de suite (d'après appli/data/journal.json + ce passage)
    try:
        import os
        jp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "appli", "data", "journal.json")
        hist = [e for e in json.load(open(jp, encoding="utf-8")) if e.get("agent") in ("securite", "immobilier")]
        for nom in echecs:
            n = 1
            for e in hist:  # du plus récent au plus ancien
                if nom in (e.get("sources_echec") or []): n += 1
                elif nom in (e.get("sources_lues") or []): break
            if n >= 7:
                print(f"ALERTE : « {nom} » échoue depuis {n} passages de suite (plus d'une journée) → retire-le de scripts/flux.py et note-le dans ta mémoire.")
            elif n >= 3:
                print(f"ATTENTION : « {nom} » échoue depuis {n} passages de suite (panne passagère possible) → garde-le, cherche ses articles via WebSearch et recoupe avec une autre source.")
    except Exception:
        pass

try:
    main()
except BrokenPipeError:
    pass
