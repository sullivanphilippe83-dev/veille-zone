#!/usr/bin/env python3
"""Résidences neuves d'après le Registre national d'immatriculation des copropriétés (RNIC, Anah,
open data mis à jour chaque jour sur data.gouv.fr).

Une copropriété construite récemment (période « après 2010 » ou « à compter de 2022 ») dont le
règlement de copropriété date de moins de --ans ans est une résidence neuve, livrée ou en cours de
livraison. Le registre donne son NOM (« Clos Lily », « Le Flore »…), sa position et son nombre de logements.

- Si un élément immobilier déjà suivi est à moins de 150 m (livraison, chantier, programme, permis),
  on lui ajoute le nom de la résidence et la source RNIC (enrichissement).
- Sinon on crée un élément `livraison` (id `immo-copro-<n° d'immatriculation>`).

Protection des données : on ne garde jamais le syndic ni le représentant légal (souvent un particulier
pour les syndics bénévoles). Un nom de copropriété qui n'est qu'une adresse n'est pas affiché comme nom.

Usage : python3 scripts/coproprietes.py [--ans 4] [--essai]
"""
import csv, io, json, math, re, subprocess, sys
from datetime import date, datetime

D = "appli/data/"
DATASET = "https://www.data.gouv.fr/api/1/datasets/registre-national-dimmatriculation-des-coproprietes/"
PAGE = "https://www.data.gouv.fr/fr/datasets/registre-national-dimmatriculation-des-coproprietes/"
NEUF = {"À compter de 2022", "A_COMPTER_DE_2022", "APRES_2010", "De 2013 à 2021", "De 2006 à 2012"}
IMMO = {"livraison", "construction", "programme-neuf", "permis", "mise-en-vente", "lotissement", "residence"}


def arg(nom, defaut):
    return sys.argv[sys.argv.index(nom) + 1] if nom in sys.argv else defaut


def km(a, b, c, d):
    return math.hypot((a - c) * 111.2, (b - d) * 111.2 * math.cos(math.radians(a)))


def joli(s):
    s = re.sub(r"\s+", " ", s or "").strip(" -")
    s = re.sub(r"(?i)\s*[-–]?\s*(à|a)\s+[A-Z' -]+$", "", s) if len(s) > 25 else s  # « … à SIX FOURS LES PLAGES »
    s = re.sub(r"(?i)\s*-\s*MS\d+$", "", s)
    if s.isupper() or s.islower():
        s = s.title()
        s = re.sub(r"\b(De|Du|Des|La|Le|Les|Et|Au|Aux|D'|L')\b", lambda m: m.group(1).lower(), s)
        s = s[:1].upper() + s[1:]
    return s[:50]


def nom_residence(x):
    n = (x.get("nom_usage_copropriete") or "").strip()
    rues = r"(?i)\b(rue|r|av|ave|avenue|bd|boulevard|chemin|che|ch|route|rte|traverse|impasse|allée|place|corniche|quai|cours)\b"
    if not n or re.match(r"(?i)^(sdc|syndicat|copro)", n) or re.match(rues, n) or "," in n \
            or (re.search(r"\d", n) and re.search(rues, n)):
        return ""  # le nom n'est qu'une adresse
    n = joli(n)
    return n if len(re.sub(r"[^A-Za-zÀ-ÿ]", "", n)) >= 3 else ""


def source_url():
    d = json.loads(subprocess.run(["curl", "-s", "-m", "60", DATASET], capture_output=True).stdout)
    res = [r for r in d["resources"] if r.get("format", "").lower() == "csv" and "quotidienne" in r["title"].lower()] \
        or [r for r in d["resources"] if r["url"].endswith(".csv") and r.get("filesize", 0) > 10_000_000]
    return sorted(res, key=lambda r: r.get("last_modified", ""), reverse=True)[0]["url"]


