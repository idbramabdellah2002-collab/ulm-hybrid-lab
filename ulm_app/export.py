"""Export Excel de la vue d'ensemble : classeur structuré (synthèse, calculs, masses, hypothèses, mission, composants)."""
import io
from datetime import datetime
import numpy as np
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from composants import TITRES
from core import H, H_DEFAUT, HYP, detail_aero, detail_energie

BLEU = "12263F"; TEAL = "1F6F78"; GRIS = "EEF2F6"
F_TITRE = Font(name="Calibri", size=16, bold=True, color=BLEU)
F_ENT = Font(name="Calibri", bold=True, color="FFFFFF")
FOND_ENT = PatternFill("solid", fgColor=TEAL)
FOND_SEC = PatternFill("solid", fgColor=GRIS)
FIN = Side(style="thin", color="C9D3DC")
BORD = Border(left=FIN, right=FIN, top=FIN, bottom=FIN)

def _entete(ws, ligne, titres):
    for j, t in enumerate(titres, 1):
        c = ws.cell(ligne, j, t); c.font = F_ENT; c.fill = FOND_ENT
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True); c.border = BORD

def _corps(ws, l0, l1, c1, wrap_cols=()):
    for i in range(l0, l1 + 1):
        for j in range(1, c1 + 1):
            c = ws.cell(i, j); c.border = BORD
            c.alignment = Alignment(vertical="top", wrap_text=(j in wrap_cols))

def _largeurs(ws, larg):
    for j, w in enumerate(larg, 1):
        ws.column_dimensions[get_column_letter(j)].width = w

def _titre(ws, texte, sous=None):
    ws["A1"] = texte; ws["A1"].font = F_TITRE
    if sous: ws["A2"] = sous; ws["A2"].font = Font(italic=True, color="5B6B7B")

def lignes_calcul(arch, mtom, vitesse, duree, distance, ms, r):
    """Pour chaque grandeur : (grandeur, formule, application numérique, résultat, unité)."""
    en = detail_energie(arch, ms, r)
    dm = detail_aero(mtom, 28, H["taux_montee"]); dc = detail_aero(mtom, vitesse / 3.6)
    e_bat = r["cap"] * (1 - r["soc"][-1] / 100) if r["cap"] > 0 else 0.0
    L = [
     ("Vitesse moyenne", "distance ÷ durée", f"{distance} km ÷ ({duree} min ÷ 60)", vitesse, "km/h"),
     ("Masse estimée", "somme des masses des composants", "voir feuille « Masses »", r["total"], "kg"),
     ("Marge de masse", "masse maximale − masse estimée", f"{mtom} − {r['total']:.1f}", r["marge"], "kg"),
     ("Puissance au décollage", "1,15 × puissance de montée", f"1,15 × {ms['P_mon']:.1f}", ms["P_dec"], "kW"),
     ("Puissance en montée", "(D × V + m·g·Vz) ÷ η hélice",
      f"V = 28 m/s, Vz = {H['taux_montee']} m/s, q = {dm['q']:.0f} Pa, CL = {dm['cl']:.3f}, CD = {dm['cd']:.4f}, D = {dm['trainee']:.0f} N",
      ms["P_mon"], "kW"),
     ("Puissance en croisière", "(D × V) ÷ η hélice",
      f"V = {vitesse/3.6:.1f} m/s, q = {dc['q']:.0f} Pa, CL = {dc['cl']:.3f}, CD = {dc['cd']:.4f}, D = {dc['trainee']:.0f} N, finesse = {dc['finesse']:.1f}",
      ms["P_cr"], "kW"),
     ("Carburant consommé", "consommation spécifique × énergie thermique",
      f"{H['conso_spec']} kg/kWh × {en['e_th']:.2f} kWh (η = {en['eta_th']:.3f})", r["conso"], "kg"),
     ("Carburant embarqué (avec réserve)", "carburant consommé + réserve",
      f"{r['conso']:.1f} kg + {en['reserve_kg']:.1f} kg ({H['reserve_min']} min)", r["carburant"], "kg"),
     ("Énergie électrique consommée", "énergie tirée de la batterie en mission",
      f"Σ P batterie × Δt ÷ η, η = {en['eta_el']:.3f}", e_bat, "kWh"),
     ("Capacité batterie installée", "max(critère énergie, critère puissance)",
      f"énergie : {en['cap_e']:.2f} kWh ; puissance : {en['cap_p']:.2f} kWh", r["cap"], "kWh"),
    ]
    return L

