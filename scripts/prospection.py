#!/usr/bin/env python3
"""Classe les secteurs à démarcher (résidentiel et professionnel) à partir des alertes
et des programmes immobiliers, et écrit appli/data/prospection.json (affiché dans l'appli).
Lancé automatiquement par scripts/publier.sh ; peut aussi être lancé à la main :
  python3 scripts/prospection.py            (écrit le fichier et affiche le top 10)
Règle : on vise des quartiers et des commerces voisins, jamais le logement d'une victime."""
import json, math, re, sys
from datetime import date, datetime
from zoneinfo import ZoneInfo

AUJ = date.today()
import os
EV = json.load(open(os.environ.get("EVENEMENTS", "appli/data/evenements.json")))
SORTIE = os.environ.get("SORTIE", "appli/data/prospection.json")
SHOPS = json.load(open("appli/data/commerces.json"))
CATS = ["Alimentation", "Restaurants, cafés, bars", "Santé, pharmacies", "Mode, beauté, coiffure", "Services, auto, banques", "Autres commerces"]
# Commerces les plus exposés (argent liquide, marchandise de valeur, horaires tardifs)
EXPOSES = {"tobacco", "jewelry", "pharmacy", "optician", "mobile_phone", "electronics", "e-cigarette", "newsagent",
           "convenience", "alcohol", "wine", "gas", "convenience;gas", "bakery", "butcher", "supermarket", "bank",
           "money_lender", "pawnbroker", "computer", "watches", "hearing_aids", "car", "motorcycle", "bicycle"}
TFR = {"tobacco": "Tabac", "jewelry": "Bijouterie", "pharmacy": "Pharmacie", "optician": "Opticien", "mobile_phone": "Téléphonie",
       "electronics": "Électronique", "e-cigarette": "Cigarette électronique", "newsagent": "Presse", "convenience": "Supérette",
       "alcohol": "Cave", "wine": "Caviste", "gas": "Station-service", "convenience;gas": "Station-service", "bakery": "Boulangerie",
       "butcher": "Boucherie", "supermarket": "Supermarché", "bank": "Banque", "restaurant": "Restaurant", "bar": "Bar",
       "cafe": "Café", "fast_food": "Restauration rapide", "hairdresser": "Coiffeur", "clothes": "Vêtements", "beauty": "Institut de beauté",
       "car_repair": "Garage", "car": "Concession auto", "computer": "Informatique", "watches": "Horlogerie", "florist": "Fleuriste",
       "shoes": "Chaussures", "pastry": "Pâtisserie", "deli": "Épicerie fine", "greengrocer": "Primeur", "hearing_aids": "Audioprothésiste",
       "medical_supply": "Matériel médical", "laundry": "Laverie", "travel_agency": "Agence de voyage", "gift": "Cadeaux", "books": "Librairie"}
MEME_TYPE = {"tabac": {"tobacco", "newsagent", "e-cigarette"}, "presse": {"newsagent", "tobacco"}, "pharmac": {"pharmacy"},
             "bijout": {"jewelry", "watches"}, "boulang": {"bakery", "pastry"}, "pâtiss": {"pastry", "bakery"},
             "supérette": {"convenience"}, "superette": {"convenience"}, "épicerie": {"convenience", "deli"},
             "supermarch": {"supermarket"}, "opticien": {"optician"}, "optique": {"optician"}, "téléphon": {"mobile_phone", "electronics"},
             "station": {"gas", "convenience;gas"}, "banque": {"bank"}, "boucher": {"butcher"}, "cave": {"wine", "alcohol"},
             "caviste": {"wine", "alcohol"}, "restaurant": {"restaurant", "fast_food"}, "bar": {"bar", "pub", "cafe"},
             "coiffeur": {"hairdresser", "beauty"}, "garage": {"car_repair", "car"}, "fleur": {"florist"}}
TYPE_FR = {"cambriolage": "cambriolage", "tentative": "tentative de cambriolage", "home-jacking": "home-jacking",
           "agression": "agression", "incendie": "incendie", "squat": "squat"}

def km(a, b, c, d):
    r = math.radians
    x = math.sin(r(c - a) / 2) ** 2 + math.cos(r(a)) * math.cos(r(c)) * math.sin(r(d - b) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(x))

