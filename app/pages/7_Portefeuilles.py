"""Page Portefeuilles : Markowitz classique, clustering k = 2 et combinaison.

Lit les sorties des sections 18 à 20 du rapport :
  - simulations_markowitz.csv / synthese_simulations_markowitz.csv (500 tirages sur 74 titres) ;
  - Clustering_k2_vs_Markowitz_2023_2026.xlsx (clusters k = 2, tirages libres vs équilibrés) ;
  - Markowitz_Clustering_k2_Top_2023_2026.xlsx (optimum exact et 15 meilleurs titres par cluster).

Aucun choix n'est refait ici : la page affiche les résultats déjà calculés.
"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from scipy import stats

import commun as c

c.page("Portefeuilles : Markowitz et clustering k=2",
       "74 titres (sans PLTU) et 57 liquides · 500 tirages · combinaison avec le clustering k=2 · 2023-2026")

D = c.RACINE / "reports" / "comparaison_markowitz_clusters"
XLS_SIM = c.RACINE / "reports" / "Clustering_k2_vs_Markowitz_2023_2026.xlsx"
XLS_TOP = c.RACINE / "reports" / "Markowitz_Clustering_k2_Top_2023_2026.xlsx"

if not (D / "simulations_markowitz.csv").exists():
    st.error("Résultats absents : lancez d'abord `python src/markowitz_monte_carlo.py` depuis la racine du projet.")
    st.stop()
if not XLS_SIM.exists() or not XLS_TOP.exists():
    st.error("Résultats k=2 absents : lancez `python src/simulations_clustering_k2.py` et "
             "`python src/markowitz_clustering_k2_top.py` depuis la racine du projet.")
    st.stop()


@st.cache_data
def charger():
    sim = pd.read_csv(D / "simulations_markowitz.csv")
    synth = pd.read_csv(D / "synthese_simulations_markowitz.csv")
    tirages = pd.read_excel(XLS_SIM, sheet_name="Simulations")
    clusters = pd.read_excel(XLS_SIM, sheet_name="Clusters k=2", header=2, nrows=4)
    top = pd.read_excel(XLS_TOP, sheet_name="Resume", header=3, nrows=8)
    return sim, synth, tirages, clusters, top


sim, synth, tirages, clusters, top = charger()

with st.sidebar:
    st.subheader("Réglages")
    univ = st.radio("Univers", ["74 titres (sans PLTU)", "57 liquides"])
    obj = st.radio("Objectif", ["Sharpe maximal", "Variance minimale"])

univ_class = "74 titres" if univ.startswith("74") else "57 liquides"
obj_class = "Sharpe max." if obj == "Sharpe maximal" else "Variance min."

r_exact = top[(top.Univers == univ) & (top.Objectif == obj)].iloc[0]
r_sim = synth[(synth.Univers == univ_class) & (synth.Objectif == obj_class)].iloc[0]
s = sim[(sim.Univers == univ_class) & (sim.Objectif == obj_class)]

st.subheader("Markowitz classique : l'optimum et les 500 tirages")
col = st.columns(2)
col[0].metric("Optimum exact 2023-2026", c.num(r_exact["Ratio de Sharpe"]),
              help=f"{int(r_exact['Nb titres actifs'])} titres actifs ; rendement {c.pct(r_exact['Rendement annuel'])} / "
                   f"volatilité {c.pct(r_exact['Volatilité annuelle'])}")
col[1].metric("500 tirages · moyenne OOS", c.num(r_sim.sharpe_OOS_moyen),
              help=f"Écart-type {c.num(r_sim.sharpe_OOS_std)} ; intervalles p5–p95 : "
                   f"{c.num(r_sim.sharpe_OOS_p5)} à {c.num(r_sim.sharpe_OOS_p95)}")
col[0].metric("Portefeuille complet · OOS", c.num(r_sim.sharpe_OOS_complet),
              help="Markowitz sur tout l'univers, poids estimés sur 2023-2025 et évalués sur 2026")
col[1].metric("Poids moyens des 500 tirages", c.num(r_sim.sharpe_OOS_portefeuille_moyen),
              help="Moyenne des 500 allocations, évaluée sur 2026")

st.caption("L'optimum exact est calculé en échantillon sur 2023-2026 : c'est le point de comparaison de la combinaison. "
           "Les 500 tirages sont optimisés sur 2023-2025, puis évalués sur 2026 ; leur moyenne mesure la robustesse au choix des titres.")

fig = go.Figure(go.Histogram(x=s.sharpe_OOS, nbinsx=35, marker_color=c.BLEU, opacity=0.8, name="500 tirages"))
fig.add_vline(x=float(r_sim.sharpe_OOS_moyen), line_color=c.ORANGE, line_width=2.5,
              annotation_text=f"moyenne {c.num(r_sim.sharpe_OOS_moyen)}", annotation_position="top")
fig.add_vline(x=float(r_sim.sharpe_OOS_complet), line_color=c.NAVY, line_width=2.5,
              annotation_text=f"univers complet {c.num(r_sim.sharpe_OOS_complet)}", annotation_position="bottom")
fig.add_vline(x=float(r_sim.sharpe_OOS_1N), line_color="#2E8B57", line_dash="dot", line_width=1.8)
fig.update_layout(height=380, xaxis_title="ratio de Sharpe hors échantillon (2026)", yaxis_title="nombre de tirages",
                  margin=dict(t=30, b=10), showlegend=False)
st.plotly_chart(fig, width="stretch")
st.caption("Trait plein orange : moyenne des 500 tirages ; trait plein bleu : portefeuille complet ; pointillé vert : 1/N.")

st.subheader("Clustering k=2 : deux groupes")
cl = clusters[clusters.Univers == univ][["Cluster", "Taille", "Medoide", "Rendement median", "Volatilite median",
                                         "Beta median"]].copy()
for nom_col in ["Rendement median", "Volatilite median"]:
    cl[nom_col] = cl[nom_col] * 100
st.dataframe(cl.rename(columns={"Medoide": "Médoïde", "Rendement median": "Rendement",
                                "Volatilite median": "Volatilité", "Beta median": "Bêta"}),
             hide_index=True, width="stretch", column_config={
                 "Taille": st.column_config.NumberColumn(width="small"),
                 "Médoïde": st.column_config.TextColumn(width="small"),
                 "Rendement": st.column_config.NumberColumn(format="%.1f %%"),
                 "Volatilité": st.column_config.NumberColumn(format="%.1f %%"),
                 "Bêta": st.column_config.NumberColumn(format="%.2f", width="small")})
st.caption(f"Médianes par groupe. Silhouette : {c.num(clusters[clusters.Univers == univ]['Silhouette (k=2)'].iloc[0])}. "
           "Le premier groupe rassemble les titres liquides et liés au marché ; le second, plus volatil et moins échangé, "
           "a un rendement médian proche de zéro.")

st.subheader("Combinaison : 15 meilleurs titres par cluster")
top_u = top[(top.Univers == univ) & (top.Objectif == obj)]
t = top_u[["Méthode", "Ratio de Sharpe", "Rendement annuel", "Volatilité annuelle", "Nb titres actifs"]].copy()
t["Rendement annuel"] = t["Rendement annuel"] * 100
t["Volatilité annuelle"] = t["Volatilité annuelle"] * 100
t["Méthode"] = t["Méthode"].replace({"Markowitz classique": "Markowitz complet",
                                     "Clustering k=2 Top": "Clustering k=2 Top"})
st.dataframe(t.rename(columns={"Ratio de Sharpe": "Sharpe", "Rendement annuel": "Rendement",
                               "Volatilité annuelle": "Volatilité", "Nb titres actifs": "Titres actifs"}),
             hide_index=True, width="stretch", column_config={
                 "Sharpe": st.column_config.NumberColumn(format="%.2f"),
                 "Rendement": st.column_config.NumberColumn(format="%.1f %%"),
                 "Volatilité": st.column_config.NumberColumn(format="%.1f %%"),
                 "Titres actifs": st.column_config.NumberColumn(format="%d")})
critere = "15 meilleurs titres par cluster" if obj == "Sharpe maximal" else "15 titres les moins volatils par cluster"
st.caption(f"Markowitz complet : optimisation sur tout l'univers. Clustering k=2 Top : {critere} (30 candidats), "
           "puis Markowitz.")

libre = tirages[(tirages.Univers == univ) & (tirages.Objectif == obj) & (tirages.Methode == "Aleatoire")].Sharpe
equilibre = tirages[(tirages.Univers == univ) & (tirages.Objectif == obj) & (tirages.Methode == "Clustering k=2")].Sharpe
p = float(stats.ttest_ind(libre, equilibre, equal_var=False).pvalue)
p_txt = "< 0,001" if p < 0.001 else f"{p:.3f}".replace(".", ",")
p_note = "p < 0,001" if p < 0.001 else f"p = {p_txt}"
kpi = st.columns(4)
kpi[0].metric("Libres", c.num(libre.mean()), help="500 tirages de 30 titres tirés au hasard dans l'univers")
kpi[1].metric("Équilibrés", c.num(equilibre.mean()), help="500 tirages de 15 titres dans chaque cluster")
kpi[2].metric("Différence", c.num(equilibre.mean() - libre.mean()), help="Équilibrés − libres")
kpi[3].metric("p (Welch)", p_txt, help="Test bilatéral sur les 500 Sharpe de chaque méthode")
st.caption("La contrainte de clustering réduit l'univers à 30 candidats et surpondère le petit groupe : elle fait moins bien "
           "que le tirage libre, en Sharpe comme en variance minimale.")

st.subheader("À retenir")
r_top = top[(top.Univers == univ) & (top.Objectif == obj) & (top.Méthode == "Clustering k=2 Top")].iloc[0]
gain = float(r_top["Ratio de Sharpe"] - r_exact["Ratio de Sharpe"])
selec_txt = "des 15 meilleurs titres de chaque cluster" if obj == "Sharpe maximal" \
    else "des 15 titres les moins volatils de chaque cluster"
if obj == "Sharpe maximal":
    perf_txt = (f"donne {c.num(r_top['Ratio de Sharpe'])} de Sharpe contre {c.num(r_exact['Ratio de Sharpe'])} "
                f"pour Markowitz complet ({c.num(gain)})")
else:
    perf_txt = (f"donne une volatilité de {c.pct(r_top['Volatilité annuelle'])} et un Sharpe de "
                f"{c.num(r_top['Ratio de Sharpe'])}, contre {c.pct(r_exact['Volatilité annuelle'])} et "
                f"{c.num(r_exact['Ratio de Sharpe'])} pour Markowitz complet")
c.note(f"<b>Le clustering ne permet pas à Markowitz de faire mieux.</b> La présélection {selec_txt} "
       f"{perf_txt}. Les 500 tirages équilibrés font aussi moins bien que les tirages libres "
       f"({c.num(equilibre.mean())} contre {c.num(libre.mean())}, {p_note}). Réduire l'univers à 30 candidats retire "
       f"précisément les titres qui diversifient le risque.")
c.note(f"<b>La moyenne des 500 tirages n'est pas l'optimum exact.</b> Elle mesure ce que l'on obtient en moyenne quand le choix "
       f"des titres varie : {c.num(r_sim.sharpe_OOS_moyen)} de Sharpe hors échantillon sur {univ}, contre "
       f"{c.num(r_sim.sharpe_OOS_complet)} pour le portefeuille complet. L'écart est plus faible pour la variance minimale "
       f"que pour le Sharpe maximal : choisir les titres pèse surtout sur une stratégie de Sharpe.")