def classeur(arch, mtom, duree, distance, vitesse, ms, r, prop, rho):
    wb = Workbook()
    e_bat = r["cap"] * (1 - r["soc"][-1] / 100) if r["cap"] > 0 else 0.0
    # ---------- Synthèse
    ws = wb.active; ws.title = "Synthèse"
    _titre(ws, "ULM Hybrid Lab — Vue d'ensemble", f"Export du {datetime.now():%d/%m/%Y %H:%M}")
    ws["A4"] = "Données de la mission"; ws["A4"].font = Font(bold=True, color=BLEU, size=12)
    mission_l = [("Architecture", arch, ""), ("Masse maximale au décollage", mtom, "kg"),
                 ("Durée de mission", duree, "min"), ("Distance", distance, "km"),
                 ("Altitude de croisière", H["altitude"], "m"), ("Masse volumique de l'air (ISA)", round(rho, 4), "kg/m³"),
                 ("Masse de la cellule", H["masse_cellule"], "kg"), ("Charge utile", H["charge_utile"], "kg")]
    _entete(ws, 5, ["Donnée", "Valeur", "Unité"])
    for i, row in enumerate(mission_l, 6):
        for j, v in enumerate(row, 1): ws.cell(i, j, v)
    _corps(ws, 6, 5 + len(mission_l), 3)
    d0 = 7 + len(mission_l)
    ws.cell(d0, 1, "Résultats").font = Font(bold=True, color=BLEU, size=12)
    _entete(ws, d0 + 1, ["Grandeur", "Valeur", "Unité"])
    res = [("Vitesse moyenne", vitesse, "km/h"), ("Masse estimée", r["total"], "kg"),
           ("Marge de masse", r["marge"], "kg"), ("Puissance au décollage", ms["P_dec"], "kW"),
           ("Puissance en montée", ms["P_mon"], "kW"), ("Puissance en croisière", ms["P_cr"], "kW"),
           ("Carburant consommé", r["conso"], "kg"), ("Énergie électrique consommée", e_bat, "kWh"),
           ("Verdict", "Masse maximale respectée" if r["ok"] else "Dépassement de masse", "")]
    for i, (a, b, c) in enumerate(res, d0 + 2):
        ws.cell(i, 1, a); cell = ws.cell(i, 2, round(b, 3) if isinstance(b, (float, np.floating)) else b); ws.cell(i, 3, c)
        if isinstance(b, (float, np.floating)): cell.number_format = "0.00"
    _corps(ws, d0 + 2, d0 + 1 + len(res), 3)
    _largeurs(ws, [38, 34, 12])
    # ---------- Calculs
    ws = wb.create_sheet("Détails des calculs")
    _titre(ws, "Détails des calculs", "Formule, application numérique et résultat de chaque grandeur")
    _entete(ws, 4, ["Grandeur", "Formule", "Application numérique", "Résultat", "Unité"])
    L = lignes_calcul(arch, mtom, vitesse, duree, distance, ms, r)
    for i, (a, f, n, v, u) in enumerate(L, 5):
        ws.cell(i, 1, a); ws.cell(i, 2, f); ws.cell(i, 3, n)
        c = ws.cell(i, 4, round(float(v), 3)); c.number_format = "0.00"; ws.cell(i, 5, u)
    _corps(ws, 5, 4 + len(L), 5, wrap_cols=(2, 3))
    _largeurs(ws, [32, 40, 70, 12, 8])
    # ---------- Masses
    ws = wb.create_sheet("Masses")
    _titre(ws, "Répartition des masses", "Total, marge et pourcentages calculés par formules Excel")
    _entete(ws, 4, ["Composant", "Masse (kg)", "Part (%)"])
    items = [(k, v) for k, v in r["masses"].items() if v > 0]
    n = len(items); l1 = 4 + n
    for i, (k, v) in enumerate(items, 5):
        ws.cell(i, 1, k); ws.cell(i, 2, round(float(v), 2)).number_format = "0.0"
        ws.cell(i, 3, f"=B{i}/$B${l1+1}").number_format = "0.0%"
    ws.cell(l1 + 1, 1, "TOTAL"); ws.cell(l1 + 1, 2, f"=SUM(B5:B{l1})").number_format = "0.0"
    ws.cell(l1 + 1, 3, f"=SUM(C5:C{l1})").number_format = "0.0%"
    ws.cell(l1 + 2, 1, "Masse maximale"); ws.cell(l1 + 2, 2, mtom)
    ws.cell(l1 + 3, 1, "Marge de masse"); ws.cell(l1 + 3, 2, f"=B{l1+2}-B{l1+1}").number_format = "0.0"
    _corps(ws, 5, l1 + 3, 3)
    for j in (1, 2, 3): ws.cell(l1 + 1, j).font = Font(bold=True)
    ch = BarChart(); ch.type = "bar"; ch.title = "Répartition des masses (kg)"; ch.legend = None
    ch.add_data(Reference(ws, min_col=2, min_row=4, max_row=l1), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=1, min_row=5, max_row=l1)); ch.height = 8; ch.width = 16
    ws.add_chart(ch, "E4"); _largeurs(ws, [24, 14, 12])
    # ---------- Hypothèses
    ws = wb.create_sheet("Hypothèses")
    _titre(ws, "Hypothèses du modèle", "Valeurs utilisées dans les calculs ; modifiables = réglables dans l'application")
    _entete(ws, 4, ["Groupe", "Paramètre", "Valeur utilisée", "Valeur par défaut", "Unité", "Statut", "Commentaire"])
    for i, (k, lib, u, mn, mx, pas, mod, grp, com) in enumerate(HYP, 5):
        vals = [grp, lib, H[k], H_DEFAUT[k], u, "Modifiable" if mod else "Fixe", com]
        for j, v in enumerate(vals, 1):
            c = ws.cell(i, j, round(v, 4) if isinstance(v, float) else v)
        if mod and H[k] != H_DEFAUT[k]: ws.cell(i, 3).font = Font(bold=True, color="B45309")
    _corps(ws, 5, 4 + len(HYP), 7, wrap_cols=(7,)); _largeurs(ws, [16, 40, 16, 16, 9, 12, 52])
    # ---------- Mission
    ws = wb.create_sheet("Mission")
    _titre(ws, "Profil de mission", "Pas de temps de 0,1 min")
    _entete(ws, 4, ["Temps (min)", "Phase", "Altitude (m)", "Distance (km)", "Puissance hélice (kW)",
                    "Puissance thermique (kW)", "Puissance électrique (kW)", "Carburant restant (kg)", "Charge batterie (%)"])
    pas = 5
    for k in range(0, len(ms["t"]), pas):
        i = 5 + k // pas
        vals = [ms["t"][k], ms["phase"][k], ms["alt"][k], ms["dist"][k], ms["P"][k],
                r["P_th"][k], r["P_el"][k], r["fuel"][k], r["soc"][k] if r["cap"] > 0 else None]
        for j, v in enumerate(vals, 1):
            ws.cell(i, j, round(float(v), 2) if isinstance(v, (float, np.floating)) else (str(v) if v is not None else None))
    fin = 4 + (len(ms["t"]) + pas - 1) // pas
    _corps(ws, 5, fin, 9); _largeurs(ws, [12, 14, 13, 14, 18, 20, 20, 18, 16])
    lc = LineChart(); lc.title = "Puissances au cours de la mission (kW)"; lc.height = 8; lc.width = 18
    lc.add_data(Reference(ws, min_col=5, max_col=7, min_row=4, max_row=fin), titles_from_data=True)
    lc.set_categories(Reference(ws, min_col=1, min_row=5, max_row=fin)); ws.add_chart(lc, "K4")
    ws.freeze_panes = "A5"
    # ---------- Composants
    ws = wb.create_sheet("Composants réels")
    _titre(ws, "Composants réels proposés", "Famille, exigence du modèle et composants du catalogue qui la satisfont")
    _entete(ws, 4, ["Famille", "Exigence du modèle", "Composant", "Référence", "Fabricant", "Caractéristiques", "Lien"])
    i = 5
    for role, f in prop["familles"].items():
        e = f["exigence"]
        for x in f["valides"]:
            c = x["c"]
            vals = [TITRES[role], f"{e['libelle']} ≥ {e['valeur']:.1f} {e['unite']}", c["nom"], c["reference"], c["fabricant"], c["detail"], c["lien"]]
            for j, v in enumerate(vals, 1): ws.cell(i, j, v)
            ws.cell(i, 7).hyperlink = c["lien"]; ws.cell(i, 7).font = Font(color="0563C1", underline="single")
            i += 1
    _corps(ws, 5, i - 1, 7, wrap_cols=(2, 6, 7)); _largeurs(ws, [18, 32, 30, 22, 20, 50, 48])
    buf = io.BytesIO(); wb.save(buf); return buf.getvalue()
