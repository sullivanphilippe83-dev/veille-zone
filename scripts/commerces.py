#!/usr/bin/env python3
"""Mise à jour hebdomadaire des commerces de la zone à partir du répertoire officiel des entreprises
(SIRENE, via https://recherche-entreprises.api.gouv.fr, données publiques et libres).

- ajoute les commerces ouverts absents de appli/data/commerces.json ;
- retire les commerces venus de SIRENE qui ont fermé depuis ;
- écrit le bilan de la mise à jour dans appli/data/commerces-bilan.json.

Protection des données : seuls les établissements de sociétés (personnes morales) et les entrepreneurs
individuels ayant une enseigne (vitrine) sont retenus ; le nom affiché est l'enseigne ou le nom commercial,
jamais un nom de dirigeant ; les établissements non diffusibles sont ignorés.

Usage : python3 scripts/commerces.py [--communes 83069,83137] [--essai]
"""
import json, math, re, subprocess, sys, time, unicodedata, urllib.request, urllib.parse
from datetime import date, datetime, timedelta

API = "https://recherche-entreprises.api.gouv.fr/search"
D = "appli/data/"

# Code d'activité (NAF) → (groupe de l'appli, type)
# groupes : 0 Alimentation, 1 Restaurants/cafés/bars, 2 Santé, 3 Mode/beauté/coiffure, 4 Services/auto/banques, 5 Autres
NAF = {
    "47.11A": (0, "frozen_food"), "47.11B": (0, "convenience"), "47.11C": (0, "convenience"), "47.11D": (0, "supermarket"),
    "47.11F": (0, "supermarket"), "47.21Z": (0, "greengrocer"), "47.22Z": (0, "butcher"), "47.23Z": (0, "seafood"),
    "47.24Z": (0, "bakery"), "10.71C": (0, "bakery"), "10.71D": (0, "pastry"), "10.13B": (0, "butcher"),
    "47.25Z": (0, "alcohol"), "47.29Z": (0, "deli"), "56.10A": (1, "restaurant"), "56.10B": (1, "restaurant"),
    "56.10C": (1, "fast_food"), "56.30Z": (1, "bar"), "47.73Z": (2, "pharmacy"), "47.74Z": (2, "medical_supply"),
    "47.78A": (2, "optician"), "75.00Z": (2, "veterinary"), "47.71Z": (3, "clothes"), "47.72A": (3, "shoes"),
    "47.72B": (3, "bag"), "47.75Z": (3, "cosmetics"), "47.77Z": (3, "jewelry"), "96.02A": (3, "hairdresser"),
    "96.02B": (3, "beauty"), "45.11Z": (4, "car"), "45.20A": (4, "car_repair"), "45.20B": (4, "car_repair"),
    "45.32Z": (4, "car_parts"), "45.40Z": (4, "motorcycle"), "64.19Z": (4, "bank"), "66.22Z": (4, "insurance"),
    "68.31Z": (4, "estate_agent"), "79.11Z": (4, "travel_agency"), "96.01B": (4, "dry_cleaning"),
    "96.03Z": (4, "funeral_directors"), "47.41Z": (4, "computer"), "47.42Z": (4, "mobile_phone"),
    "47.43Z": (4, "electronics"), "47.54Z": (4, "electronics"), "47.26Z": (5, "tobacco"), "47.30Z": (5, "gas"),
    "47.51Z": (5, "fabric"), "47.52A": (5, "hardware"), "47.52B": (5, "doityourself"), "47.53Z": (5, "interior_decoration"),
    "47.59A": (5, "furniture"), "47.59B": (5, "houseware"), "47.61Z": (5, "books"), "47.62Z": (5, "newsagent"),
    "47.63Z": (5, "music"), "47.64Z": (5, "sports"), "47.65Z": (5, "toys"), "47.76Z": (5, "florist"),
    "47.78C": (5, "gift"), "47.79Z": (5, "second_hand"), "93.13Z": (5, "fitness"),
}
LOTS = [list(NAF)[i:i + 12] for i in range(0, len(NAF), 12)]  # requêtes par lots de codes


ECHECS = []


def api(params, essais=4):
    url = API + "?" + urllib.parse.urlencode(params)
    for i in range(essais):
        r = subprocess.run(["curl", "-s", "-m", "40", "--retry", "3", "--retry-delay", "2", "--retry-all-errors",
                            "-A", "veille-zone", "-w", "\n%{http_code}", url], capture_output=True)
        corps, _, code = r.stdout.decode("utf-8", "replace").rpartition("\n")
        if code == "200":
            try:
                return json.loads(corps)
            except ValueError:
                pass
        if code == "400":
            return None
        time.sleep(15 if code == "429" else 3 * (i + 1))
    ECHECS.append(url)  # page abandonnée après plusieurs essais : on continue sans elle
    return None


def sans_acc(s):
    return "".join(c for c in unicodedata.normalize("NFD", s or "") if unicodedata.category(c) != "Mn").lower()


MOTS_VIDES = {"sarl", "sas", "sasu", "eurl", "sa", "snc", "sci", "la", "le", "les", "l", "de", "du", "des", "d", "et", "chez", "au", "aux", "a"}


