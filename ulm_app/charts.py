import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

COL_ON="#2e9e5b"; COL_OFF="#d64545"; COL_TH="#e58b2a"; COL_EL="#168a83"; COL_DARK="#263445"; COL_MUTED="#cbd2d9"
POS={"Réservoir":(0,2),"Moteur thermique":(1.4,2),"Génératrice":(2.8,1.1),
     "Batterie":(2.8,0),"Moteur électrique":(4.1,1.1),"Coupleur":(4.8,2),"Hélice":(6.2,2)}
LINKS={
"Thermique":[("Réservoir","Moteur thermique","th"),("Moteur thermique","Hélice","th")],
"Électrique":[("Batterie","Moteur électrique","el"),("Moteur électrique","Hélice","el")],
"Hybride série":[("Réservoir","Moteur thermique","th"),("Moteur thermique","Génératrice","th"),
("Génératrice","Moteur électrique","th"),("Batterie","Moteur électrique","el"),("Moteur électrique","Hélice","all")],
"Hybride parallèle":[("Réservoir","Moteur thermique","th"),("Moteur thermique","Coupleur","th"),
("Batterie","Moteur électrique","el"),("Moteur électrique","Coupleur","el"),("Coupleur","Hélice","all")],
"Hybride série-parallèle":[("Réservoir","Moteur thermique","th"),("Moteur thermique","Coupleur","th"),
("Moteur thermique","Génératrice","th"),("Génératrice","Moteur électrique","th"),
("Batterie","Moteur électrique","el"),("Moteur électrique","Coupleur","all"),("Coupleur","Hélice","all")]}

def schema(arch, pth=1, pel=1):
    fig=go.Figure()
    actifs={"th":pth>0.01,"el":pel>0.01,"all":pth+pel>0.01}
    for a,b,k in LINKS[arch]:
        x1,y1=POS[a]; x2,y2=POS[b]
        on=actifs[k]; color=COL_TH if k=="th" else COL_EL if k=="el" else COL_DARK
        fig.add_trace(go.Scatter(x=[x1,x2],y=[y1,y2],mode="lines",
            line=dict(color=color if on else COL_MUTED,width=5 if on else 2),
            hoverinfo="skip",showlegend=False))
    used=set()
    for a,b,_ in LINKS[arch]: used.update((a,b))
    for name in used:
        x,y=POS[name]
        fig.add_trace(go.Scatter(x=[x],y=[y],mode="markers+text",text=[name],
            textposition="bottom center",marker=dict(size=26,color="#f4c76b",
            line=dict(color=COL_DARK,width=1.5)),showlegend=False,hoverinfo="skip"))
    fig.update_layout(height=340,margin=dict(l=10,r=10,t=10,b=40),
        xaxis=dict(visible=False,range=[-.6,6.8]),yaxis=dict(visible=False,range=[-.7,2.7]),
        plot_bgcolor="white",template="plotly_white")
    return fig

def masses_chart(masses):
    """Répartition des masses en barres horizontales, lisible sur fond clair."""
    items=sorted(((k,v) for k,v in masses.items() if v>0),key=lambda x:x[1])
    fig=go.Figure(go.Bar(y=[k for k,_ in items],x=[v for _,v in items],orientation="h",
        marker_color="#1f6f78",text=[f"{v:.0f} kg" for _,v in items],textposition="outside",cliponaxis=False))
    fig.update_layout(template="plotly_white",height=330,margin=dict(l=10,r=50,t=10,b=30),
        xaxis_title="Masse (kg)",showlegend=False)
    return fig

def dashboard(r,ms):
    t=ms["t"]
    fig=make_subplots(rows=2,cols=2,subplot_titles=("Profil d'altitude","Puissance demandée",
        "Carburant restant","État de charge de la batterie"))
    fig.add_trace(go.Scatter(x=t,y=ms["alt"],name="Altitude",line=dict(color=COL_DARK)),1,1)
    fig.add_trace(go.Scatter(x=t,y=r["P_th"],name="Part thermique",stackgroup="p",line=dict(color=COL_TH)),1,2)
    fig.add_trace(go.Scatter(x=t,y=r["P_el"],name="Part batterie",stackgroup="p",line=dict(color=COL_EL)),1,2)
    fig.add_trace(go.Scatter(x=t,y=r["fuel"],name="Carburant",line=dict(color=COL_TH)),2,1)
    fig.add_trace(go.Scatter(x=t,y=r["soc"],name="Batterie",line=dict(color=COL_EL)),2,2)
    fig.update_xaxes(title_text="Temps (min)")
    fig.update_layout(height=620,margin=dict(t=60,b=20),legend_orientation="h",template="plotly_white")
    return fig

