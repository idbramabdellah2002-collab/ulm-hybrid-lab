"""Catalogue de composants réels et sélection selon les contraintes du dimensionnement.

Les caractéristiques viennent des fiches constructeur ou de sources publiques citées dans
`source_url`. Elles sont à revérifier avant toute utilisation. Les masses des fiches
n'incluent pas toujours le contrôleur, les câbles, les supports ni le refroidissement.
"""
import json
import math
import re
import urllib.request
from pathlib import Path
from urllib.parse import urljoin, quote

DOSSIER_IMAGES = Path(__file__).resolve().parent / "assets" / "images"
UA = {"User-Agent": "Mozilla/5.0 (ULM-Hybrid-Lab, usage pédagogique)"}

WIKI = "https://en.wikipedia.org/wiki/"
THERMIQUE, MOTEUR, GENERATRICE, BATTERIE = "thermique", "moteur_elec", "generatrice", "batterie"

CATALOGUE = [
    # ---------- moteurs thermiques ----------
    dict(id="rotax_503", nom="Rotax 503 UL", roles=[THERMIQUE], puissance_kw=37.0, masse_kg=31.4,
         detail="37 kW (50 ch) à 6800 tr/min ; masse déduite du rapport puissance/masse de 1,18 kW/kg",
         en_production=False, note="Modèle arrêté (fin de production 2011) : à considérer d'occasion.",
         source_url=WIKI + "Rotax_503", page_image=WIKI + "Rotax_503"),
    dict(id="rotax_582", nom="Rotax 582 UL", roles=[THERMIQUE], puissance_kw=48.0, masse_kg=50.0,
         detail="48 kW (64 ch) à 6500 tr/min ; masse à vide 50 kg avec démarreur, carburateurs et réducteur",
         en_production=False, note="Modèle historique, hors production.",
         source_url=WIKI + "Rotax_582", page_image=WIKI + "Rotax_582"),
    dict(id="rotax_912ul", nom="Rotax 912 UL (80 ch)", roles=[THERMIQUE], puissance_kw=59.6, masse_kg=59.4,
         detail="59,6 kW ; moteur avec réducteur 55,4 kg + échappement 4,0 kg",
         en_production=True, note="4 cylindres à plat, 4 temps.",
         source_url="https://motive.aero/engine-details/rotax-912ul/315",
         page_image="https://www.flyrotax.com/products/912-ul-a-f"),
    dict(id="rotax_912uls", nom="Rotax 912 ULS (100 ch)", roles=[THERMIQUE], puissance_kw=73.5, masse_kg=60.6,
         detail="73,5 kW ; moteur avec réducteur 56,6 kg + échappement 4,0 kg",
         en_production=True, note="Meilleur rapport puissance/masse de sa classe selon le constructeur.",
         source_url="https://www.flyrotax.com/assets/files/products/Datasheet-Aircraft-Engine-Rotax-912ULS.pdf",
         page_image="https://www.flyrotax.com/products/912-uls-s"),
    # ---------- moteurs électriques ----------
    dict(id="geiger_hdp10", nom="Geiger HDP 10", roles=[MOTEUR], puissance_kw=12.5, masse_kg=3.75,
         detail="12,5 kW à 1950 tr/min, 58 V, rendement jusqu'à 93 %",
         en_production=None, note="Moteur sans réducteur.", source_url=WIKI + "Geiger_HDP_10",
         page_image=WIKI + "Geiger_HDP_10"),
    dict(id="geiger_hdp135", nom="Geiger HDP 13.5", roles=[MOTEUR], puissance_kw=13.5, masse_kg=4.70,
         detail="13,5 kW, 58 V", en_production=None, note="Moteur sans réducteur.",
         source_url=WIKI + "Geiger_HDP_13.5", page_image=WIKI + "Geiger_HDP_13.5"),
    dict(id="geiger_hpd16", nom="Geiger HPD 16", roles=[MOTEUR], puissance_kw=20.0, masse_kg=4.7,
         detail="20 kW à 2200 tr/min", en_production=None,
         note="Données d'un répertoire tiers : à confirmer auprès du constructeur.",
         source_url="https://aeroenginesaz.com/en/brand_geiger-engineering"),
    dict(id="geiger_hpd32d", nom="Geiger HPD 32D (double)", roles=[MOTEUR], puissance_kw=40.0, masse_kg=12.0,
         detail="40 kW à 2200 tr/min, double bobinage", en_production=None,
         note="Données d'un répertoire tiers : à confirmer auprès du constructeur.",
         source_url="https://aeroenginesaz.com/en/brand_geiger-engineering"),
    dict(id="yuneec_pd20", nom="Yuneec Power Drive 20", roles=[MOTEUR], puissance_kw=20.0, masse_kg=8.2,
         detail="20 kW à 2400 tr/min, 67 V", en_production=None, note="Moteur sans réducteur.",
         source_url=WIKI + "Yuneec_Power_Drive_20", page_image=WIKI + "Yuneec_Power_Drive_20"),
    dict(id="emrax188_ac", nom="EMRAX 188 (refroidi par air)", roles=[MOTEUR, GENERATRICE], puissance_kw=23.0,
         masse_kg=7.1, detail="23 kW continus, 60 kW de pointe (30 s), 7,1 kg",
         en_production=True, note="Moteur-génératrice à flux axial ; contrôleur à ajouter.",
         source_url="https://emrax.com/wp-content/uploads/2025/03/EMRAX-188_datasheet_v1.7.pdf",
         page_image="https://emrax.com/?p=71177"),
    dict(id="emrax188_cc", nom="EMRAX 188 (refroidissement combiné)", roles=[MOTEUR, GENERATRICE],
         puissance_kw=33.0, masse_kg=7.6, detail="33 kW continus, 60 kW de pointe (30 s), 7,6 kg",
         en_production=True, note="Moteur-génératrice à flux axial ; contrôleur à ajouter.",
         source_url="https://emrax.com/wp-content/uploads/2025/03/EMRAX-188_datasheet_v1.7.pdf",
         page_image="https://emrax.com/?p=71177"),
    dict(id="emrax228_ac", nom="EMRAX 228 (refroidi par air)", roles=[MOTEUR, GENERATRICE], puissance_kw=48.0,
         masse_kg=12.9, detail="48 kW continus, 124 kW de pointe (30 s), 12,9 kg",
         en_production=True, note="Moteur-génératrice à flux axial ; contrôleur à ajouter.",
         source_url="https://emrax.com/wp-content/uploads/2025/03/EMRAX-228_datasheet_v1.7.pdf",
         page_image="https://emrax.com/e-motors/emrax-228/"),
    dict(id="emrax228_cc", nom="EMRAX 228 (refroidissement combiné)", roles=[MOTEUR, GENERATRICE],
         puissance_kw=75.0, masse_kg=13.2, detail="75 kW continus, 124 kW de pointe (30 s), 13,2 kg",
         en_production=True, note="Moteur-génératrice à flux axial ; contrôleur à ajouter.",
         source_url="https://emrax.com/wp-content/uploads/2025/03/EMRAX-228_datasheet_v1.7.pdf",
         page_image="https://emrax.com/e-motors/emrax-228/"),
    # ---------- batteries (unité modulaire : on en met n en parallèle ou série) ----------
    dict(id="airenergy_5kwh", nom="Module batterie 5 kWh (projet SiFlA, airenergy)", roles=[BATTERIE],
         capacite_kwh=5.0, masse_kg=24.0, detail="100 Ah, 50,4 V nominal, 24 kg, soit environ 208 Wh/kg",
         en_production=None, note="Concept modulaire pour avions légers ; vérifier la disponibilité.",
         source_url="https://www.airenergy.de/en/?p=454",
         image_url="https://www.airenergy.de/en/wp-content/uploads/2024/04/Module-komplett272-768x625.png"),
    dict(id="pipistrel_velis", nom="Pack batterie Pipistrel Velis Electro", roles=[BATTERIE],
         capacite_kwh=12.4, masse_kg=70.0, detail="24,8 kWh en deux packs d'environ 70 kg, soit environ 177 Wh/kg",
         en_production=None, legende_image="Avion de référence : Pipistrel Velis Electro",
         note="Pack d'un avion existant, non présenté comme vendu séparément : référence de comparaison.",
         source_url=WIKI + "Pipistrel_Velis_Electro", page_image=WIKI + "Pipistrel_Velis_Electro"),
]

