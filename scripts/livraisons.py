#!/usr/bin/env python3
"""Résidences et logements livrés (travaux terminés) dans la zone, d'après la base officielle Sitadel
(date réelle d'achèvement des travaux, DAACT). Ajoute ou met à jour les éléments `livraison` dans
appli/data/evenements.json.
Ajoute aussi les résidences EN CONSTRUCTION : chantier ouvert (date réelle d'ouverture, DOC) depuis
--chantiers-depuis (défaut : 3 ans glissants) et pas encore achevé → type `construction`.

Usage : python3 scripts/livraisons.py [--depuis 2026-01-01] [--min 3] [--essai]

Protection des données : seuls les projets portés par une personne morale sont retenus (jamais un
particulier) ; le nom du demandeur n'est cité que pour les sociétés commerciales, bailleurs, organismes
publics et sociétés de construction-vente (pas les SCI, souvent au nom d'une famille).
"""
import csv, io, json, os, subprocess, sys, time, urllib.parse
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cadastre import centre_parcelles  # noqa: E402

RID = "8b35affb-55fc-4c1f-915b-7750f974446a"
BASE = "https://data.statistiques.developpement-durable.gouv.fr/dido/api/v1/datafiles/" + RID
SOURCE = {"nom": "Sitadel – SDES (ministère de la Transition écologique)",
          "url": "https://www.statistiques.developpement-durable.gouv.fr/catalogue?page=datafile&datafileRid=" + RID}
D = "appli/data/"


def arg(nom, defaut):
    return sys.argv[sys.argv.index(nom) + 1] if nom in sys.argv else defaut


def curl(url, t=180):
    r = subprocess.run(["curl", "-s", "-m", str(t), "--retry", "4", "--retry-delay", "3", "--retry-all-errors", url], capture_output=True)
    return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else ""


def entier(v):
    try:
        return int(float(v or 0))
    except ValueError:
        return 0


ABR = {"ch": "Chemin", "che": "Chemin", "av": "Avenue", "ave": "Avenue", "bd": "Boulevard", "bld": "Boulevard", "rte": "Route",
       "imp": "Impasse", "all": "Allée", "pl": "Place", "trav": "Traverse", "tra": "Traverse", "r": "Rue", "rue": "Rue",
       "lot": "Lotissement", "res": "Résidence", "qua": "Quartier", "qu": "Quartier", "mte": "Montée", "crs": "Cours"}
PETITS = {"de", "du", "des", "la", "le", "les", "d", "l", "et", "a", "aux", "au"}


def titre(s):
    mots = (s or "").strip().lower().split()
    if not mots:
        return ""
    if mots[0] in ABR:
        mots[0] = ABR[mots[0]].lower()
    out = [m if (i and m in PETITS) else m[:1].upper() + m[1:] for i, m in enumerate(mots)]
    return " ".join(out).replace("D'", "d'").replace("L'", "l'")


def geocode(q, citycode):
    url = "https://api-adresse.data.gouv.fr/search/?" + urllib.parse.urlencode({"q": q, "citycode": citycode, "limit": 1})
    for _ in range(3):
        t = curl(url, 20)
        try:
            f = json.loads(t)["features"]
            if not f:
                return None
            p = f[0]["properties"]
            if p.get("citycode") != citycode or p.get("score", 0) < 0.5:
                return None
            lng, lat = f[0]["geometry"]["coordinates"]
            return round(lat, 5), round(lng, 5), ("adresse" if p.get("type") == "housenumber" else "rue")
        except Exception:
            time.sleep(1)
    return None