def animation_mission(r,ms,vitesse=1.0):
    """Figure animée : l'avion suit le profil de vol, les jauges et l'architecture se mettent à jour."""
    t=ms["t"]; n=len(t); P=ms["P"]
    ks=sorted(set(range(0,n,max(n//120,1)))|{n-1})
    pth=r["P_th"]; pel=r["P_el"]
    pct_fuel=100*r["fuel"]/r["carburant"] if r["carburant"]>0 else np.zeros(n)
    pct_bat=r["soc"] if r["cap"]>0 else np.zeros(n)
    liens=LINKS[r["arch"]]
    used=[]
    for a,b,_ in liens:
        for x in (a,b):
            if x not in used: used.append(x)

    def titre(k):
        return (f"t = {t[k]:.0f} min · {ms['phase'][k]} · {ms['dist'][k]:.0f} km · "
                f"puissance à l'hélice {P[k]:.1f} kW")

    def mobiles(k):
        """Éléments qui changent à l'instant k (ordre = traces animées)."""
        th,el=pth[k]>0.01,pel[k]>0.01
        actif={"th":th,"el":el,"all":th or el}
        out=[
            go.Scatter(x=t[:k+1],y=ms["alt"][:k+1],mode="lines",line=dict(color=COL_DARK,width=4),showlegend=False),
            go.Scatter(x=[t[k]],y=[ms["alt"][k]],mode="markers+text",text=["✈"],textposition="top center",
                       textfont=dict(size=26),marker=dict(size=10,color=COL_DARK),showlegend=False),
            go.Scatter(x=[t[k]]*3,y=[pth[k],pel[k],P[k]],mode="markers",
                       marker=dict(size=11,color=[COL_TH,COL_EL,COL_DARK]),showlegend=False),
            go.Bar(y=["Batterie","Carburant"],x=[pct_bat[k],pct_fuel[k]],orientation="h",
                   marker_color=[COL_EL,COL_TH],showlegend=False,textposition="inside",
                   text=[f"{pct_bat[k]:.0f} %" if r["cap"]>0 else "sans batterie",
                         f"{pct_fuel[k]:.0f} % · {r['fuel'][k]:.1f} kg" if r["carburant"]>0 else "sans carburant"]),
        ]
        marche=set()                       # composants traversés par un flux actif
        for a,b,kind in liens:
            on=actif[kind]
            if on: marche.update((a,b))
            color=COL_TH if kind=="th" else COL_EL if kind=="el" else COL_DARK
            x1,y1=POS[a]; x2,y2=POS[b]
            out.append(go.Scatter(x=[x1,x2],y=[y1,y2],mode="lines",
                       line=dict(color=color if on else COL_MUTED,width=7 if on else 2),showlegend=False))
        # points des composants : vert = en marche, rouge = à l'arrêt
        out.append(go.Scatter(x=[POS[n][0] for n in used],y=[POS[n][1] for n in used],mode="markers+text",
                   text=used,textposition="bottom center",showlegend=False,
                   marker=dict(size=28,color=[COL_ON if n in marche else COL_OFF for n in used],
                               line=dict(color=COL_DARK,width=1.5))))
        return out

    fig=make_subplots(rows=2,cols=2,vertical_spacing=0.18,horizontal_spacing=0.1,
        subplot_titles=("Avion sur son profil de vol","Puissance à l'hélice (kW)",
                        "Énergie restante (%)","Transfert d'énergie dans l'architecture"))
    # traces fixes : 0 altitude complète, puis 1-3 puissances
    fig.add_trace(go.Scatter(x=t,y=ms["alt"],mode="lines",line=dict(color=COL_MUTED,dash="dot"),showlegend=False),1,1)
    fig.add_trace(go.Scatter(x=t,y=pth,name="Thermique",line=dict(color=COL_TH)),1,2)
    fig.add_trace(go.Scatter(x=t,y=pel,name="Batterie",line=dict(color=COL_EL)),1,2)
    fig.add_trace(go.Scatter(x=t,y=P,name="Total hélice",line=dict(color=COL_DARK,dash="dot")),1,2)
    for nom,col in (("Composant en marche",COL_ON),("Composant à l'arrêt",COL_OFF)):
        fig.add_trace(go.Scatter(x=[None],y=[None],mode="markers",name=nom,marker=dict(size=12,color=col)),2,2)
    nfix=len(fig.data)
    pos=[(1,1),(1,1),(1,2),(2,1)]+[(2,2)]*(len(liens)+1)
    for tr,(i,j) in zip(mobiles(0),pos): fig.add_trace(tr,i,j)
    anim_idx=list(range(nfix,len(fig.data)))
    fig.frames=[go.Frame(name=str(k),data=mobiles(k),traces=anim_idx,layout=go.Layout(title_text=titre(k))) for k in ks]

    stop={"mode":"immediate","frame":{"duration":0,"redraw":False},"transition":{"duration":0}}
    reprise={"frame":{"duration":int(110/vitesse),"redraw":True},"transition":{"duration":0},
             "fromcurrent":True,"mode":"immediate"}
    fig.update_layout(template="plotly_white",height=680,margin=dict(t=90,b=110,l=50,r=30),title=dict(text=titre(0),x=0.5),
        legend=dict(orientation="h",x=0.5,xanchor="center",y=-0.16,yanchor="top",font=dict(size=12)))
    fig.update_xaxes(title_text="Temps (min)",range=[0,t[-1]*1.03],row=1,col=1)
    fig.update_yaxes(title_text="Altitude (m)",range=[-30,max(ms["alt"])*1.6],row=1,col=1)
    fig.update_xaxes(title_text="Temps (min)",range=[0,t[-1]*1.03],row=1,col=2)
    fig.update_yaxes(range=[0,ms["P_dec"]*1.2],row=1,col=2)
    fig.update_xaxes(range=[0,105],row=2,col=1)
    fig.update_xaxes(visible=False,range=[-.7,6.9],row=2,col=2)
    fig.update_yaxes(visible=False,range=[-.8,2.8],row=2,col=2)
    return fig

def html_animation(r,ms,vitesse=1.0,lancement=0):
    """Page HTML autonome : l'animation démarre toute seule à l'affichage."""
    fig=animation_mission(r,ms,vitesse)
    opts={"frame":{"duration":int(110/vitesse),"redraw":True},"transition":{"duration":0},
          "fromcurrent":False,"mode":"immediate"}
    html=fig.to_html(include_plotlyjs=True,full_html=True,auto_play=True,animation_opts=opts,
                     config={"displayModeBar":False},div_id="sim")
    play=lambda cur:("{frame:{duration:%d,redraw:true},transition:{duration:0},fromcurrent:%s,mode:'immediate'}"
                     %(int(110/vitesse),cur))
    barre=("""<style>
body{margin:0;font-family:Segoe UI,Arial,sans-serif;background:#fff}
#ctrl{display:flex;gap:10px;justify-content:center;align-items:center;padding:10px 0 4px 0}
#ctrl button{font-size:14px;font-weight:600;padding:8px 22px;border:1px solid #1f6f78;border-radius:8px;
 background:#fff;color:#1f6f78;cursor:pointer;min-width:120px}
#ctrl button:hover{background:#1f6f78;color:#fff}
</style><div id="ctrl">
<button onclick="Plotly.animate('sim',null,%s)">&#8635; Relancer</button>
<button onclick="Plotly.animate('sim',[null],{mode:'immediate',frame:{duration:0,redraw:false},transition:{duration:0}})">&#10074;&#10074; Pause</button>
<button onclick="Plotly.animate('sim',null,%s)">&#9654; Reprendre</button></div>"""%(play("false"),play("true")))
    html=html.replace("<body>","<body>"+barre,1)
    # le numéro de lancement change le contenu : le navigateur recharge et rejoue l'animation
    return html+f"<!-- lancement {lancement} -->"