CATALOGUE += [
    # ---------- ajouts : moteurs thermiques ----------
    dict(id="rotax_912is", nom="Rotax 912 iS Sport (100 ch, injection)", roles=[THERMIQUE], puissance_kw=73.5, masse_kg=68.4,
         detail="73,5 kW ; moteur avec réducteur 63,6 kg + échappement 4,8 kg ; injection électronique",
         en_production=True, note="Version à injection du 912.", source_url="https://www.flyrotax.com/products/912-is-sport-isc-sport"),
    dict(id="rotax_914ul", nom="Rotax 914 UL (115 ch, turbo)", roles=[THERMIQUE], puissance_kw=84.5, masse_kg=68.0,
         detail="84,5 kW au décollage (5 min), 73 kW continus ; moteur avec réducteur 64,0 kg + échappement 4,0 kg",
         en_production=True, note="Turbocompressé : performant en altitude.", source_url="https://flyrotax.com/products/914-ul-f"),
    dict(id="jabiru_2200", nom="Jabiru 2200 (80 ch)", roles=[THERMIQUE], puissance_kw=60.0, masse_kg=62.8,
         detail="60 kW à 3300 tr/min ; 62,8 kg avec échappement, carburateurs, démarreur et alternateur ; entraînement direct",
         en_production=True, note="4 cylindres à plat refroidis par air.", source_url="https://jabiru.net.au/?p=130"),
    dict(id="jabiru_3300", nom="Jabiru 3300 (120 ch)", roles=[THERMIQUE], puissance_kw=79.8, masse_kg=83.5,
         detail="79,8 kW continus (89,5 kW en pointe) ; environ 83,5 kg ; 6 cylindres à plat, entraînement direct",
         en_production=True, note="Masse indiquée par la presse spécialisée : à confirmer.", source_url=WIKI + "Jabiru_3300"),
    dict(id="hirth_2301", nom="Hirth 2301 (série 23, 2 temps)", roles=[THERMIQUE], puissance_kw=32.0, masse_kg=34.0,
         detail="32 kW mesurés à pleine charge ; 30,2 kg + 3,8 kg d'échappement ; 2 temps, refroidi par air",
         en_production=True, note="Pour aéronefs de très faible masse.", source_url="https://hirthengines.com/2301"),
    # ---------- ajouts : moteurs électriques (et génératrices) ----------
    dict(id="emrax208_ac", nom="EMRAX 208 (refroidi par air)", roles=[MOTEUR, GENERATRICE], puissance_kw=33.0, masse_kg=9.4,
         detail="33 kW continus, 86 kW de pointe (30 s), 9,4 kg", en_production=True,
         note="Moteur-génératrice à flux axial ; contrôleur à ajouter.", source_url="https://emrax.com/wp-content/uploads/2025/03/EMRAX-208_datasheet_v1.7.pdf"),
    dict(id="emrax208_cc", nom="EMRAX 208 (refroidissement combiné)", roles=[MOTEUR, GENERATRICE], puissance_kw=52.0, masse_kg=10.0,
         detail="52 kW continus, 86 kW de pointe (30 s), 10,0 kg", en_production=True,
         note="Moteur-génératrice à flux axial ; contrôleur à ajouter.", source_url="https://emrax.com/wp-content/uploads/2025/03/EMRAX-208_datasheet_v1.7.pdf"),
    dict(id="emrax228_lc", nom="EMRAX 228 (refroidi par liquide)", roles=[MOTEUR, GENERATRICE], puissance_kw=68.0, masse_kg=13.5,
         detail="68 kW continus, 124 kW de pointe (30 s), 13,5 kg", en_production=True,
         note="Moteur-génératrice à flux axial ; contrôleur à ajouter.", source_url="https://emrax.com/wp-content/uploads/2025/03/EMRAX-228_datasheet_v1.7.pdf"),
    dict(id="pipistrel_e811", nom="Pipistrel E-811 (certifié EASA)", roles=[MOTEUR], puissance_kw=49.2, masse_kg=22.7,
         detail="49,2 kW continus, 57,6 kW au décollage ; 22,7 kg ; refroidi par liquide", en_production=True,
         note="Premier moteur électrique certifié EASA ; contrôleur à ajouter.", source_url="https://www.pipistrel-aircraft.com/products/velis-electro/"),
    dict(id="safran_engineus45", nom="Safran ENGINeUS 45", roles=[MOTEUR], puissance_kw=45.0, masse_kg=18.0,
         detail="45 kW continus, 2500 tr/min, 172 N·m ; 18 kg avec électronique de commande intégrée", en_production=True,
         note="Moteur intelligent avec contrôleur intégré.", source_url="https://www.safran-group.com/products-services/engineustm"),
    # ---------- ajouts : batterie ----------
    dict(id="pipistrel_pb345", nom="Batterie Pipistrel PB345V124E-L", roles=[BATTERIE], capacite_kwh=12.4, masse_kg=70.0,
         detail="12,4 kWh, 345 V, environ 70 kg ; refroidissement liquide (deux packs sur le Velis Electro : 24,8 kWh)",
         en_production=True, note="Pack du Velis Electro ; vérifier la disponibilité à l'unité.",
         source_url="https://www.pipistrel-aircraft.com/products/velis-electro/"),
]
# Entrées sans photo de composant exploitable : retirées du catalogue affiché.
CATALOGUE = [c for c in CATALOGUE if c["id"] not in ("geiger_hpd16", "geiger_hpd32d", "pipistrel_velis")]

