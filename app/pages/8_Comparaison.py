"""Page Streamlit : comparaison Markowitz vs clustering (Extension A).

Lit les sorties de src/extension_a.py et de src/portefeuille_k3.py.
Aucun choix n'est refait ici : la page affiche les résultats déjà calculés
sur l'apprentissage 2023-2025 et mesurés sur le test 2026.
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import commun as c

c.page("Comparaison Markowitz vs clustering",
       "Extension A · apprentissage 2023-2025, test 2026 · poids fixés sur le train")

RACINE = c.RACINE
EXT = RACINE / "reports" / "extension_a"
SEL = RACINE / "reports" / "comparaison_markowitz_clusters"

if not (EXT / "resultats_extension_a.csv").exists():
    st.error("Résultats absents : lancez d'abord `python src/extension_a.py` depuis la racine du projet.")
    st.stop()

res = pd.read_csv(EXT / "resultats_extension_a.csv")
poids = pd.read_csv(EXT / "poids_extension_a.csv")
medoides = pd.read_csv(EXT / "medoides.csv")
metriques = SEL / "metriques_cluster_IS_OOS.csv"

with st.sidebar:
    st.subheader("Réglages")
    univ = st.radio("Univers", ["75 titres", "57 liquides"])
    objectif = st.radio("Portefeuille de référence", ["Markowitz Sharpe complet", "Markowitz variance minimale complète"],
                        format_func={"Markowitz Sharpe complet": "Markowitz (Sharpe maximal)",
                                     "Markowitz variance minimale complète": "Markowitz (variance minimale)"}.get)

g = res[res.Univers == univ].set_index("Portefeuille")
ref = g.loc[objectif]
ew = g.loc["Clusters EW (1 titre par cluster)"]
un = g.loc["1/N"]
ti = res[res.Portefeuille == "Tunindex"].iloc[0]

st.subheader("Chiffres clés (hors échantillon 2026)")
col = st.columns(4)
col[0].metric("Clusters EW, Sharpe", c.num(ew.sharpe_OOS), help=f"Sortino : {c.num(ew.sortino_OOS)}")
col[1].metric("Markowitz complet, Sharpe", c.num(ref.sharpe_OOS), help=f"Nombre de titres : {int(ref.N)}")
col[2].metric("1/N, Sharpe", c.num(un.sharpe_OOS))
col[3].metric("Tunindex, Sharpe", c.num(ti.sharpe_OOS))

st.subheader("Tableau IS / OOS")
portefeuilles = [
    "Clusters EW (1 titre par cluster)",
    "Clusters Markowitz (mêmes médoïdes)",
    "Clusters variance minimale (mêmes médoïdes)",
    "Markowitz Sharpe complet",
    "Markowitz variance minimale complète",
    "1/N", "HRP", "Top-3 liquidité Markowitz (contrôle)",
]
q = g.loc[[p for p in portefeuilles if p in g.index]].reset_index()
q = q[["Portefeuille", "N", "sharpe_IS", "sharpe_OOS", "sortino_OOS",
       "rendement_OOS", "volatilite_OOS", "drawdown_max_OOS", "turnover_annuel_OOS"]].copy()
for col_pct in ["rendement_OOS", "volatilite_OOS", "drawdown_max_OOS", "turnover_annuel_OOS"]:
    q[col_pct] = 100 * q[col_pct]
q.columns = ["Portefeuille", "N", "Sharpe IS", "Sharpe OOS", "Sortino OOS",
             "Rdt OOS", "Vol. OOS", "Drawdown OOS", "Turnover OOS"]
st.dataframe(q, hide_index=True, width="stretch",
             column_config={
                 "N": st.column_config.NumberColumn(format="%d"),
                 "Sharpe IS": st.column_config.NumberColumn(format="%.2f"),
                 "Sharpe OOS": st.column_config.NumberColumn(format="%.2f"),
                 "Sortino OOS": st.column_config.NumberColumn(format="%.2f"),
                 "Rdt OOS": st.column_config.NumberColumn(format="%.1f %%"),
                 "Vol. OOS": st.column_config.NumberColumn(format="%.1f %%"),
                 "Drawdown OOS": st.column_config.NumberColumn(format="%.1f %%"),
                 "Turnover OOS": st.column_config.NumberColumn(format="%.0f %%"),
             })
c.note("Rdt, Vol., Drawdown et Turnover sont multipliés par 100 dans le tableau. "
       "Les poids sont estimés sur 2023-2025 puis figés ; le portefeuille est rééquilibré chaque jour.")

# ------------------------------------------------------------------ courbes OOS
cot = pd.read_csv(RACINE / "data" / "processed" / "cotations_long.csv", parse_dates=["date"],
                  usecols=["date", "ticker", "rendement_log"])
test = cot[cot.date >= "2026-01-01"]
R = test.pivot(index="date", columns="ticker", values="rendement_log")
idx = c.tunindex()
idx = idx[idx.index >= "2026-01-01"]["rendement_log"]

courbes = [
    ("Clusters EW (1 titre par cluster)", "Clusters EW", c.ORANGE, "solid"),
    ("Clusters Markowitz (mêmes médoïdes)", "Clusters Markowitz", "#C0392B", "solid"),
    ("Markowitz Sharpe complet", "Markowitz complet", c.NAVY, "solid"),
    ("1/N", "1/N", c.BLEU, "dash"),
    ("HRP", "HRP", "#2E8B57", "dot"),
]
mode_courbe = st.radio(
    "Convention des courbes OOS 2026",
    ["Rééquilibrage quotidien (Extension A)", "Poids statiques buy-and-hold (Synthèse IS/OOS, §21.3)"],
    horizontal=True,
)
statique = mode_courbe.startswith("Poids statiques")

fig = go.Figure()
fig2 = go.Figure()
for nom, libelle, couleur, tiret in courbes:
    w = poids[(poids.Univers == univ) & (poids.Portefeuille == nom)].set_index("ticker")["poids"]
    if statique:
        valeur = (np.exp(R[w.index].cumsum()) * w).sum(axis=1)
    else:
        rr = np.expm1(R[w.index].values) @ w.values
        valeur = pd.Series(np.exp(np.log1p(rr).cumsum()), index=R.index)
    fig.add_trace(go.Scatter(x=R.index, y=valeur, name=libelle, line=dict(color=couleur, dash=tiret)))
    fig2.add_trace(go.Scatter(x=R.index, y=valeur / np.maximum.accumulate(valeur) - 1, name=libelle,
                              line=dict(color=couleur, dash=tiret)))

valeur_idx = np.exp(idx.cumsum())
fig.add_trace(go.Scatter(x=idx.index, y=valeur_idx, name="Tunindex", line=dict(color="black", dash="dash")))
fig2.add_trace(go.Scatter(x=idx.index, y=valeur_idx / np.maximum.accumulate(valeur_idx) - 1, name="Tunindex",
                          line=dict(color="black", dash="dash")))

fig.update_layout(height=430, yaxis_title="valeur (base 1)", xaxis_title="",
                  margin=dict(t=10, b=10), legend=dict(orientation="h", y=1.1))
st.subheader("Valeur cumulée hors échantillon")
st.plotly_chart(fig, width="stretch")

fig2.update_layout(height=380, yaxis_title="drawdown", xaxis_title="",
                   margin=dict(t=10, b=10), legend=dict(orientation="h", y=1.1))
st.subheader("Drawdown hors échantillon")
st.plotly_chart(fig2, width="stretch")

# ------------------------------------------------------------------ poids des portefeuilles
st.subheader("Allocation des portefeuilles (estimée sur 2023-2025)")
pf_sel = st.selectbox("Portefeuille à inspecter", portefeuilles, index=0)
wp = poids[(poids.Univers == univ) & (poids.Portefeuille == pf_sel)].sort_values("poids", ascending=True)
if not wp.empty:
    fig_w = go.Figure(go.Bar(
        x=wp.poids, y=wp.ticker, orientation="h", marker_color=c.NAVY,
        text=[c.pct(x, 1) for x in wp.poids], textposition="outside",
    ))
    fig_w.update_layout(height=max(260, 22 * len(wp)), xaxis_tickformat=".0%", margin=dict(t=10, b=10),
                        xaxis_title="Poids")
    st.plotly_chart(fig_w, width="stretch")
    st.caption(f"{len(wp)} titre(s) retenu(s) pour « {pf_sel} » ({univ}).")

# ------------------------------------------------------------------ médoïdes
st.subheader("Médoïdes retenus sur l'apprentissage")
m = medoides[medoides.Univers == univ].copy()
m = m.rename(columns={"cluster": "Cluster", "taille": "Taille", "medoide": "Médoïde",
                      "rendement_annualise_median": "Rdt médian",
                      "volatilite_annualisee_median": "Vol. médiane",
                      "skewness_median": "Skew. médian",
                      "cvar_95_median": "CVaR 95 %", "beta_median": "Bêta médian"})
st.dataframe(m, hide_index=True, width="stretch",
             column_config={k: st.column_config.NumberColumn(format="%.3f") for k in
                            ["Rdt médian", "Vol. médiane", "Skew. médian", "CVaR 95 %", "Bêta médian"]})
c.note("Le médoïde est le titre le plus proche du centre du cluster (distance euclidienne dans l'espace standardisé). "
       "Sur les 75 titres, PLTU est seule dans le cluster 3 : le portefeuille contient un titre quasi jamais échangé.")

if metriques.exists():
    mm = pd.read_csv(metriques)
    st.caption("Fichier détaillé : `reports/comparaison_markowitz_clusters/metriques_cluster_IS_OOS.csv` "
               f"({len(mm)} lignes).")

# ------------------------------------------------------------------ synthèse IS/OOS statique (§21.3)
synth = SEL / "synthese_IS_OOS.csv"
if synth.exists():
    s = pd.read_csv(synth)
    s = s[s.Univers == univ][["Strategie", "N", "sharpe_IS", "sharpe_OOS", "degradation_sharpe",
                              "rendement_OOS", "volatilite_OOS", "sortino_OOS", "drawdown_max_OOS"]].copy()
    for col in ["rendement_OOS", "volatilite_OOS", "drawdown_max_OOS"]:
        s[col] = 100 * s[col]
    s.columns = ["Stratégie", "N", "Sharpe IS", "Sharpe OOS", "Δ Sharpe",
                 "Rdt OOS", "Vol. OOS", "Sortino OOS", "Drawdown OOS"]
    st.subheader("Synthèse IS/OOS (poids statiques, sans rééquilibrage)")
    st.dataframe(s, hide_index=True, width="stretch",
                 column_config={
                     "N": st.column_config.NumberColumn(format="%d"),
                     **{k: st.column_config.NumberColumn(format="%.2f") for k in
                        ["Sharpe IS", "Sharpe OOS", "Δ Sharpe", "Sortino OOS"]},
                     **{k: st.column_config.NumberColumn(format="%.1f %%") for k in
                        ["Rdt OOS", "Vol. OOS", "Drawdown OOS"]},
                 })
    c.note("Cette synthèse applique les poids sans rééquilibrage (buy-and-hold, turnover nul). "
           "Le tableau plus haut rééquilibre chaque jour aux poids cibles : les deux conventions donnent "
           "des chiffres proches et le même classement.")

note = SEL / "note_robustesse.md"
if note.exists():
    with st.expander("Note de robustesse (contrôles anti-look-ahead)"):
        st.markdown(note.read_text(encoding="utf-8"))