def jetons(s):
    return {t for t in re.findall(r"[a-z0-9]+", sans_acc(s)) if t not in MOTS_VIDES and len(t) > 1}


def joli(s):
    s = re.sub(r"\s+", " ", s or "").strip()
    if s.isupper():
        s = s.title().replace("'S ", "'s ")
        s = re.sub(r"\b(De|Du|Des|La|Le|Les|Et|Au|Aux|D'|L')\b", lambda m: m.group(1).lower(), s)
        s = s[:1].upper() + s[1:]
    return s[:60]


def km(a, b, c, d):
    return math.hypot((a - c) * 111.2, (b - d) * 111.2 * math.cos(math.radians(a)))


# Activités souvent exercées à domicile par un entrepreneur individuel (mandataire immobilier, courtier,
# esthéticienne à domicile, revendeur auto, vente diverse) : sans société, on ne les affiche pas.
A_DOMICILE = {"68.31Z", "66.22Z", "96.02B", "45.11Z", "47.78C", "47.79Z", "79.11Z"}


FORMES = re.compile(r"^(sarl|eurl|sasu|sas|sa|snc|selarl|selas|selafa|selca|scp)\s+|\s+(sarl|eurl|sasu|sas|sa|snc)$", re.I)
GENERIQUE = {"pharmacy": "Pharmacie", "veterinary": "Clinique vétérinaire", "optician": "Opticien"}


def propre(nom, naf, r):
    """Retire la forme juridique du nom affiché. Une société d'exercice libéral (SELARL, SELAS…) porte souvent
    le nom de ses associés : on affiche alors un nom générique (jamais de nom de personne)."""
    if not nom:
        return nom
    cj = str(r.get("nature_juridique", ""))
    if cj in ("5385", "5485", "5585", "5685", "5785", "6561") or re.match(r"(?i)sel|scp\b", nom):
        reste = FORMES.sub("", nom).strip()
        # nom générique, sauf un nom de lieu (« Pharmacie des Iles d'Or », « du Port ») qui ne désigne personne
        if GENERIQUE.get(NAF.get(naf, (0, ""))[1]) and not re.search(r"(?i)\b(du|des|de la|de l'|d'|de)\b", reste):
            return GENERIQUE[NAF[naf][1]]
        return reste or nom
    nom = FORMES.sub("", nom).strip() or nom
    # pharmacie nommée d'après ses pharmaciens (« Pharmacie Dupont et Durand ») : nom générique
    m = re.match(r"(?i)pharmacie\s+(.+)$", nom)
    if m and NAF.get(naf, (0, ""))[1] == "pharmacy" and re.fullmatch(r"[A-Z][a-zé]+(\s+(et\s+)?[A-Z][a-zé]+)+", m.group(1)) \
            and not re.search(r"(?i)\b(saint|sainte|st|ste|centrale|grande|nouvelle|gare|port|plage|centre|village|provence|var)\b", m.group(1)):
        return "Pharmacie"
    return nom


def nom_affiche(r, m):
    n = _nom_affiche(r, m)
    return propre(n, m.get("activite_principale"), r) if n else n


def _nom_affiche(r, m):
    ei = str(r.get("nature_juridique", "")).startswith("1")
    if ei and m.get("activite_principale") in A_DOMICILE:
        return None
    ens = [e for e in (m.get("liste_enseignes") or []) if e] + ([m["nom_commercial"]] if m.get("nom_commercial") else [])
    if ens:
        nom = ens[0]
        # entrepreneur individuel dont l'enseigne reprend son nom de personne : ignoré (jamais de nom de particulier)
        if ei and jetons(nom) & jetons(re.sub(r"\(.*?\)", " ", r.get("nom_complet") or "")):
            return None
        return joli(nom)
    if ei:
        return None  # entrepreneur individuel sans enseigne : nom de personne, possible domicile → ignoré
    return joli(r.get("nom_raison_sociale") or r.get("nom_complet"))


def collecte(insee):
    """Établissements ouverts de la commune dont l'activité est dans NAF."""
    trouves = {}
    for lot in LOTS:
        page = 1
        while True:
            d = api({"code_commune": insee, "activite_principale": ",".join(lot), "etat_administratif": "A",
                     "per_page": 25, "page": page, "minimal": "true", "include": "matching_etablissements"})
            time.sleep(0.16)
            if not d:
                break
            for r in d.get("results", []):
                for m in r.get("matching_etablissements") or []:
                    if m.get("commune") != insee or m.get("etat_administratif") != "A":
                        continue
                    if m.get("activite_principale") not in NAF or m.get("statut_diffusion_etablissement", "O") != "O":
                        continue
                    try:
                        la, lo = float(m.get("latitude")), float(m.get("longitude"))
                    except (TypeError, ValueError):
                        continue  # position absente ou protégée ([PROTÉGÉ]) : ignoré
                    if "PROTÉGÉ" in json.dumps(m, ensure_ascii=False):
                        continue  # établissement en diffusion protégée
                    nom = nom_affiche(r, m)
                    if not nom:
                        continue
                    g, t = NAF[m["activite_principale"]]
                    trouves[m["siret"]] = dict(lat=round(la, 5), lng=round(lo, 5),
                                               g=g, t=t, nom=nom, creation=m.get("date_creation") or "")
            if page >= d.get("total_pages", 1) or page >= 400:
                break
            page += 1
    return trouves


