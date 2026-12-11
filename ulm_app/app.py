import streamlit as st
import pandas as pd
import streamlit.components.v1 as components
from core import H, H_DEFAUT, HYP, appliquer_altitude, TYPES, mission, dimensionner, detail_aero, detail_energie, rendements
from charts import schema, html_animation, masses_chart
import composants as K
from export import classeur

st.set_page_config(page_title="ULM Hybrid Lab",page_icon="✈️",layout="wide",
                   initial_sidebar_state="expanded")
st.markdown("""
<style>
.block-container{padding-top:1.4rem;padding-bottom:2rem;max-width:1450px}
html, body, [class*="css"]{color:#1d2b3a}
.hero{padding:26px 32px;border-radius:14px;background:linear-gradient(115deg,#12263f,#1f6f78);margin-bottom:22px}
.hero h1{color:#ffffff !important;font-size:2.1rem;margin:0 0 6px 0;padding:0}
.hero p{color:#dfeaf0 !important;margin:0;font-size:1rem}
.kicker{letter-spacing:.13em;text-transform:uppercase;font-size:.72rem;font-weight:700;color:#9fd0cf !important}
h2,h3,h4{color:#12263f !important;font-weight:650}
/* cartes de mesures : fond clair, texte sombre, toujours lisibles */
div[data-testid="stMetric"]{background:#ffffff;border:1px solid #dde4ea;border-left:5px solid #1f6f78;
  padding:14px 16px;border-radius:10px;box-shadow:0 1px 3px rgba(18,38,63,.08)}
div[data-testid="stMetric"] label, div[data-testid="stMetricLabel"], div[data-testid="stMetricLabel"] *{
  color:#5b6b7b !important;font-weight:600;font-size:.85rem}
div[data-testid="stMetricValue"], div[data-testid="stMetricValue"] *{color:#12263f !important;font-weight:700}
button[data-baseweb="tab"]{font-weight:600}
.noimg{background:#eef2f6;border:1px dashed #b8c4d0;border-radius:10px;padding:34px 12px;text-align:center;color:#12263f;font-weight:600;margin-bottom:8px}
.noimg span{display:block;font-weight:400;font-size:.78rem;color:#5b6b7b;margin-top:4px}
section[data-testid="stSidebar"]{background:#f3f6f9;border-right:1px solid #dde4ea}
[class*="st-key-btn_"] button{padding:1px 10px !important;min-height:0 !important;font-size:.72rem !important;
  line-height:1.4 !important;border-radius:6px;margin-top:-6px}
[class*="st-key-btn_"] button p{font-size:.72rem !important}
.stButton>button[kind="primary"]{background:#1f6f78;border:0;color:#ffffff}
.stButton>button[kind="primary"]:hover{background:#17585f;color:#ffffff}
</style>
""",unsafe_allow_html=True)

st.markdown("""<div class="hero"><div class="kicker">Bureau d'étude · Avant-projet</div>
<h1>ULM Hybrid Lab</h1><p>Configuration, dimensionnement et simulation de cinq architectures de propulsion pour ULM biplace.</p></div>""",unsafe_allow_html=True)

with st.sidebar:
    st.markdown("## ✈️ Paramètres de mission")
    st.caption("Définissez les caractéristiques du vol.")
    architecture=st.selectbox("Architecture à étudier",TYPES,index=3)
    mtom=st.slider("Masse maximale au décollage (kg)",400,750,525,5)
    duree=st.slider("Durée de mission (min)",15,240,60,5)
    distance=st.slider("Distance prévue (km)",10,800,130,5)

vitesse=distance/duree*60
if not H["v_min"]<=vitesse<=H["v_max"]:
    st.error(f"La vitesse moyenne demandée est de {vitesse:.1f} km/h. Le modèle accepte de {H['v_min']} à {H['v_max']} km/h. Ajustez la distance ou la durée.")
    st.stop()

tabs=st.tabs(["1 · Vue d'ensemble","2 · Architecture et composants","3 · Simulation de vol"])

def reinit_hypotheses():
    for c in HYP:
        if c[6]: st.session_state["h_"+c[0]]=H_DEFAUT[c[0]]

