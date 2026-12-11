"""Calculs repris du notebook fourni : propulsion ULM biplace."""
import numpy as np

H = dict(
    g=9.81, rho=1.15, S=12.0, CD0=0.035, AR=7.5, e=0.80,
    eta_helice=0.75, eta_moteur=0.92, eta_generatrice=0.92,
    eta_batterie=0.95, eta_reducteur=0.97,
    masse_cellule=200, charge_utile=160,
    pm_thermique=0.8, pm_elec=3.0, pm_generatrice=2.5,
    bat_wh_kg=180, bat_utilisable=0.80, bat_c_max=4.0,
    conso_spec=0.30, altitude=600, taux_montee=2.5,
    reserve_min=20, secours_min=5, v_min=90, v_max=190,
)
H_DEFAUT = dict(H)

def rho_isa(altitude):
    """Masse volumique de l'air (atmosphère standard ISA, troposphère) à l'altitude donnée (m)."""
    return 1.225 * (1 - 2.25577e-5 * altitude) ** 4.2559

def appliquer_altitude():
    """Met à jour la masse volumique de l'air à partir de l'altitude de croisière."""
    H["rho"] = rho_isa(H["altitude"])

appliquer_altitude()

# Hypothèses : (clé, libellé, unité, min, max, pas, modifiable, groupe, commentaire)
HYP = [
 ("masse_cellule","Masse de la cellule","kg",120,350,5,True,"Avion","Structure, train, commandes, instruments (hors propulsion)"),
 ("charge_utile","Charge utile","kg",80,260,5,True,"Avion","Équipage, bagages"),
 ("altitude","Altitude de croisière","m",0,3000,100,True,"Avion","Fixe la masse volumique de l'air (ISA) et la durée de montée"),
 ("eta_helice","Rendement de l'hélice","-",0.60,0.88,0.01,True,"Rendements","Puissance utile ÷ puissance à l'arbre"),
 ("eta_moteur","Rendement du moteur électrique","-",0.85,0.97,0.01,True,"Rendements","Moteur et onduleur"),
 ("eta_generatrice","Rendement de la génératrice","-",0.85,0.97,0.01,True,"Rendements","Génératrice et redresseur (hybride série)"),
 ("eta_batterie","Rendement de la batterie","-",0.90,0.99,0.01,True,"Rendements","Pertes internes de décharge"),
 ("eta_reducteur","Rendement du réducteur / coupleur","-",0.93,0.99,0.01,True,"Rendements","Transmission mécanique"),
 ("pm_thermique","Puissance massique moteur thermique","kW/kg",0.5,1.5,0.05,True,"Densités","Rotax 912 : environ 1,0 kW/kg"),
 ("pm_elec","Puissance massique moteur électrique","kW/kg",1.5,6.0,0.1,True,"Densités","EMRAX 228 : environ 5 kW/kg"),
 ("pm_generatrice","Puissance massique génératrice","kW/kg",1.0,5.0,0.1,True,"Densités",""),
 ("bat_wh_kg","Énergie massique de la batterie","Wh/kg",100,300,5,True,"Batterie","Au niveau du pack"),
 ("bat_utilisable","Fraction d'énergie utilisable","-",0.60,0.95,0.01,True,"Batterie","Profondeur de décharge admise"),
 ("bat_c_max","Puissance maximale de décharge","kW/kWh",1.0,8.0,0.5,True,"Batterie","Taux C maximal du pack"),
 ("conso_spec","Consommation spécifique","kg/kWh",0.22,0.45,0.01,True,"Carburant","Masse de carburant par kWh d'énergie thermique"),
 ("reserve_min","Réserve de carburant","min",10,45,5,True,"Réserves","Réglementaire en croisière"),
 ("secours_min","Réserve de secours électrique (hybride)","min",2,15,1,True,"Réserves",""),
 ("S","Surface alaire","m²",None,None,None,False,"Aérodynamique","Fixe : géométrie de l'avion de référence"),
 ("CD0","Coefficient de traînée parasite","-",None,None,None,False,"Aérodynamique","Fixe"),
 ("AR","Allongement","-",None,None,None,False,"Aérodynamique","Fixe"),
 ("e","Facteur d'Oswald","-",None,None,None,False,"Aérodynamique","Fixe"),
 ("taux_montee","Vitesse verticale de montée","m/s",None,None,None,False,"Performances","Fixe"),
 ("g","Accélération de la pesanteur","m/s²",None,None,None,False,"Constantes","Fixe"),
]
TYPES = ["Thermique", "Électrique", "Hybride série",
         "Hybride parallèle", "Hybride série-parallèle"]

def puissance_arbre(m, v, vz=0.0):
    q = 0.5 * H["rho"] * v**2
    portance = m * H["g"]
    cl = portance / (q * H["S"])
    cd = H["CD0"] + cl**2 / (np.pi * H["AR"] * H["e"])
    trainee = q * H["S"] * cd
    return (trainee * v + portance * vz) / H["eta_helice"] / 1000

def mission(mtom, duree, distance):
    v = distance / (duree / 60) / 3.6
    t_mon = H["altitude"] / H["taux_montee"] / 60
    t_dec, t_des, dt = 1.0, 5.0, 0.1
    t = np.arange(0, duree, dt) + dt / 2
    p_cr = puissance_arbre(mtom, v)
    p_mon = puissance_arbre(mtom, 28, H["taux_montee"])
    p_dec = 1.15 * p_mon
    phase = np.select([t < t_dec, t < t_dec+t_mon, t < duree-t_des],
                      ["Décollage", "Montée", "Croisière"], "Descente")
    p = np.select([phase=="Décollage", phase=="Montée", phase=="Croisière"],
                  [p_dec, p_mon, p_cr], 0.35*p_cr)
    alt = np.interp(t, [0,t_dec,t_dec+t_mon,duree-t_des,duree],
                    [0,0,H["altitude"],H["altitude"],0])
    return dict(t=t,dt=dt,P=p,phase=phase,alt=alt,dist=distance*t/duree,
                P_cr=p_cr,P_dec=p_dec,P_mon=p_mon,P_des=0.35*p_cr,v_kmh=v*3.6)