def main():
    ans, essai = int(arg("--ans", "4")), "--essai" in sys.argv
    cp = json.load(open(D + "codes-postaux.json", encoding="utf-8"))
    insee = {v["insee"]: c for c, v in cp.items()}
    url = source_url()
    p = subprocess.Popen(["curl", "-s", "-m", "1200", "--retry", "3", url], stdout=subprocess.PIPE)
    lignes = [x for x in csv.DictReader(io.TextIOWrapper(p.stdout, encoding="utf-8", errors="replace"))
              if x.get("commune") in insee]
    p.wait()
    if len(lignes) < 5000:
        print(f"ÉCHEC : registre incomplet ({len(lignes)} copropriétés lues dans la zone)"); sys.exit(1)
    limite = f"{date.today().year - ans}-{date.today():%m-%d}"
    cand = [x for x in lignes if x.get("periode_construction") in NEUF and (x.get("date_reglement_copropriete") or "") >= limite
            and (x.get("date_reglement_copropriete") or "") <= date.today().isoformat()
            and int(x.get("nombre_lots_habitation") or 0) >= 3 and x.get("latitude")]
    ev = json.load(open(D + "evenements.json", encoding="utf-8"))
    connus = {r for e in ev for r in ([e["rnic"]] if e.get("rnic") else [])} | {e["id"][11:] for e in ev if e["id"].startswith("immo-copro-")}
    immo = [e for e in ev if e.get("type") in IMMO and e.get("lat") is not None]
    maintenant = datetime.now().astimezone().isoformat(timespec="seconds")
    src = {"nom": "Registre national d'immatriculation des copropriétés (Anah)", "url": PAGE}
    nouveaux = enrichis = 0
    for x in sorted(cand, key=lambda x: x["date_reglement_copropriete"], reverse=True):
        num = x["numero_immatriculation"]
        if num in connus:
            continue
        la, ln = float(x["latitude"]), float(x["longitude"])
        commune = insee[x["commune"]]
        nom, n = nom_residence(x), int(x.get("nombre_lots_habitation") or 0)
        proche = sorted(((km(la, ln, e["lat"], e["lng"]), e) for e in immo if e.get("commune") == commune), key=lambda t: t[0])
        if proche and proche[0][0] < 0.15:
            e = proche[0][1]
            e["rnic"] = num
            if e["id"].startswith("immo-copro-"):  # autre bâtiment de la même résidence : on additionne
                e["nb_logements"] = (e.get("nb_logements") or 0) + n
                e["titre"] = f"Résidence neuve – {e['nb_logements']} logements à {commune}"
                e["cible_nom"] = re.sub(r"– \d+ logements", f"– {e['nb_logements']} logements", e["cible_nom"])
            if nom and not e.get("nom_residence"):
                e["nom_residence"] = nom
                if e.get("agent") != "moi" and re.match(r"^(Livré|Chantier|Permis)\b", e.get("cible_nom", "")):
                    e["cible_nom"] = nom + " – " + e["cible_nom"].split(" – ", 1)[-1]
            if not any(s.get("url") == PAGE for s in e.get("sources", [])):
                e.setdefault("sources", []).append(src)
            e["resume"] = (e.get("resume", "") + f" Registre des copropriétés : « {nom or 'copropriété neuve'} », {n} logements, "
                           f"règlement de copropriété du {x['date_reglement_copropriete']}.").strip()
            e["maj"] = maintenant
            connus.add(num); enrichis += 1
            print(f"~ {commune} : {e['id']} ← {nom or '(sans nom)'} ({round(proche[0][0] * 1000)} m)")
            continue
        quand = max(x["date_reglement_copropriete"], x.get("date_immatriculation") or "")
        rue = re.sub(r"^[\d\s,/-]+[A-Za-z]?\s*(bis|ter)?\s+", "", (x.get("numero_voie_adresse") or "").strip()).strip(" ,-")
        rue = rue[:1].upper() + rue[1:]
        e = dict(id=f"immo-copro-{num}", agent="immobilier", type="livraison", cible="residence",
                 cible_nom=(nom or "Copropriété neuve") + f" – {n} logements" + (f" – {rue}" if rue else ""),
                 titre=f"Résidence neuve – {n} logements à {commune}",
                 resume=(f"Copropriété neuve ({x['periode_construction'].replace('_', ' ').lower()}) inscrite au registre national : "
                         f"« {nom or 'sans nom'} », {n} logements, règlement de copropriété du {x['date_reglement_copropriete']}, "
                         f"immatriculée le {x.get('date_immatriculation')}. Livrée récemment ou en cours de livraison."),
                 commune=commune, lieu=rue, lat=round(la, 5), lng=round(ln, 5), precision="adresse",
                 date_evenement=quand, date_detection=maintenant, sources=[src], fiabilite="confirmé",
                 nb_logements=n, rnic=num, **({"nom_residence": nom} if nom else {}))
        ev.append(e); immo.append(e); connus.add(num); nouveaux += 1
        print(f"+ {quand} {commune} – {e['cible_nom']}")
    print(f"\n# RNIC : {len(lignes)} copropriétés dans la zone, {len(cand)} neuves récentes : "
          f"{nouveaux} résidences ajoutées, {enrichis} éléments existants enrichis (nom de résidence)")
    if not essai and (nouveaux or enrichis):
        ev.sort(key=lambda e: e.get("date_detection", ""), reverse=True)
        json.dump(ev, open(D + "evenements.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
