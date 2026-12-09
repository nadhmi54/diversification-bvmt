import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import commun as c

c.page("Sélection Markowitz : combien de titres ?",
       "Apprentissage 2023-2025 (750 séances), test 2026 (209 séances). Tous les choix sont faits sur l'apprentissage.")

D = c.RACINE / "reports" / "comparaison_markowitz_clusters"
if not (D / "selection_N.csv").exists():
    st.error("Résultats absents : lancez d'abord `python src/markowitz_selection.py` depuis la racine du projet.")
    st.stop()


@st.cache_data
def charger():
    return (pd.read_csv(D / "selection_N.csv"), pd.read_csv(D / "N_retenu_train.csv"),
            pd.read_csv(D / "selection_greedy.csv"), pd.read_csv(D / "choix_N_validation_2025.csv"),
            pd.read_csv(D / "greedy_chemin.csv"))


df, nr, gr, val, ch = charger()

with st.sidebar:
    st.subheader("Réglages")
    univ = st.radio("Univers", ["75 titres", "57 liquides"])
    obj = st.radio("Objectif", ["sharpe", "variance"], format_func={"sharpe": "Sharpe maximal", "variance": "Variance minimale"}.get)

ref = df[(df.Univers == univ) & (df.Methode == "reference_univers_complet") & (df.Objectif == obj)].iloc[0]
un = df[(df.Univers == univ) & (df.Methode == "reference_1_sur_N")].iloc[0]
ti = df[(df.Univers == univ) & (df.Methode == "reference_tunindex")].iloc[0]
col = st.columns(4)
col[0].metric("Titres gardés par Markowitz", int(ref.N), help="Nombre de poids non nuls sur l'univers complet, sans vente à découvert")
col[1].metric("Sharpe OOS, univers complet", c.num(ref.sharpe_OOS), help=f"Sharpe IS : {c.num(ref.sharpe_IS)}")
col[2].metric("Sharpe OOS, 1/N", c.num(un.sharpe_OOS))
col[3].metric("Sharpe OOS, Tunindex", c.num(ti.sharpe_OOS))

st.subheader("Top-N par liquidité : Sharpe selon N")
g = df[(df.Univers == univ) & (df.Methode == "top_N_liquidite") & (df.Objectif == obj)].sort_values("N_candidats")
v = val[(val.Univers == univ) & (val.Objectif == obj)]
fig = go.Figure()
fig.add_trace(go.Scatter(x=g.N_candidats, y=g.sharpe_IS, mode="lines+markers", name="IS (apprentissage 2023-2025)", line=dict(color=c.NAVY),
                         customdata=g.N, hovertemplate="N = %{x} (%{customdata} titres effectifs)<br>Sharpe %{y:.2f}<extra></extra>"))
fig.add_trace(go.Scatter(x=v.N, y=v.sharpe_validation_2025, mode="lines+markers", name="validation 2025 (estimé sur 2023-2024)",
                         line=dict(color="#2E8B57", dash="dot")))
fig.add_trace(go.Scatter(x=g.N_candidats, y=g.sharpe_OOS, mode="lines+markers", name="OOS (test 2026)", line=dict(color=c.ORANGE, dash="dash")))
fig.add_hline(y=un.sharpe_OOS, line_dash="dashdot", line_color=c.GRIS, annotation_text="1/N, OOS")
fig.update_layout(height=430, xaxis_title="N = nombre de titres les plus liquides (classement sur l'apprentissage)",
                  yaxis_title="ratio de Sharpe", margin=dict(t=10, b=10), legend=dict(orientation="h", y=1.1))
st.plotly_chart(fig, width="stretch")
c.note("Sur l'apprentissage, le Sharpe augmente toujours avec N : les ensembles sont emboîtés, donc choisir N sur ces données "
       "revient à prendre le N maximal. La courbe de validation 2025 choisit N sans toucher à 2026. La courbe OOS sert seulement à mesurer.")

st.subheader("N retenu sur l'apprentissage")
q = nr[(nr.Univers == univ) & (nr.Objectif == obj)][["Methode", "critere", "N_candidats_retenu", "N_retenu_train", "sharpe_IS", "sharpe_OOS"]]
st.dataframe(q.rename(columns={"Methode": "Méthode", "critere": "Critère", "N_candidats_retenu": "N candidats",
                               "N_retenu_train": "N effectif", "sharpe_IS": "Sharpe IS", "sharpe_OOS": "Sharpe OOS"}),
             hide_index=True, width="stretch", column_config={"Sharpe IS": st.column_config.NumberColumn(format="%.2f"),
                                                             "Sharpe OOS": st.column_config.NumberColumn(format="%.2f")})

st.subheader("Toutes les méthodes")
t = df[(df.Univers == univ) & ((df.Objectif == obj) | (df.Objectif == "aucun")) & (df.Methode != "top_N_liquidite")]
t = t[["Methode", "N", "sharpe_IS", "sharpe_OOS", "rendement_OOS", "volatilite_OOS", "drawdown_max_OOS"]]
st.dataframe(t, hide_index=True, width="stretch", column_config={
    "Methode": "Méthode", "N": st.column_config.NumberColumn("N effectif", format="%d"),
    "sharpe_IS": st.column_config.NumberColumn("Sharpe IS", format="%.2f"), "sharpe_OOS": st.column_config.NumberColumn("Sharpe OOS", format="%.2f"),
    "rendement_OOS": st.column_config.NumberColumn("Rendement OOS", format="%.3f"),
    "volatilite_OOS": st.column_config.NumberColumn("Volatilité OOS", format="%.3f"),
    "drawdown_max_OOS": st.column_config.NumberColumn("Drawdown OOS", format="%.3f")})

st.subheader("Combinaisons retenues")
choix = gr[(gr.Univers == univ) & (gr.Objectif == obj)][["Methode", "N_cible"]].drop_duplicates()
lab = {f"{m} — {n} titres": (m, n) for m, n in choix.itertuples(index=False)}
sel = st.selectbox("Combinaison", list(lab))
m, n = lab[sel]
x = gr[(gr.Univers == univ) & (gr.Objectif == obj) & (gr.Methode == m) & (gr.N_cible == n)].sort_values("poids")
a, b = st.columns([3, 2])
with a:
    fig = go.Figure(go.Bar(x=x.poids, y=x.ticker, orientation="h", marker_color=c.NAVY, text=[c.pct(w, 0) for w in x.poids], textposition="outside"))
    fig.update_layout(height=max(280, 24 * len(x)), xaxis_tickformat=".0%", margin=dict(t=10, b=10))
    st.plotly_chart(fig, width="stretch")
with b:
    r = x.iloc[0]
    st.metric("Sharpe IS", c.num(r.sharpe_IS)); st.metric("Sharpe OOS", c.num(r.sharpe_OOS))
    st.metric("Volatilité OOS", c.pct(r.volatilite_OOS)); st.metric("Drawdown OOS", c.pct(r.drawdown_max_OOS))

c.note("<b>À retenir</b> : sans vente à découvert, Markowitz garde déjà une trentaine de titres. Descendre à 10 ou 20 titres fait baisser "
       "le Sharpe hors échantillon, et le portefeuille 1/N fait presque aussi bien que Markowitz. Le glouton et le tirage aléatoire sont "
       "des heuristiques (l'optimum exact est un problème MIQP). Une seule fenêtre de test de 10 mois, sans frais de transaction : "
       "une tendance, pas une règle.", alerte=True)