with tabs[0]:
    zone_export=st.container()      # le bouton Excel est rempli plus bas, une fois les calculs faits
    st.subheader("Paramètres modifiables")
    ent={c[0]:c for c in HYP}
    def champ(cle):
        _,lib,u,mn,mx,pas,_,_,com=ent[cle]
        fl=isinstance(pas,float)
        if "h_"+cle not in st.session_state:
            st.session_state["h_"+cle]=type(pas)(H_DEFAUT[cle])
        return st.number_input(f"{lib} ({u})" if u!="-" else lib,min_value=mn,max_value=mx,
                               step=pas,key="h_"+cle,help=com or None,
                               format="%.2f" if fl else "%d")
    c1,c2,c3=st.columns(3)
    with c1: H["masse_cellule"]=champ("masse_cellule")
    with c2: H["charge_utile"]=champ("charge_utile")
    with c3: H["altitude"]=champ("altitude")
    with st.expander("Hypothèses du modèle : rendements, densités, batterie, carburant"):
        groupes=[]
        for c in HYP:
            if c[6] and c[7] not in groupes and c[7]!="Avion": groupes.append(c[7])
        cols=st.columns(len(groupes))
        for col,g in zip(cols,groupes):
            with col:
                st.markdown(f"**{g}**")
                for c in HYP:
                    if c[6] and c[7]==g: H[c[0]]=champ(c[0])
        st.markdown("**Éléments fixes**")
        fixes=[f"{c[1]} : {H[c[0]]:g} {c[2] if c[2]!='-' else ''}".strip() for c in HYP if not c[6]]
        st.write(" · ".join(fixes))
        st.button("Rétablir les valeurs par défaut",on_click=reinit_hypotheses)
    appliquer_altitude()
    st.caption(f"Masse volumique de l'air à {H['altitude']} m (atmosphère standard) : {H['rho']:.3f} kg/m³.")

t_mon_min=H["altitude"]/H["taux_montee"]/60
if 1.0+t_mon_min>=duree-5.0:
    st.error(f"À {H['altitude']} m, la montée dure {t_mon_min:.1f} min : elle ne tient pas dans une mission de {duree} min. "
             "Réduisez l'altitude ou allongez la durée.")
    st.stop()

ms=mission(mtom,duree,distance)
r=dimensionner(architecture,mtom,ms)

@st.cache_data(show_spinner=False, ttl=3600)
def image_composant(comp_id):
    """Image du composant : fichier local ou téléchargement depuis Internet (None si impossible)."""
    return K.image_locale(comp_id)

def carte_composant(x, chemin):
    """Fiche d'un composant réel : photo, nom, référence, courte description et lien officiel."""
    c=x["c"]
    if chemin: st.image(chemin,width=330)
    st.markdown(f"**{c['nom']}**")
    st.write(f"Référence : **{c['reference']}** · Fabricant : {c['fabricant']}")
    fr=lambda v:f"{v:.1f}".replace(".",",")
    if c.get("capacite_kwh"):
        st.markdown(f"**Capacité : {fr(c['capacite_kwh'])} kWh** · **Masse : {fr(c['masse_kg'])} kg**")
    else:
        st.markdown(f"**Puissance : {fr(c['puissance_kw'])} kW** · **Masse : {fr(c['masse_kg'])} kg**")
    st.caption(c["detail"])
    if x["n"]>1:
        st.caption(f"À installer : {x['n']} modules, soit {x['valeur']:.0f} kWh et {x['masse']:.0f} kg.")
    st.markdown(f"🔗 [{c['lien_nom']}]({c['lien']})")

def etapes_aero(d,vz):
    st.write(f"Pression dynamique : q = ½ × {H['rho']} × {d['v']:.1f}² = **{d['q']:.0f} Pa**")
    st.write(f"Coefficient de portance : CL = {d['poids']:.0f} ÷ ({d['q']:.0f} × {H['S']}) = **{d['cl']:.3f}**")
    st.write(f"Coefficient de traînée : CD = {H['CD0']} + {d['cl']:.3f}² ÷ (π × {H['AR']} × {H['e']}) = **{d['cd']:.4f}**")
    st.write(f"Traînée : D = {d['q']:.0f} × {H['S']} × {d['cd']:.4f} = **{d['trainee']:.0f} N** (finesse {d['finesse']:.1f})")
    st.write(f"Puissance à l'hélice : P = ({d['trainee']:.0f} × {d['v']:.1f} + {d['poids']:.0f} × {vz}) ÷ {H['eta_helice']} ÷ 1000 = **{d['P']:.1f} kW**")