def jour(s):
    try: return datetime.fromisoformat(str(s)[:10]).date()
    except Exception: return None

def fdate(d): return d.strftime("%d/%m") if d else "?"

def logements(e):
    m = re.search(r"(\d+)\s*(logements|appartements|lots|villas|maisons)", (e.get("titre") or "") + " " + (e.get("resume") or ""), re.I)
    return int(m.group(1)) if m else None

# 1. Poids de chaque élément ------------------------------------------------------------
items = []
for e in EV:
    if e.get("lat") is None: continue
    fiab = 1.0 if e.get("fiabilite") == "confirmé" else 0.7
    if e.get("agent") == "securite":
        d = jour(e.get("date_evenement")) or jour(e.get("date_detection"))
        age = (AUJ - d).days if d else 99
        if age > 45 or age < -1: continue
        rec = math.exp(-max(age, 0) / 20)
        if e.get("cible") == "commerce":
            base = {"agression": 12, "cambriolage": 10, "tentative": 6, "incendie": 3, "home-jacking": 6, "squat": 2}.get(e["type"], 4)
            items.append(dict(e=e, seg="pro", w=base * fiab * rec, d=d))
        else:
            base = {"home-jacking": 12, "cambriolage": 10, "tentative": 6, "agression": 6, "squat": 4, "incendie": 3}.get(e["type"], 3)
            items.append(dict(e=e, seg="res", w=base * fiab * rec, d=d))
    else:
        det = jour(e.get("date_detection")); liv = jour(e.get("date_evenement"))
        if det and (AUJ - det).days > 365: continue
        n = logements(e)
        taille = 4 + 3 * math.log2(1 + (n or 10) / 5)
        mult = {"livraison": 1.5, "lotissement": 1.2, "programme-neuf": 1.0, "mise-en-vente": 1.0, "permis": 0.7}.get(e["type"], 1)
        # le meilleur moment : autour de la livraison (emménagement)
        proche = math.exp(-abs((liv - AUJ).days) / 150) if liv else 0.5
        items.append(dict(e=e, seg="immo", w=taille * mult * (0.4 + 0.6 * proche) * fiab, d=liv, n=n))

# Un élément placé sur la mairie (adresse inconnue) est moins utile pour une tournée : on ne sait pas où frapper.
for it in items:
    if it["e"].get("precision") == "commune":
        it["w"] *= 0.6

# 2. Regroupement en secteurs (même commune, moins de 1 km) ------------------------------
items.sort(key=lambda x: -x["w"])
secteurs = []
for it in items:
    e = it["e"]
    flou = e.get("precision") == "commune"  # placé sur la mairie : ne se mélange qu'avec d'autres points « commune »
    for s in secteurs:
        if s["commune"] == e["commune"] and s["flou"] == flou and km(s["lat"], s["lng"], e["lat"], e["lng"]) < 1.0:
            s["items"].append(it); break
    else:
        secteurs.append(dict(commune=e["commune"], lat=e["lat"], lng=e["lng"], flou=flou, items=[it]))

