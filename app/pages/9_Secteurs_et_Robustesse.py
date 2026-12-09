"""Page Streamlit : lecture sectorielle (ICB), anomalies liquides et contrôles de robustesse.

Affiche les résultats de src/extension_a.py (secteurs_clusters.csv), de la section 19.5
du rapport (SOTET et AB) et de src/controles_robustesse.py (controles_robustesse.csv).
"""
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from scipy.stats import chi2_contingency

import commun as c

c.page("Secteurs, anomalies liquides et robustesse",
       "Extension A & Prompt 5 · validation sectorielle, justification externe et contrôles anti-look-ahead")

EXT = c.RACINE / "reports" / "extension_a"
SEL = c.RACINE / "reports" / "comparaison_markowitz_clusters"

if not (EXT / "secteurs_clusters.csv").exists():
    st.error("Résultats absents : lancez `python src/extension_a.py` depuis la racine du projet.")
    st.stop()

with st.sidebar:
    st.subheader("Réglages")
    univ = st.radio("Univers", ["75 titres", "57 liquides"])

# ------------------------------------------------------------------ 1. Lecture sectorielle
st.subheader("1. Les clusters ne sont pas des secteurs (classification ICB BVMT)")
sec = pd.read_csv(EXT / "secteurs_clusters.csv")
g = sec[sec.Univers == univ].copy()
g["Cluster"] = "Cluster " + g.cluster.astype(str)

ct = g.pivot(index="cluster", columns="secteur", values="n").fillna(0).astype(int)
ct = ct.loc[:, ct.sum(axis=0) > 0]
chi2, pval, _, _ = chi2_contingency(ct.values)
v_cramer = float(np.sqrt(chi2 / (ct.values.sum() * (min(ct.shape) - 1))))

col = st.columns(3)
col[0].metric("V de Cramér", c.num(v_cramer, 2), help="0 = indépendance totale, 1 = lien parfait")
col[1].metric("p-valeur (χ²)", c.num(pval, 2), help="p > 0,05 : on ne rejette pas l'indépendance")
col[2].metric("Verdict sectoriel", "Indépendants", help="Les clusters reflètent la liquidité et le bêta")

fig = px.bar(
    g, x="Cluster", y="part_cluster", color="secteur",
    text=g.apply(lambda r: f"{int(r.n)}" if r.n > 0 else "", axis=1),
    labels={"part_cluster": "Part dans le cluster", "Cluster": "", "secteur": "Secteur ICB"},
    color_discrete_sequence=c.PALETTE,
)
fig.update_layout(height=400, yaxis_tickformat=".0%", margin=dict(t=10, b=10))
st.plotly_chart(fig, width="stretch")

suffixe = univ.split()[0]
cl_path = SEL / f"clusters_train_{suffixe}.csv"
if cl_path.exists():
    cl = pd.read_csv(cl_path)
    sect_map = pd.read_csv(c.P / "secteurs.csv").set_index("ticker")["secteur"]
    cl["secteur"] = cl["ticker"].map(sect_map)
    with st.expander(f"Composition détaillée des clusters d'apprentissage ({univ})"):
        st.dataframe(
            cl[["ticker", "secteur", "cluster", "taille", "medoide", "distance_au_centre", "poids"]],
            hide_index=True, width="stretch",
            column_config={
                "distance_au_centre": st.column_config.NumberColumn("Distance au centre", format="%.3f"),
                "poids": st.column_config.NumberColumn("Poids EW", format="%.3f"),
            },
        )

c.note("Les clusters mélangent finance, consommation et industries : ils séparent la liquidité et le bêta, "
       "pas les secteurs ICB. Une diversification sectorielle demanderait de contraindre le clustering par secteur.")

# ------------------------------------------------------------------ 2. Anomalies liquides
st.subheader("2. Justification externe des deux anomalies liquides (comptes 2025 & CMF)")
anom = pd.DataFrame([
    {
        "Titre": "SOTET (SOTETEL)",
        "2023": "22,0 %", "2024": "110,3 %", "2025": "−18,3 %", "2026 YTD": "+357,8 %",
        "Cumul 2023-2026": "+860,1 %", "PER fin 2025": 5.1, "PER 03/11/2026": 23.2, "P/B": 3.1,
        "Poids Markowitz 75": "1,6 %",
        "Lecture fondamentale": "CA 2025 76,3 MD (+7,8 %), RN 4,66 MD (+13,4 %), EBITDA T1 2026 +118,7 % ; hausse amplifiée par revalorisation et momentum (RSI > 90).",
    },
    {
        "Titre": "AB (Amen Bank)",
        "2023": "55,0 %", "2024": "38,2 %", "2025": "47,2 %", "2026 YTD": "+93,5 %",
        "Cumul 2023-2026": "+510,0 %", "PER fin 2025": 6.3, "PER 03/11/2026": 12.1, "P/B": 1.8,
        "Poids Markowitz 75": "9,4 %",
        "Lecture fondamentale": "RN consolidé 2025 264,8 MD (+8,7 %, BPA 7,584 DT) ; 2e titre le plus liquide ; hausse portée par les résultats et la revalorisation bancaire.",
    },
])
st.dataframe(anom, hide_index=True, width="stretch",
             column_config={"Lecture fondamentale": st.column_config.TextColumn(width="large")})
c.note("SOTET et AB entrent toutes deux dans le portefeuille Markowitz complet estimé sur 2023-2025 (sans information 2026). "
       "Une seule trajectoire réalisée ne constitue toutefois pas une règle généralisable.")

# ------------------------------------------------------------------ 3. Contrôles de robustesse
st.subheader("3. Contrôles anti-look-ahead et robustesse (Prompt 5)")
ctrl_path = SEL / "controles_robustesse.csv"
if ctrl_path.exists():
    cr = pd.read_csv(ctrl_path)
    nb_ok = int((cr.statut == "OK").sum())
    nb_al = int((cr.statut != "OK").sum())
    m1, m2, m3 = st.columns(3)
    m1.metric("Contrôles OK", f"{nb_ok} / {len(cr)}")
    m2.metric("Alertes documentées", f"{nb_al}", help="Biais du survivant et sensibilité au taux sans risque")
    m3.metric("Largeur médiane IC bootstrap", "4,36", help="1 000 rééchantillonnages sur les 209 séances OOS")

    cr_aff = cr.copy()
    cr_aff["statut"] = cr_aff["statut"].map({"OK": "✅ OK", "alerte": "⚠️ Alerte"}).fillna(cr_aff["statut"])
    st.dataframe(cr_aff.rename(columns={"controle": "Contrôle", "resultat": "Résultat mesuré", "statut": "Statut"}),
                 hide_index=True, width="stretch",
                 column_config={"Résultat mesuré": st.column_config.TextColumn(width="large")})
else:
    st.info("Exécutez `python src/controles_robustesse.py` pour afficher le tableau des contrôles.")