def afficher_detail(cle):
    en=detail_energie(architecture,ms,r)
    if cle=="vitesse":
        st.write("Formule : vitesse = distance ÷ durée")
        st.write(f"{distance} km ÷ ({duree} min ÷ 60) = **{vitesse:.1f} km/h**")
        st.write(f"Les formules de vol utilisent des m/s : {vitesse:.1f} ÷ 3,6 = **{vitesse/3.6:.1f} m/s**.")
        st.caption(f"Le modèle accepte des vitesses moyennes de {H['v_min']} à {H['v_max']} km/h.")
    elif cle=="masse":
        calc={"Cellule":"donnée","Charge utile":"donnée (2 personnes)",
              "Moteur thermique":f"{r['moteur_th']:.1f} kW ÷ {H['pm_thermique']} kW/kg",
              "Moteur électrique":f"{r['moteur_el']:.1f} kW ÷ {H['pm_elec']} kW/kg",
              "Génératrice":f"{r['generatrice']:.1f} kW ÷ {H['pm_generatrice']} kW/kg",
              "Coupleur":"valeur forfaitaire",
              "Carburant":f"{H['conso_spec']} kg/kWh × (énergie thermique + réserve {H['reserve_min']} min)",
              "Batterie":f"{r['cap']:.2f} kWh × 1000 ÷ {H['bat_wh_kg']} Wh/kg"}
        lignes=[{"Composant":k,"Calcul":calc[k],"Masse (kg)":round(v,1)} for k,v in r["masses"].items() if v>0]
        lignes.append({"Composant":"TOTAL","Calcul":"somme des masses","Masse (kg)":round(r["total"],1)})
        st.dataframe(pd.DataFrame(lignes),hide_index=True,use_container_width=True)
    elif cle=="marge":
        st.write(f"Marge = masse maximale − masse estimée = {mtom} − {r['total']:.1f} = **{r['marge']:.1f} kg**")
        st.caption("Une marge positive signifie que l'architecture respecte la masse maximale.")
    elif cle=="p_dec":
        st.write(f"P décollage = 1,15 × P montée = 1,15 × {ms['P_mon']:.1f} = **{ms['P_dec']:.1f} kW**")
        st.caption("Le facteur 1,15 est une hypothèse de réserve de puissance au décollage.")
    elif cle=="p_mon":
        st.write(f"Montée à 28 m/s avec une vitesse verticale de {H['taux_montee']} m/s ; poids = {mtom} × {H['g']} = {mtom*H['g']:.0f} N.")
        etapes_aero(detail_aero(mtom,28,H["taux_montee"]),H["taux_montee"])
    elif cle=="p_cr":
        st.write(f"Croisière à {vitesse/3.6:.1f} m/s ; poids = {mtom} × {H['g']} = {mtom*H['g']:.0f} N.")
        etapes_aero(detail_aero(mtom,vitesse/3.6),0)
    elif cle=="carb":
        if r["moteur_th"]==0:
            st.write("Cette architecture n'a pas de moteur thermique : aucun carburant.")
        else:
            st.write(f"Puissance thermique maximale : **{en['p_th_max']:.1f} kW** "
                     "(thermique pur : couvre le décollage ; hybride : 110 % de la puissance de croisière).")
            st.write(f"Énergie thermique : E = Σ P thermique × Δt ÷ η = **{en['e_th']:.2f} kWh**, avec η = {en['eta_th']:.3f} (hélice liée au moteur thermique).")
            st.write(f"Carburant consommé = {H['conso_spec']} kg/kWh × {en['e_th']:.2f} kWh = **{r['conso']:.1f} kg**")
            st.caption(f"Le réservoir contient aussi une réserve de {H['reserve_min']} min de croisière ({en['reserve_kg']:.1f} kg) : {r['carburant']:.1f} kg au total.")
    elif cle=="elec":
        if r["cap"]==0:
            st.write("Cette architecture n'a pas de batterie : aucune énergie électrique consommée.")
        else:
            st.write(f"Rendement batterie → hélice : η = {H['eta_batterie']} × {H['eta_moteur']} = **{en['eta_el']:.3f}**")
            st.write(f"Énergie tirée de la batterie : E = Σ P batterie × Δt ÷ η = **{en['e_bat']:.2f} kWh**")
            st.write(f"Capacité installée, critère d'énergie : ({en['e_bat']:.2f} + marge de {en['marge_min']} min) ÷ {H['bat_utilisable']} = {en['cap_e']:.2f} kWh")
            st.write(f"Capacité installée, critère de puissance : {en['p_max']:.1f} kW ÷ {H['bat_c_max']} kW/kWh = {en['cap_p']:.2f} kWh")
            st.caption(f"On retient la plus grande valeur : {r['cap']:.2f} kWh.")

