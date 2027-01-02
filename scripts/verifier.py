#!/usr/bin/env python3
"""Contrôle qualité de appli/data/evenements.json, lancé automatiquement par
scripts/publier.sh avant chaque publication.
- ERREUR  : la publication est bloquée tant que ce n'est pas corrigé.
- ATTENTION : publié quand même, mais à améliorer au prochain passage.
Usage : python3 scripts/verifier.py [fichier]"""
import json, math, re, sys
from datetime import date, datetime, timedelta
from urllib.parse import urlparse

F = sys.argv[1] if len(sys.argv) > 1 else "appli/data/evenements.json"
TYPES = {"securite": {"cambriolage", "tentative", "home-jacking", "agression", "incendie", "squat"},
         "immobilier": {"programme-neuf", "lotissement", "livraison", "mise-en-vente", "permis", "construction", "residence"}}
PRECISIONS = {"adresse", "parcelle", "rue", "quartier", "commune"}
FIAB = {"confirmé", "probable"}
# Sources officielles : une seule suffit pour « confirmé »
OFFICIEL = re.compile(r"(\.gouv\.fr$|sdis\d*\.fr$|gendarmerie|police|marinspompiers|"
                      r"statistiques\.developpement-durable|toulon\.fr$|hyeres\.fr$|la-seyne\.fr$|laciotat\.com$|"
                      r"aubagne\.fr$|metropoletpm\.fr$|ampmetropole\.fr$|ademe\.fr$|anah\.fr$|mairie|ville-)")
# Pages officielles de promoteurs/bailleurs : valent « confirmé » pour l'immobilier
PROMOTEURS = re.compile(r"(bouygues-immobilier|cogedim|nexity|kaufmanbroad|vinci-immobilier|icade|marignan|lnc\.fr|"
                        r"quartus|erilia|unicil|varhabitat|toulon-habitat|pitch|edelis|sagec)")
SOCIAUX = re.compile(r"(facebook|instagram|tiktok|x\.com|twitter|t\.me|whatsapp|snapchat)")

err, att = [], []
def E(i, m): err.append(f"{i} : {m}")
def A(i, m): att.append(f"{i} : {m}")

def km(a, b, c, d):
    r = math.radians
    x = math.sin(r(c - a) / 2) ** 2 + math.cos(r(a)) * math.cos(r(c)) * math.sin(r(d - b) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(x))

def jour(s):
    try:
        return datetime.fromisoformat(str(s)[:10]).date()
    except Exception:
        return None

try:
    ev = json.load(open(F))
except Exception as x:
    print(f"ERREUR : {F} n'est pas un JSON valide ({x})"); sys.exit(1)
zone = set(json.load(open("appli/data/zone.json"))["communes"])
mairies = {c[0]: (c[1], c[2]) for c in json.load(open("appli/data/communes.json"))}
auj = date.today()
if not isinstance(ev, list):
    print("ERREUR : le fichier doit contenir une liste"); sys.exit(1)