# Fabricant, référence commerciale, lien officiel (fabricant ou page de caractéristiques) et pages d'où tirer l'image.
EXTRA = {
    "rotax_503": dict(fabricant="BRP-Rotax", reference="503 UL DCDI", lien=WIKI + "Rotax_503", lien_nom="Page de caractéristiques (Wikipédia)", pages=[WIKI + "Rotax_503"]),
    "rotax_582": dict(fabricant="BRP-Rotax", reference="582 UL", lien=WIKI + "Rotax_582", lien_nom="Page de caractéristiques (Wikipédia)", pages=[WIKI + "Rotax_582"]),
    "rotax_912ul": dict(fabricant="BRP-Rotax", reference="912 UL", lien="https://www.flyrotax.com/products/912-ul-a-f", lien_nom="Site du constructeur Rotax", pages=["https://www.flyrotax.com/products/912-ul-a-f", WIKI + "Rotax_912"]),
    "rotax_912uls": dict(fabricant="BRP-Rotax", reference="912 ULS", lien="https://www.flyrotax.com/products/912-uls-s", lien_nom="Site du constructeur Rotax", pages=["https://www.flyrotax.com/products/912-uls-s", WIKI + "Rotax_912"]),
    "geiger_hdp10": dict(fabricant="Geiger Engineering", reference="HDP 10", lien="https://www.geigerengineering.de", lien_nom="Site du fabricant Geiger Engineering", pages=[WIKI + "Geiger_HDP_10"]),
    "geiger_hdp135": dict(fabricant="Geiger Engineering", reference="HDP 13.5", lien="https://www.geigerengineering.de", lien_nom="Site du fabricant Geiger Engineering", pages=[WIKI + "Geiger_HDP_13.5"]),
    "yuneec_pd20": dict(fabricant="Yuneec International", reference="Power Drive 20", lien=WIKI + "Yuneec_Power_Drive_20", lien_nom="Page de caractéristiques (Wikipédia)", pages=[WIKI + "Yuneec_Power_Drive_20"]),
    "emrax188_ac": dict(fabricant="EMRAX d.o.o.", reference="EMRAX 188, version AC", lien="https://emrax.com/?p=71177", lien_nom="Site du constructeur EMRAX", pages=["https://emrax.com/?p=71177"]),
    "emrax188_cc": dict(fabricant="EMRAX d.o.o.", reference="EMRAX 188, version CC", lien="https://emrax.com/?p=71177", lien_nom="Site du constructeur EMRAX", pages=["https://emrax.com/?p=71177"]),
    "emrax228_ac": dict(fabricant="EMRAX d.o.o.", reference="EMRAX 228, version AC", lien="https://emrax.com/e-motors/emrax-228/", lien_nom="Site du constructeur EMRAX", pages=["https://emrax.com/e-motors/emrax-228/", WIKI + "Emrax_228"]),
    "emrax228_cc": dict(fabricant="EMRAX d.o.o.", reference="EMRAX 228, version CC", lien="https://emrax.com/e-motors/emrax-228/", lien_nom="Site du constructeur EMRAX", pages=["https://emrax.com/e-motors/emrax-228/", WIKI + "Emrax_228"]),
    "airenergy_5kwh": dict(fabricant="airenergy (projet SiFlA)", reference="Module 5 kWh, 100 Ah, 50,4 V", lien="https://www.airenergy.de/en/?p=454", lien_nom="Page du projet airenergy", pages=[]),
}