def main():
    depuis, mini, essai = arg("--depuis", (date.today() - timedelta(days=400)).isoformat()), int(arg("--min", "3")), "--essai" in sys.argv
    cp = json.load(open(D + "codes-postaux.json", encoding="utf-8"))
    insee = {v["insee"]: c for c, v in cp.items()}
    mairies = {c[0]: c for c in json.load(open(D + "communes.json", encoding="utf-8"))}
    try:
        _m = json.loads(curl(BASE, 60))
        millesime = _m["millesime"]
        if _m.get("published", "") > date.today().isoformat():  # édition pas encore publiée : mois précédent
            a, mo = map(int, millesime.split("-")); millesime = f"{a - (mo == 1)}-{(mo - 2) % 12 + 1:02d}"
    except Exception:
        print("ÉCHEC : base Sitadel injoignable"); sys.exit(1)
    lignes = []
    for dep in sorted({i[:2] for i in insee}):
        txt = curl(f"{BASE}/csv?millesime={millesime}&withColumnName=true&withColumnDescription=false&withColumnUnit=false"
                   f"&DEP_CODE=eq:{dep}&DATE_REELLE_DAACT=gte:{depuis}")
        lignes += list(csv.DictReader(io.StringIO(txt), delimiter=";"))
    ev = json.load(open(D + "evenements.json", encoding="utf-8"))
    par_id = {e["id"]: e for e in ev}
    for e in ev:  # éléments fusionnés à la main : leur ancien identifiant reste « connu » (pas de doublon recréé)
        for f in e.get("fusionne", []):
            par_id.setdefault(f, e)
    maintenant = datetime.now().astimezone().isoformat(timespec="seconds")
    nouveaux = maj = 0
    for x in sorted(lignes, key=lambda x: x["DATE_REELLE_DAACT"], reverse=True):
        commune = insee.get(x.get("COMM"))
        cj = x.get("CJ_DEM") or "1"
        n = entier(x.get("NB_LGT_TOT_CREES"))
        if not commune or cj.startswith("1") or n < mini:
            continue
        num = x["NUM_DAU"]
        ancien = par_id.get(f"immo-permis-{num}") or par_id.get(f"immo-chantier-{num}")
        if f"immo-livre-{num}" in par_id or (ancien and ancien.get("type") == "livraison"):
            continue  # déjà connu : pas de nouveau géocodage (le passage reste rapide)
        col, ind, soc = entier(x.get("NB_LGT_COL_CREES")), entier(x.get("NB_LGT_IND_CREES")), entier(x.get("NB_LGT_PRET_LOC_SOCIAL"))
        voie = titre(x.get("ADR_LIBVOIE_TER")) or titre(x.get("ADR_LIEUDIT_TER"))
        g = None
        c = centre_parcelles(x)  # position exacte du terrain (cadastre), bien meilleure que le milieu de la rue
        if c:
            g = (c[0], c[1], "parcelle")
        elif voie:
            g = geocode(" ".join(filter(None, [x.get("ADR_NUM_TER"), voie, x.get("ADR_CODPOST_TER"), commune])), x["COMM"]) \
                or geocode(" ".join(filter(None, [voie, x.get("ADR_CODPOST_TER"), commune])), x["COMM"])
        if g:
            lat, lng, prec = g
        else:
            m = mairies.get(commune)
            lat, lng, prec = (m[1], m[2], "commune") if m else (None, None, "commune")
        genre = "maisons" if ind and not col else ("appartements" if col and not ind else "logements")
        detail = f"{col} appartement{'s' if col > 1 else ''} et {ind} maison{'s' if ind > 1 else ''}" if col and ind else \
                 (f"{n} appartements" if col else f"{n} maisons")
        demandeur = ""
        if cj[:1] in ("5", "7") or cj.startswith("6541") or cj.startswith("92"):
            demandeur = (x.get("DENOM_DEM") or "").strip().title()
        resume = (f"Travaux terminés le {x['DATE_REELLE_DAACT']} : {detail}"
                  + (f", dont {soc} logements sociaux" if soc else "")
                  + f". Permis accordé le {x.get('DATE_REELLE_AUTORISATION')}"
                  + (f" à {demandeur}" if demandeur else "")
                  + f". Adresse du terrain : {voie or 'non précisée'}. Source : Sitadel (déclaration d'achèvement des travaux).")
        champs = dict(nb_logements=n, nb_appartements=col, nb_maisons=ind, nb_sociaux=soc)
        if ancien:  # le permis ou chantier déjà suivi est maintenant livré
            ancien.update(type="livraison", titre=f"Livré – {n} {genre} à {commune}", resume=resume,
                          date_evenement=x["DATE_REELLE_DAACT"], maj=maintenant, **champs)
            maj += 1
            continue
        eid = f"immo-livre-{num}"
        e = dict(id=eid, agent="immobilier", type="livraison", cible="residence",
                 cible_nom=f"Livré {x['DATE_REELLE_DAACT'][5:7]}/{x['DATE_REELLE_DAACT'][:4]} – {n} {genre}" + (f" – {voie}" if voie else ""),
                 titre=f"Livré – {n} {genre} à {commune}", resume=resume, commune=commune, lieu=voie or "",
                 lat=lat, lng=lng, precision=prec, date_evenement=x["DATE_REELLE_DAACT"], date_detection=maintenant,
                 sources=[SOURCE], fiabilite="confirmé", **champs)
        ev.append(e); par_id[eid] = e; nouveaux += 1
        print(f"+ {x['DATE_REELLE_DAACT']} {commune} – {detail} – {voie} ({prec})")
    # --- Chantiers ouverts, pas encore achevés : résidences en construction ---
    dep_ch = arg("--chantiers-depuis", (date.today() - timedelta(days=3 * 365)).isoformat())
    chantiers = []
    for dep in sorted({i[:2] for i in insee}):
        txt = curl(f"{BASE}/csv?millesime={millesime}&withColumnName=true&withColumnDescription=false&withColumnUnit=false"
                   f"&DEP_CODE=eq:{dep}&DATE_REELLE_DOC=gte:{dep_ch}")
        chantiers += list(csv.DictReader(io.StringIO(txt), delimiter=";"))
    n_ch = maj_ch = 0
    for x in sorted(chantiers, key=lambda x: x["DATE_REELLE_DOC"], reverse=True):
        commune = insee.get(x.get("COMM"))
        cj = x.get("CJ_DEM") or "1"
        n = entier(x.get("NB_LGT_TOT_CREES"))
        if not commune or cj.startswith("1") or n < mini or x.get("DATE_REELLE_DAACT") or x.get("ETAT_DAU") == "4":
            continue
        num = x["NUM_DAU"]
        if f"immo-chantier-{num}" in par_id or f"immo-livre-{num}" in par_id:
            continue
        col, ind, soc = entier(x.get("NB_LGT_COL_CREES")), entier(x.get("NB_LGT_IND_CREES")), entier(x.get("NB_LGT_PRET_LOC_SOCIAL"))
        genre = "maisons" if ind and not col else ("appartements" if col and not ind else "logements")
        detail = f"{col} appartement{'s' if col > 1 else ''} et {ind} maison{'s' if ind > 1 else ''}" if col and ind else \
                 (f"{n} appartements" if col else f"{n} maisons")
        voie = titre(x.get("ADR_LIBVOIE_TER")) or titre(x.get("ADR_LIEUDIT_TER"))
        demandeur = (x.get("DENOM_DEM") or "").strip().title() if (cj[:1] in ("5", "7") or cj.startswith("6541") or cj.startswith("92")) else ""
        resume = (f"Chantier ouvert le {x['DATE_REELLE_DOC']} : {detail}"
                  + (f", dont {soc} logements sociaux" if soc else "")
                  + f". Permis accordé le {x.get('DATE_REELLE_AUTORISATION')}" + (f" à {demandeur}" if demandeur else "")
                  + f". Adresse du terrain : {voie or 'non précisée'}. Pas encore déclaré achevé. "
                  + "Source : Sitadel (déclaration d'ouverture de chantier).")
        champs = dict(nb_logements=n, nb_appartements=col, nb_maisons=ind, nb_sociaux=soc)
        ancien = par_id.get(f"immo-permis-{num}")
        if ancien:
            if ancien.get("type") in ("construction", "livraison"):
                continue
            ancien.update(type="construction", titre=f"En construction – {n} {genre} à {commune}", resume=resume,
                          date_evenement=x["DATE_REELLE_DOC"], maj=maintenant, **champs)
            maj_ch += 1
            continue
        g = None
        c = centre_parcelles(x)  # position exacte du terrain (cadastre), bien meilleure que le milieu de la rue
        if c:
            g = (c[0], c[1], "parcelle")
        elif voie:
            g = geocode(" ".join(filter(None, [x.get("ADR_NUM_TER"), voie, x.get("ADR_CODPOST_TER"), commune])), x["COMM"]) \
                or geocode(" ".join(filter(None, [voie, x.get("ADR_CODPOST_TER"), commune])), x["COMM"])
        if g:
            lat, lng, prec = g
        else:
            m = mairies.get(commune)
            lat, lng, prec = (m[1], m[2], "commune") if m else (None, None, "commune")
        eid = f"immo-chantier-{num}"
        e = dict(id=eid, agent="immobilier", type="construction", cible="residence",
                 cible_nom=f"Chantier {x['DATE_REELLE_DOC'][5:7]}/{x['DATE_REELLE_DOC'][:4]} – {n} {genre}" + (f" – {voie}" if voie else ""),
                 titre=f"En construction – {n} {genre} à {commune}", resume=resume, commune=commune, lieu=voie or "",
                 lat=lat, lng=lng, precision=prec, date_evenement=x["DATE_REELLE_DOC"], date_detection=maintenant,
                 sources=[SOURCE], fiabilite="confirmé", **champs)
        ev.append(e); par_id[eid] = e; n_ch += 1
        print(f"+ chantier {x['DATE_REELLE_DOC']} {commune} – {detail} – {voie} ({prec})")
    nouveaux += n_ch; maj += maj_ch
    ev.sort(key=lambda e: e.get("date_detection", ""), reverse=True)
    print(f"\n# Sitadel {millesime} : {nouveaux - n_ch} livraisons ajoutées, {n_ch} chantiers en cours ajoutés, "
          f"{maj} suivis mis à jour (livraisons depuis le {depuis}, chantiers depuis le {dep_ch}, {mini}+ logements)")
    if not essai and (nouveaux or maj):  # rien de nouveau : on ne réécrit pas le fichier
        json.dump(ev, open(D + "evenements.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