# 3. Score, raisons, conseils ------------------------------------------------------------
out = []
for s in secteurs:
    its = s["items"]
    res = sum(i["w"] for i in its if i["seg"] == "res")
    pro = sum(i["w"] for i in its if i["seg"] == "pro")
    imm = sum(i["w"] for i in its if i["seg"] == "immo")
    score = res + pro + imm
    if res and imm: score *= 1.3  # nouveaux habitants dans un quartier touché
    tot = sum(i["w"] for i in its)
    s["lat"] = round(sum(i["e"]["lat"] * i["w"] for i in its) / tot, 5)
    s["lng"] = round(sum(i["e"]["lng"] * i["w"] for i in its) / tot, 5)
    raisons, conseils = [], []
    sec_res = [i for i in its if i["seg"] == "res"]
    sec_pro = [i for i in its if i["seg"] == "pro"]
    immo = [i for i in its if i["seg"] == "immo"]
    if sec_res:
        par = {}
        for i in sec_res: par.setdefault(i["e"]["type"], []).append(i["d"])
        for t, ds in par.items():
            nom = TYPE_FR.get(t, t)
            raisons.append(f"{len(ds)} {nom}{'s' if len(ds) > 1 and not nom.endswith('s') else ''} visant des logements ({', '.join(fdate(d) for d in sorted(ds))})")
        conseils.append("Porte-à-porte dans le quartier : les habitants ont entendu parler des faits récents.")
    if sec_pro:
        for i in sec_pro:
            raisons.append(f"{TYPE_FR.get(i['e']['type'], i['e']['type']).capitalize()} – {i['e'].get('cible_nom') or 'commerce'} ({fdate(i['d'])})")
    if immo:
        for i in immo:
            e = i["e"]; nom = e.get("cible_nom") or e.get("titre")
            quoi = {"livraison": "livrée", "programme-neuf": "programme neuf", "mise-en-vente": "en vente", "lotissement": "lotissement", "permis": "permis accordé"}.get(e["type"], e["type"])
            raisons.append(f"« {nom} » – {quoi}" + (f", {i['n']} logements" if i.get("n") else "") + (f", livraison {fdate(i['d'])}/{i['d'].year}" if i["d"] and e["type"] in ("programme-neuf", "mise-en-vente", "livraison") else ""))
        conseils.append("Nouveaux occupants : se présenter au moment de l'emménagement (syndic, gardien, bureau de vente).")
    # commerces à démarcher autour des faits (secteur pro, ou quartier résidentiel touché)
    voisins = []
    if sec_pro or sec_res:
        rayon = 0.5 if sec_pro else 0.3
        for la, ln, g, n, t, *_ in SHOPS:
            d = km(s["lat"], s["lng"], la, ln)
            if d <= rayon:
                voisins.append([la, ln, g, n or "", t, round(d * 1000), t in EXPOSES])
        # même type que le commerce visé d'abord (ex. un tabac braqué → les autres tabacs du secteur), puis les plus exposés
        memes = set()
        for i in sec_pro:
            cn = (i["e"].get("cible_nom") or "").lower()
            for mot, types in MEME_TYPE.items():
                if mot in cn: memes |= types
        voisins.sort(key=lambda v: (v[4] not in memes, not v[6], v[5]))
        if sec_pro:
            nx = sum(1 for v in voisins if v[6])
            raisons.append(f"{len(voisins)} commerces à moins de 500 m, dont {nx} très exposés")
            conseils.insert(0, "Visiter les commerces voisins, en commençant par les plus exposés (tabac, pharmacie, bijouterie, supérette…).")
    seg = "mixte" if (res or imm) and pro else ("professionnel" if pro else "résidentiel")
    lieux = [i["e"].get("lieu") for i in its if i["e"].get("lieu") and i["e"].get("precision") != "commune"]
    out.append(dict(commune=s["commune"], lieu=lieux[0] if lieux else ("" if s["flou"] else ""), precis=not s["flou"], lat=s["lat"], lng=s["lng"], segment=seg,
                    score=round(score, 1), raisons=raisons, conseils=conseils, evenements=[i["e"]["id"] for i in its],
                    commerces=[[v[0], v[1], v[2], v[3], v[4], v[5]] for v in voisins[:40]],
                    nb_commerces=len(voisins)))

out.sort(key=lambda x: -x["score"])
mx = out[0]["score"] if out else 1
for r, s in enumerate(out, 1):
    s["rang"] = r
    s["priorite"] = "haute" if s["score"] >= 0.6 * mx else "moyenne" if s["score"] >= 0.3 * mx else "basse"
json.dump({"genere": datetime.now(ZoneInfo("Europe/Paris")).isoformat(timespec="seconds"), "secteurs": out},
          open(SORTIE, "w"), ensure_ascii=False, indent=1)
open(SORTIE, "a").write("\n")
if "-q" not in sys.argv:
    print(f"{len(out)} secteurs classés")
    for s in out[:10]:
        print(f"{s['rang']:>2}. [{s['segment']}, {s['priorite']}] {s['commune']}{' – ' + s['lieu'] if s['lieu'] else ''} (score {s['score']})")
        for r in s["raisons"]: print("     · " + r)