def rendements(arch):
    elec = H["eta_batterie"] * H["eta_moteur"]
    serie = H["eta_generatrice"] * H["eta_moteur"]
    meca = H["eta_reducteur"]
    th = {"Thermique":1.0,"Électrique":1.0,"Hybride série":serie,
          "Hybride parallèle":meca,
          "Hybride série-parallèle":0.7*meca+0.3*serie}[arch]
    return th,elec

def dimensionner(arch,mtom,ms):
    eta_th,eta_el=rendements(arch)
    P,dt,P_cr,P_dec=ms["P"],ms["dt"],ms["P_cr"],ms["P_dec"]
    hybride=arch.startswith("Hybride")
    if arch=="Thermique": p_th_max=P_dec
    elif arch=="Électrique": p_th_max=0.0
    else: p_th_max=1.10*P_cr
    p_th=np.minimum(P,p_th_max)
    p_el=P-p_th
    moteur_th=p_th_max/eta_th
    moteur_el={"Thermique":0,"Électrique":P_dec,"Hybride série":P_dec,
               "Hybride parallèle":P_dec-p_th_max,
               "Hybride série-parallèle":max(P_dec-p_th_max,0.3*p_th_max)}[arch]
    generatrice={"Hybride série":moteur_th*H["eta_generatrice"],
                 "Hybride série-parallèle":0.3*moteur_th}.get(arch,0)
    coupleur={"Hybride parallèle":6,"Hybride série-parallèle":9}.get(arch,0)
    e_th=np.sum(p_th)*dt/60/eta_th
    carburant=H["conso_spec"]*(e_th+P_cr/eta_th*H["reserve_min"]/60) if moteur_th>0 else 0.0
    e_bat_mission=np.sum(p_el)*dt/60/eta_el
    cap=0.0
    if arch!="Thermique":
        marge_min=H["secours_min"] if hybride else H["reserve_min"]
        e_necessaire=e_bat_mission+P_cr/eta_el*marge_min/60
        p_max=p_el.max()/eta_el
        if hybride: p_max=max(p_max,P_cr/eta_el)
        cap=max(e_necessaire/H["bat_utilisable"],p_max/H["bat_c_max"])
    masses={"Cellule":H["masse_cellule"],"Charge utile":H["charge_utile"],
            "Moteur thermique":moteur_th/H["pm_thermique"],
            "Moteur électrique":moteur_el/H["pm_elec"],
            "Génératrice":generatrice/H["pm_generatrice"],"Coupleur":coupleur,
            "Carburant":carburant,"Batterie":cap*1000/H["bat_wh_kg"]}
    total=sum(masses.values())
    fuel=carburant-np.cumsum(p_th)*dt/60/eta_th*H["conso_spec"]
    soc=100*(1-np.cumsum(p_el)*dt/60/eta_el/cap) if cap>0 else np.zeros_like(P)
    return dict(arch=arch,masses=masses,total=total,marge=mtom-total,ok=total<=mtom,
                carburant=carburant,cap=cap,P_th=p_th,P_el=p_el,fuel=fuel,soc=soc,
                moteur_th=moteur_th,moteur_el=moteur_el,generatrice=generatrice,
                conso=H["conso_spec"]*e_th)


def detail_aero(m, v, vz=0.0):
    """Étapes intermédiaires du calcul de puissance (pour les afficher dans l'application)."""
    q = 0.5 * H["rho"] * v**2
    poids = m * H["g"]
    cl = poids / (q * H["S"])
    cd = H["CD0"] + cl**2 / (np.pi * H["AR"] * H["e"])
    trainee = q * H["S"] * cd
    return dict(v=v, poids=poids, q=q, cl=cl, cd=cd, finesse=cl/cd, trainee=trainee,
                P=(trainee * v + poids * vz) / H["eta_helice"] / 1000)


def detail_energie(arch, ms, r):
    """Étapes intermédiaires du calcul du carburant et de l'énergie électrique."""
    eta_th, eta_el = rendements(arch)
    dt = ms["dt"]; hybride = arch.startswith("Hybride")
    e_th = float(np.sum(r["P_th"]) * dt / 60 / eta_th)
    e_bat = float(np.sum(r["P_el"]) * dt / 60 / eta_el)
    marge = H["secours_min"] if hybride else H["reserve_min"]
    e_nec = e_bat + ms["P_cr"] / eta_el * marge / 60
    p_max = float(r["P_el"].max() / eta_el)
    if hybride: p_max = max(p_max, ms["P_cr"] / eta_el)
    return dict(eta_th=eta_th, eta_el=eta_el, e_th=e_th, e_bat=e_bat, marge_min=marge, e_nec=e_nec,
                cap_e=e_nec / H["bat_utilisable"], p_max=p_max, cap_p=p_max / H["bat_c_max"],
                p_th_max=float(r["P_th"].max()), p_el_max=float(r["P_el"].max()),
                reserve_kg=H["conso_spec"] * ms["P_cr"] / eta_th * H["reserve_min"] / 60 if eta_th else 0.0)