def main():
    essai = "--essai" in sys.argv
    codes = json.load(open(D + "codes-postaux.json", encoding="utf-8"))
    insee = {}
    for nom, v in codes.items():
        i = v.get("insee") if isinstance(v, dict) else v[-1]
        insee[i] = nom
    if "--communes" in sys.argv:
        garder = sys.argv[sys.argv.index("--communes") + 1].split(",")
        insee = {k: v for k, v in insee.items() if k in garder}
    shops = json.load(open(D + "commerces.json", encoding="utf-8"))
    # index spatial grossier des commerces existants (~110 m)
    grille = {}
    for s in shops:
        grille.setdefault((round(s[0] * 900), round(s[1] * 900)), []).append(s)

    def deja(c):
        jt = jetons(c["nom"])
        kx, ky = round(c["lat"] * 900), round(c["lng"] * 900)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for s in grille.get((kx + dx, ky + dy), []):
                    dist = km(c["lat"], c["lng"], s[0], s[1])
                    if dist > 0.15:
                        continue
                    js = jetons(s[3])
                    if jt and js and (jt & js) and (len(jt & js) / min(len(jt), len(js)) >= 0.5):
                        return True  # même nom à moins de 150 m
                    if dist < 0.04 and s[2] == c["g"]:
                        return True  # même famille d'activité quasiment à la même adresse
                    if dist < 0.08 and s[4] == c["t"]:
                        return True  # même type de commerce à moins de 80 m (même boutique, nom différent)
        return False

    connus = {s[5] for s in shops if len(s) > 5 and s[5]}  # SIRET des commerces déjà importés

    def charge(item):
        i, nomc = item
        cache = f"/tmp/veille-commerces-{date.today().isoformat()}-{i}.json"
        try:
            return i, json.load(open(cache))
        except Exception:
            pass
        n_ech = len(ECHECS)
        t0 = time.time()
        tr = collecte(i)
        if len(ECHECS) == n_ech:
            json.dump(tr, open(cache, "w"))
        print(f"  {nomc} : {len(tr)} établissements lus ({time.time() - t0:.0f} s)", flush=True)
        return i, tr

    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(6) as pool:  # 6 communes à la fois (limite de l'API : 7 requêtes par seconde)
        resultats = dict(pool.map(charge, sorted(insee.items(), key=lambda x: x[1])))

    vus, ajoutes, par_commune = set(), [], {}
    for i, nomc in sorted(insee.items(), key=lambda x: x[1]):
        trouves = resultats[i]
        vus |= set(trouves)
        k = 0
        for siret, c in trouves.items():
            if siret in connus or deja(c):
                continue
            shops.append([c["lat"], c["lng"], c["g"], c["nom"], c["t"], siret, c["creation"]])
            grille.setdefault((round(c["lat"] * 900), round(c["lng"] * 900)), []).append(shops[-1])
            ajoutes.append(dict(commune=nomc, nom=c["nom"], type=c["t"], creation=c["creation"], lat=c["lat"], lng=c["lng"]))
            k += 1
        par_commune[nomc] = k
        print(f"{nomc} : {len(trouves)} établissements, {k} ajoutés", flush=True)

    # commerces venus de SIRENE et fermés depuis (absents des établissements ouverts) → retirés
    fermes = []
    if "--communes" not in sys.argv and not ECHECS:  # résultats complets seulement
        garde = []
        for s in shops:
            if len(s) > 5 and s[5] and s[5] not in vus:
                fermes.append(s[3])
            else:
                garde.append(s)
        shops = garde

    aujourd = date.today()
    recents = sorted([a for a in ajoutes if a["creation"] and (aujourd - timedelta(days=60)).isoformat() <= a["creation"] <= aujourd.isoformat()],
                     key=lambda a: a["creation"], reverse=True)
    bilan = dict(date=aujourd.isoformat(), total=len(shops), ajoutes=len(ajoutes), fermes=len(fermes),
                 par_commune={k: v for k, v in sorted(par_commune.items(), key=lambda x: -x[1]) if v},
                 nouveaux_ouverts=recents[:200], exemples_fermes=fermes[:30],
                 source="Répertoire SIRENE (INSEE) via recherche-entreprises.api.gouv.fr")
    if ECHECS:
        print(f"ATTENTION : {len(ECHECS)} page(s) de résultats n'ont pas pu être lues (relancer le script pour les reprendre).")
        print("Aucun commerce retiré cette fois-ci (résultats incomplets).")
    print(f"\nTotal {len(shops)} commerces : +{len(ajoutes)} ajoutés, -{len(fermes)} fermés, {len(recents)} ouverts ces 60 derniers jours.")
    if essai:
        print("(essai : rien n'est écrit)")
        return
    json.dump(shops, open(D + "commerces.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    json.dump(bilan, open(D + "commerces-bilan.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