EXTRA.update({
    "rotax_912is": dict(fabricant="BRP-Rotax", reference="912 iS Sport", lien="https://www.flyrotax.com/products/912-is-sport-isc-sport", lien_nom="Site du constructeur Rotax", pages=["https://www.flyrotax.com/products/912-is-sport-isc-sport", WIKI + "Rotax_912"]),
    "rotax_914ul": dict(fabricant="BRP-Rotax", reference="914 UL", lien="https://flyrotax.com/products/914-ul-f", lien_nom="Site du constructeur Rotax", pages=["https://flyrotax.com/products/914-ul-f", WIKI + "Rotax_914"]),
    "jabiru_2200": dict(fabricant="Jabiru Aircraft", reference="Jabiru 2200", lien="https://jabiru.net.au/?p=130", lien_nom="Site du constructeur Jabiru", pages=[WIKI + "Jabiru_2200"]),
    "jabiru_3300": dict(fabricant="Jabiru Aircraft", reference="Jabiru 3300", lien=WIKI + "Jabiru_3300", lien_nom="Page de caractéristiques (Wikipédia)", pages=[WIKI + "Jabiru_3300"]),
    "hirth_2301": dict(fabricant="Hirth Engines", reference="2301 (série 23)", lien="https://hirthengines.com/2301", lien_nom="Site du constructeur Hirth", pages=["https://hirthengines.com/2301"]),
    "emrax208_ac": dict(fabricant="EMRAX d.o.o.", reference="EMRAX 208, version AC", lien="https://emrax.com/e-motors/emrax-208/", lien_nom="Site du constructeur EMRAX", pages=["https://emrax.com/e-motors/emrax-208/"]),
    "emrax208_cc": dict(fabricant="EMRAX d.o.o.", reference="EMRAX 208, version CC", lien="https://emrax.com/e-motors/emrax-208/", lien_nom="Site du constructeur EMRAX", pages=["https://emrax.com/e-motors/emrax-208/"]),
    "emrax228_lc": dict(fabricant="EMRAX d.o.o.", reference="EMRAX 228, version LC", lien="https://emrax.com/e-motors/emrax-228/", lien_nom="Site du constructeur EMRAX", pages=["https://emrax.com/e-motors/emrax-228/", WIKI + "Emrax_228"]),
    "pipistrel_e811": dict(fabricant="Pipistrel", reference="E-811-268MVLC", lien="https://www.pipistrel-aircraft.com/products/velis-electro/", lien_nom="Site du constructeur Pipistrel", pages=[]),
    "safran_engineus45": dict(fabricant="Safran Electrical & Power", reference="ENGINeUS 45", lien="https://www.safran-group.com/products-services/engineustm", lien_nom="Site du constructeur Safran", pages=[WIKI + "Safran_EngineUS"]),
    "pipistrel_pb345": dict(fabricant="Pipistrel", reference="PB345V124E-L", lien="https://www.pipistrel-aircraft.com/products/velis-electro/", lien_nom="Site du constructeur Pipistrel", pages=[]),
})
for _c in CATALOGUE:
    _c.update(EXTRA[_c["id"]])