with tabs[0]:
    st.subheader("Résultat de l'étude")
    st.caption(f"Mission : {distance} km en {duree} min · masse maximale {mtom} kg · architecture « {architecture} »")
    e_bat=r["cap"]*(1-r["soc"][-1]/100) if r["cap"]>0 else 0.0
    grandeurs=[
        ("vitesse","Vitesse moyenne",f"{vitesse:.1f} km/h"),
        ("masse","Masse estimée",f"{r['total']:.1f} kg"),
        ("marge","Marge de masse",f"{r['marge']:.1f} kg"),
        ("p_dec","Puissance au décollage",f"{ms['P_dec']:.1f} kW"),
        ("p_mon","Puissance en montée",f"{ms['P_mon']:.1f} kW"),
        ("p_cr","Puissance en croisière",f"{ms['P_cr']:.1f} kW"),
        ("carb","Carburant consommé",f"{r['conso']:.1f} kg"),
        ("elec","Énergie électrique consommée",f"{e_bat:.2f} kWh" if r["cap"] else "—")]
    avec_fenetre=hasattr(st,"dialog")
    if "detail" not in st.session_state: st.session_state.detail=None
    def ouvrir_detail(cle,titre):
        """Fenêtre flottante au centre de l'écran (sans défilement) ; sinon, détail juste sous la ligne cliquée."""
        if avec_fenetre:
            @st.dialog(f"Détail du calcul : {titre}",width="large")
            def fenetre():
                afficher_detail(cle)
            fenetre()
        else:
            st.session_state.detail=None if st.session_state.detail==cle else cle
    for debut in range(0,len(grandeurs),3):
        ligne=grandeurs[debut:debut+3]
        cols=st.columns(3)
        for col,(cle,titre,valeur) in zip(cols,ligne):
            with col:
                st.metric(titre,valeur)
                if st.button("Détail du calcul",key=f"btn_{cle}"):
                    ouvrir_detail(cle,titre)
        if not avec_fenetre:
            for cle,titre,_ in ligne:
                if st.session_state.detail==cle:
                    with st.container(border=True):
                        st.markdown(f"#### Détail du calcul : {titre}")
                        afficher_detail(cle)
    if r["ok"]:
        st.success(f"Le modèle indique que l'architecture « {architecture} » respecte la masse maximale.")
    else:
        st.error(f"Le modèle indique un dépassement de masse de {-r['marge']:.1f} kg. Cette architecture n'est pas faisable avec les hypothèses actuelles.")
    with zone_export:
        prop_xl=K.proposer(r,mtom)
        st.download_button("📊 Télécharger les données (Excel)",
            data=classeur(architecture,mtom,duree,distance,vitesse,ms,r,prop_xl,H["rho"]),
            file_name="ULM_donnees_"+architecture.lower().replace(" ","_").replace("é","e").replace("è","e").replace("-","_")+".xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",type="primary")
    st.markdown("#### Répartition des masses")
    st.plotly_chart(masses_chart(r["masses"]),use_container_width=True)