ids, cles = set(), {}
for n, e in enumerate(ev):
    i = e.get("id") or f"élément n°{n+1}"
    ag = e.get("agent")
    if not e.get("id"): E(i, "pas d'id")
    elif e["id"] in ids: E(i, "id en double")
    ids.add(e.get("id"))
    if ag not in TYPES: E(i, f"agent inconnu « {ag} »"); continue
    if not e["id"].startswith("sec-" if ag == "securite" else "immo-"): A(i, "l'id devrait commencer par " + ("sec-" if ag == "securite" else "immo-"))
    if e.get("type") not in TYPES[ag]: E(i, f"type « {e.get('type')} » non reconnu (attendu : {', '.join(sorted(TYPES[ag]))})")
    for ch in ("titre", "resume", "commune", "date_detection"):
        if not str(e.get(ch) or "").strip(): E(i, f"champ « {ch} » vide")
    c = e.get("commune")
    if c and c not in zone: E(i, f"commune « {c} » hors zone (ou mal orthographiée)")
    if e.get("cible") not in ("commerce", "residence"): E(i, "champ « cible » doit valoir commerce ou residence")
    if not str(e.get("cible_nom") or "").strip(): A(i, "« cible_nom » vide")
    # position
    try:
        lat, lng = float(e["lat"]), float(e["lng"])
    except Exception:
        E(i, "lat/lng manquants ou invalides"); lat = lng = None
    if e.get("precision") not in PRECISIONS: E(i, f"precision « {e.get('precision')} » invalide")
    if lat is not None and c in mairies:
        d = km(lat, lng, *mairies[c])
        if d > 15: E(i, f"le point est à {d:.0f} km de la mairie de {c} : géocodage faux (autre ville ?)")
        elif e.get("precision") == "commune" and d > 0.5: A(i, "precision « commune » mais le point n'est pas sur la mairie")
    if e.get("precision") == "commune": A(i, "position à la mairie : chercher la rue ou l'adresse pour préciser")
    # dates
    dd, de = jour(e.get("date_detection")), jour(e.get("date_evenement"))
    if not dd: E(i, "date_detection illisible")
    elif dd > auj + timedelta(days=1): E(i, "date_detection dans le futur")
    if e.get("date_evenement") and not de: E(i, "date_evenement illisible")
    if ag == "securite" and de and de > auj + timedelta(days=1): E(i, "incident daté dans le futur")
    if ag == "securite" and de and dd and (dd - de).days > 7: A(i, "incident de plus de 7 jours au moment de la détection")
    # sources et fiabilité
    src = e.get("sources") or []
    doms = set()
    for s in src:
        u = str(s.get("url") or "")
        p = urlparse(u)
        if p.scheme not in ("http", "https") or not p.netloc: E(i, f"lien de source invalide « {u[:60]} »"); continue
        if SOCIAUX.search(p.netloc): E(i, f"source réseau social non admise ({p.netloc})")
        doms.add(p.netloc.lower().removeprefix("www."))
    if not src: E(i, "aucune source")
    f = e.get("fiabilite")
    if f not in FIAB: E(i, f"fiabilite « {f} » invalide (confirmé ou probable)")
    officiel = any(OFFICIEL.search(d) for d in doms)
    # relevé terrain du propriétaire (issue « ajout-terrain » du dépôt) : vaut confirmé
    terrain = any("github.com/sullivanphilippe83-dev/veille-zone/issues/" in (x.get("url") or "") for x in e.get("sources") or [])
    officiel = officiel or terrain
    promo = any(PROMOTEURS.search(d) for d in doms)
    if f == "confirmé" and not (len(doms) >= 2 or officiel or (ag == "immobilier" and promo)):
        E(i, "« confirmé » exige une source officielle ou deux sites différents : mettre « probable » ou ajouter une source")
    if f == "probable":
        A(i, "« probable » : chercher une source officielle ou un deuxième média pour passer en « confirmé »" if len(doms) < 2
          else "« probable » avec plusieurs sources : vérifier qu'elles sont indépendantes (pas des agrégateurs d'annonces)")
    # données personnelles : pas de numéro de rue d'un particulier
    if ag == "securite" and e.get("cible") == "residence" and re.match(r"^\s*\d+\s*(bis|ter)?\b", str(e.get("lieu") or "")):
        E(i, "numéro de rue d'un logement de particulier : garder seulement la rue ou le quartier")
    # doublons probables
    if lat is not None and de:
        k = (ag, e.get("type"), c)
        for (j, la, lo, d2) in cles.get(k, []):
            if abs((de - d2).days) <= 1 and km(lat, lng, la, lo) < 0.3:
                E(i, f"doublon probable de {j} (même type, même commune, même date, même lieu) : fusionner les sources")
        cles.setdefault(k, []).append((i, lat, lng, de))

print(f"Contrôle qualité : {len(ev)} éléments, {len(err)} erreur(s), {len(att)} point(s) d'attention")
for m in err: print("ERREUR    " + m)
for m in att: print("ATTENTION " + m)
sys.exit(1 if err else 0)