PAR_ID = {c["id"]: c for c in CATALOGUE}

TITRES = {THERMIQUE: "Moteur thermique", MOTEUR: "Moteur électrique", GENERATRICE: "Génératrice",
          BATTERIE: "Batterie"}
CLE_MASSE = {THERMIQUE: "Moteur thermique", MOTEUR: "Moteur électrique", GENERATRICE: "Génératrice",
             BATTERIE: "Batterie"}


def exigences(r):
    """Ce que le dimensionnement impose à chaque famille de composants."""
    ex = {}
    if r["moteur_th"] > 0: ex[THERMIQUE] = dict(valeur=r["moteur_th"], unite="kW", libelle="puissance installée")
    if r["moteur_el"] > 0: ex[MOTEUR] = dict(valeur=r["moteur_el"], unite="kW", libelle="puissance installée")
    if r["generatrice"] > 0: ex[GENERATRICE] = dict(valeur=r["generatrice"], unite="kW", libelle="puissance électrique fournie")
    if r["cap"] > 0: ex[BATTERIE] = dict(valeur=r["cap"], unite="kWh", libelle="capacité")
    return ex


def evaluer(c, role, exigence):
    """Nombre d'unités, masse totale, capacité ou puissance totale et verdict de la contrainte."""
    if role == BATTERIE:
        n = max(1, math.ceil(exigence["valeur"] / c["capacite_kwh"] - 1e-9))
        return dict(n=n, masse=n * c["masse_kg"], valeur=n * c["capacite_kwh"], ok=True,
                    raison="")
    ok = c["puissance_kw"] >= exigence["valeur"]
    raison = "" if ok else f"puissance insuffisante ({c['puissance_kw']:.1f} kW < {exigence['valeur']:.1f} kW)"
    return dict(n=1, masse=c["masse_kg"], valeur=c["puissance_kw"], ok=ok, raison=raison)