with tabs[1]:
    st.subheader(f"Architecture de propulsion : {architecture}")
    st.caption("Les liaisons colorées représentent les chemins énergétiques prévus par le modèle.")
    st.plotly_chart(schema(architecture,r["P_th"].max(),r["P_el"].max()),use_container_width=True)
    descriptions={
    "Thermique":"Le carburant alimente le moteur thermique, qui entraîne directement l'hélice.",
    "Électrique":"La batterie alimente le moteur électrique, qui entraîne l'hélice.",
    "Hybride série":"Le moteur thermique entraîne une génératrice. L'énergie électrique alimente le moteur électrique ; la batterie peut aussi contribuer.",
    "Hybride parallèle":"Le moteur thermique et le moteur électrique transmettent leur puissance au système mécanique de couplage qui entraîne l'hélice.",
    "Hybride série-parallèle":"Le système combine une voie mécanique et une voie électrique, avec une génératrice, une batterie et un moteur électrique."}
    st.info(descriptions[architecture])
    st.divider()
    st.markdown("### Composants réels proposés")
    st.caption("Composants du catalogue qui satisfont l'exigence du dimensionnement.")
    prop=K.proposer(r,mtom)
    for role,f in prop["familles"].items():
        e=f["exigence"]
        st.markdown(f"#### {K.TITRES[role]}")
        st.write(f"Exigence du modèle : {e['libelle']} ≥ **{e['valeur']:.1f} {e['unite']}**")
        ordre=sorted([x for x in f["valides"] if x["c"].get("reference")],
                     key=lambda x:(x["c"].get("en_production") is False,x["masse"]))
        avec,sans=[],[]
        for x in ordre:
            chemin=image_composant(x["c"]["id"])
            (avec if chemin else sans).append((x,chemin))
        affiches=(avec+sans)[:2]          # d'abord ceux qui ont une photo, sinon fiche sans photo
        if not affiches:
            continue                        # ni photo ni référence : composant ignoré
        cols=st.columns(2)
        for col,(x,chemin) in zip(cols,affiches):
            with col: carte_composant(x,chemin)
with tabs[2]:
    st.subheader("Simulation de la mission")
    st.write("La simulation démarre dès que vous cliquez sur le bouton de lancement. "
             "Dans le schéma de l'architecture, un point **vert** est un composant en marche et un point **rouge** un composant à l'arrêt.")
    st.markdown("**Mission configurée :** "
                f"{distance} km · {duree} min · {mtom} kg · {architecture}")

    if "mission_lancee" not in st.session_state:
        st.session_state.mission_lancee = False
        st.session_state.lancement = 0

    vit=st.select_slider("Vitesse de la simulation",options=[0.5,1,2,4],value=1,format_func=lambda v:f"x{v}")
    col_start, col_reset = st.columns(2)
    with col_start:
        if st.button("🚀 Lancer la mission", type="primary", use_container_width=True):
            st.session_state.mission_lancee = True
            st.session_state.lancement += 1      # chaque clic relance l'animation depuis le décollage
    with col_reset:
        if st.button("↻ Réinitialiser", use_container_width=True):
            st.session_state.mission_lancee = False

    if st.session_state.mission_lancee:
        phase_order = ["Décollage", "Montée", "Croisière", "Descente"]
        phase_cols = st.columns(4)
        for col, phase in zip(phase_cols, phase_order):
            duree_phase = float((ms["phase"] == phase).sum() * ms["dt"])
            col.metric(phase, f"{duree_phase:.1f} min")
        if not r["ok"]:
            st.warning("Cette architecture dépasse la masse maximale : la simulation est théorique.")
        page_html = html_animation(r, ms, vit, st.session_state.lancement)
        # l'animation démarre automatiquement dès son affichage
        components.html(page_html, height=760, scrolling=False)
        nom_fichier = "simulation_ULM_" + architecture.lower().replace(" ","_").replace("é","e").replace("è","e").replace("-","_") + ".html"
        st.download_button("⬇ Télécharger la simulation (fichier HTML interactif)", data=page_html.encode("utf-8"),
                           file_name=nom_fichier, mime="text/html")
        st.caption("Le fichier s'ouvre dans n'importe quel navigateur, sans Internet : l'animation se lance seule, "
                   "avec les boutons Relancer, Pause et Reprendre.")
    else:
        st.info("Cliquez sur « Lancer la mission » : l'avion décolle et la simulation se déroule toute seule.")
st.divider()
st.caption("ULM Hybrid Lab · Modèle simplifié d'avant-projet issu du notebook fourni. Les résultats sont indicatifs et ne constituent pas une validation ou certification aéronautique.")