def proposer(r, mtom):
    """Sélection des composants réels et bilan de masse avec ces composants."""
    ex = exigences(r)
    base = sum(r["masses"][k] for k in ("Cellule", "Charge utile", "Coupleur", "Carburant"))
    familles = {}
    for role, e in ex.items():
        cands = []
        for c in CATALOGUE:
            if role in c["roles"]:
                ev = evaluer(c, role, e)
                cands.append(dict(c=c, **ev))
        valides = sorted([x for x in cands if x["ok"]], key=lambda x: x["masse"])
        en_prod = [x for x in valides if x["c"].get("en_production") is not False]
        choix = (en_prod or valides or [None])[0]
        familles[role] = dict(exigence=e, valides=valides, ecartes=[x for x in cands if not x["ok"]],
                              choix=choix)
    total_reel = base
    lignes = []
    manquants = []
    for role, f in familles.items():
        modele = r["masses"][CLE_MASSE[role]]
        if f["choix"]:
            reel = f["choix"]["masse"]
            nom = f["choix"]["c"]["nom"] + (f" × {f['choix']['n']}" if f["choix"]["n"] > 1 else "")
        else:
            reel, nom = modele, "aucun composant du catalogue"
            manquants.append(TITRES[role])
        total_reel += reel
        lignes.append(dict(role=role, composant=TITRES[role], choix=nom, modele=modele, reel=reel))
    # masse totale si on remplaçait seulement un candidat par un autre
    for role, f in familles.items():
        ref = f["choix"]["masse"] if f["choix"] else 0
        for x in f["valides"]:
            x["total_avion"] = total_reel - ref + x["masse"]
            x["respecte_masse"] = x["total_avion"] <= mtom
    return dict(familles=familles, lignes=lignes, total_reel=total_reel, marge_reelle=mtom - total_reel,
                ok=(total_reel <= mtom) and not manquants, manquants=manquants, base=base)


# ---------------------------------------------------------------- images depuis Internet
def _ouvrir(url, timeout=8):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout)


def _url_image(page_url):
    """Adresse de l'image principale d'une page : API Wikipédia, sinon balise og:image."""
    if "wikipedia.org/wiki/" in page_url:
        titre = page_url.split("/wiki/", 1)[1]
        with _ouvrir("https://en.wikipedia.org/api/rest_v1/page/summary/" + quote(titre, safe="_.()%")) as f:
            d = json.loads(f.read().decode("utf-8"))
        for cle in ("originalimage", "thumbnail"):
            if d.get(cle, {}).get("source"):
                return d[cle]["source"]
        return None
    with _ouvrir(page_url) as f:
        html = f.read(600000).decode("utf-8", "ignore")
    for motif in (r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)',
                  r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']'):
        m = re.search(motif, html, re.I)
        if m:
            return urljoin(page_url, m.group(1))
    return None


def image_locale(comp_id):
    """Chemin d'une image locale du composant ; la télécharge au premier appel. None si impossible."""
    c = PAR_ID[comp_id]
    DOSSIER_IMAGES.mkdir(parents=True, exist_ok=True)
    for ext in ("jpg", "jpeg", "png", "webp"):
        p = DOSSIER_IMAGES / f"{comp_id}.{ext}"
        if p.exists() and p.stat().st_size > 1000:
            return str(p)
    try:
        url = c.get("image_url")
        for page in c.get("pages", []):
            if url:
                break
            try:
                url = _url_image(page)
            except Exception:
                url = None
        if not url:
            return None
        with _ouvrir(url, 12) as f:
            data = f.read(8_000_000)
            ctype = f.headers.get("Content-Type", "")
        ext = "png" if "png" in ctype else "webp" if "webp" in ctype else "jpg"
        if "image" not in ctype and not url.lower().split("?")[0].endswith((".jpg", ".jpeg", ".png", ".webp")):
            return None
        p = DOSSIER_IMAGES / f"{comp_id}.{ext}"
        p.write_bytes(data)
        return str(p)
    except Exception:
        return None


if __name__ == "__main__":
    # python ulm_app/composants.py : télécharge toutes les images d'un coup (Internet requis)
    for c in CATALOGUE:
        chemin = image_locale(c["id"])
        print(("OK       " if chemin else "ÉCHEC    ") + c["nom"])
