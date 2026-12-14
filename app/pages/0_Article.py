"""Page Article : l'idée de Rebai et al. (2021), ses données, sa méthode, ses résultats et ses limites.

Alignée sur la partie I du rapport (sections « Objectif de l'article » à « Limites de l'article »)
et sur les diapositives 3 à 9 de la présentation. Aucun calcul : la page résume et critique l'article.
"""
import pandas as pd
import streamlit as st

import commun as c

c.page("Article : Rebai et al. (2021)",
       "L'idée, les données, la méthode, les résultats et les limites de l'article · rapport, partie I · diapositives 3 à 9")

st.subheader("L'idée : diversifier, c'est segmenter")
col = st.columns(2)
col[0].metric("Sociétés cotées", "≈ 85", help="Marché boursier tunisien, 12 secteurs")
col[1].metric("Séances avant le Covid", "310", help="De mars 2019 à mars 2020 ; période « pendant » jusqu'à décembre 2020")
col2 = st.columns(2)
col2[0].metric("Groupes k-means", "7", help="k choisi avec la silhouette, Calinski-Harabasz et la méthode du coude")
col2[1].metric("Sharpe maximal de l'article", "4,01 → 4,86", help="Avant le Covid, puis pendant le Covid")
c.note("Rebai, Boukhris, Ncib et Ben Lasmar (2021) étudient la Bourse de Tunis avant et pendant le Covid-19. "
       "Leur idée : si l'on sait <b>regrouper les actions qui se ressemblent</b>, il suffit de choisir des actions dans "
       "des groupes différents pour diversifier. Ils posent deux questions : l'apprentissage non supervisé peut-il "
       "<b>regrouper</b> les actions semblables, et <b>repérer les actions anormales</b> ? L'approche est présentée "
       "comme une alternative plus légère à l'optimisation de portefeuille classique.")

st.subheader("Les données de l'article")
d = pd.DataFrame({
    "Élément": ["Sociétés", "Secteurs", "Période", "Source", "Prix retenus"],
    "Article": ["≈ 85 sociétés cotées", "12 secteurs", "Mars 2019 → décembre 2020", "investing.com", "Clôture seule"],
    "Pourquoi": ["Univers large, proche de la BVMT", "Lecture sectorielle des groupes",
                 "310 séances avant ; 9 mois", "Site non officiel, sans date",
                 "Les 4 prix du jour corrélés à 0,99"],
})
st.dataframe(d, hide_index=True, width="stretch",
             column_config={"Élément": st.column_config.TextColumn(width="small"),
                            "Article": st.column_config.TextColumn(width="medium"),
                            "Pourquoi": st.column_config.TextColumn(width="medium")})
st.caption("Deux périodes de longueurs très différentes : les estimations de VaR et de kurtosis sur quelques mois sont bruitées.")

st.subheader("Les sept features et leur calcul")
f = pd.DataFrame({
    "Feature": ["Rendement", "Volatilité", "Skewness", "Kurtosis", "VaR 95 %", "CVaR 95 %", "Bêta"],
    "Ce qu'elle mesure": ["Gain moyen annualisé", "Dispersion annualisée", "Asymétrie de la distribution",
                          "Épaisseur des queues", "Perte des 5 % pires jours", "Perte moyenne des jours extrêmes",
                          "Sensibilité au marché"],
    "Calcul": ["252 × r̄", "√252 × s", "(1/T) Σ((r − r̄)/s)³", "(1/T) Σ((r − r̄)/s)⁴ − 3",
               "q₅%(r)", "E[r | r ≤ VaR]", "Cov(r, rM) / Var(rM)"],
})
st.dataframe(f, hide_index=True, width="stretch",
             column_config={"Feature": st.column_config.TextColumn(width="small"),
                            "Ce qu'elle mesure": st.column_config.TextColumn(width="medium"),
                            "Calcul": st.column_config.TextColumn(width="medium")})
st.caption("Rendement journalier simple de l'article : R_t = (P_t − P_{t−1}) / P_{t−1} (équation 6). "
           "Chaque action devient un point dans un espace à sept dimensions.")

st.subheader("Markowitz dans l'article")
m = pd.DataFrame({
    "Portefeuille": ["Sharpe maximal", "Sharpe maximal", "Variance min.", "Variance min."],
    "Période": ["Avant le Covid", "Pendant le Covid", "Avant le Covid", "Pendant le Covid"],
    "Rendement": ["39,9 %", "90,1 %", "32,0 %", "37,3 %"],
    "Volatilité": ["10,0 %", "18,5 %", "8,3 %", "11,8 %"],
    "Sharpe": ["4,01", "4,86", "—", "—"],
})
st.dataframe(m, hide_index=True, width="stretch",
             column_config={"Portefeuille": st.column_config.TextColumn(width="medium"),
                            "Période": st.column_config.TextColumn(width="medium"),
                            "Rendement": st.column_config.TextColumn(width="small"),
                            "Volatilité": st.column_config.TextColumn(width="small"),
                            "Sharpe": st.column_config.TextColumn(width="small")})
c.note("La frontière efficiente est construite en <b>simulant 100 000 portefeuilles au hasard</b> (figures 1 à 4). "
       "Des Sharpe de 4 à 5 sont exceptionnellement élevés pour un marché réel : nous y revenons dans les limites.")

st.subheader("Segmentation et anomalies : la méthode")
e = st.columns(3)
e[0].markdown("**1. Features**\n\n7 paramètres par action. Deux espaces : le plan rendement-volatilité seul, ou toutes "
              "les features après ACP (51 à 55 % de la variance expliquée).")
e[1].markdown("**2. K-means**\n\nk = 7 groupes, choisi avec la silhouette, l'indice de Calinski-Harabasz et la méthode "
              "du coude (figures 11 à 13).")
e[2].markdown("**3. Isolation Forest**\n\n5 % de contamination. Un titre atypique s'isole en peu de coupures aléatoires.")
c.note("K-means forme des groupes ; Isolation Forest repère les cas qui ne ressemblent à aucun autre. "
       "Les deux outils répondent aux deux questions de l'article.")

st.subheader("Ce que l'article a trouvé")
r = st.columns(2)
with r[0]:
    st.markdown("**Clusters**")
    st.markdown("- Une forme en **triangle** dans le plan rendement-volatilité (figure 15).\n"
                "- Les banques tombent dans un même groupe, **sauf UBCI**.")
with r[1]:
    st.markdown("**Anomalies (Isolation Forest)**")
    st.markdown("- Avant le Covid : **MIP, STEQ, ELBEN, SITX, AST**.\n"
                "- Pendant le Covid : **SIMP, STEQ, ALKM, SITX, TINV**.")
t = pd.DataFrame({
    "Titre": ["STEQ", "AMS", "UADH"],
    "Événement de presse (ilboursa)": ["Radiée en janvier 2021", "Radiée en avril 2021", "Suspendue en mars 2021"],
    "Signalé par l'article": ["Oui, les deux périodes", "Non", "Non"],
})
st.dataframe(t, hide_index=True, width="stretch")
c.note("Plusieurs titres signalés ont ensuite connu de vrais problèmes : les auteurs en concluent que la méthode fonctionne. "
       "Mais STEQ est le seul cas cité qui était aussi une anomalie de l'article ; AMS et UADH ne l'étaient pas.")

st.subheader("Les cinq limites")
limites = [
    ("Pas de preuve sur les portefeuilles",
     "Aucun portefeuille n'est construit à partir des clusters et il n'y a pas de test hors échantillon : "
     "l'idée de départ n'est jamais testée."),
    ("Features individuelles",
     "Les features décrivent chaque action seule, pas la façon dont les actions bougent ensemble. Or la "
     "diversification dépend des co-mouvements, donc de la covariance."),
    ("Chiffres peu réalistes",
     "Rendements de 31 à 90 % et Sharpe de 3 à 5 : le Sharpe vaut rendement divisé par volatilité, donc le taux "
     "sans risque est implicitement nul, sans être dit."),
    ("Choix k = 7 fragile",
     "Dans l'article lui-même, la silhouette est plus haute à k = 2 qu'à k = 7."),
    ("Étude non reproductible",
     "Données sans date d'extraction, sans code, prises sur un site non officiel : les résultats ne peuvent pas "
     "être refaits à l'identique."),
]
for i, (titre, texte) in enumerate(limites, 1):
    st.markdown(f"**{i}. {titre}.** {texte}")

with st.expander("Deux points demandés par le cahier des charges"):
    st.markdown("**L'argument de complexité.** L'article justifie l'apprentissage non supervisé par un coût plus faible "
                "que Markowitz : k-means en O(n²), inversion de la covariance en O(n³). Pour n = 85, inverser une matrice "
                "85 × 85 demande environ 6 × 10⁵ opérations, soit quelques millisecondes. Le vrai coût vient de la "
                "simulation de 100 000 portefeuilles, chacun en O(n²), soit environ 7 × 10⁸ opérations. Une optimisation "
                "quadratique exacte, comme la nôtre, évite cette simulation et donne une meilleure solution.")
    st.markdown("**CAPM ou Markowitz ?** La théorie de Markowitz est un problème d'*optimisation* : choisir des poids qui "
                "minimisent la variance pour un rendement donné, à partir de μ et Σ. Le CAPM est un modèle d'*équilibre* : "
                "il relie le rendement attendu d'un titre à son bêta et au taux sans risque. Le bêta vient du CAPM ; le "
                "ratio de Sharpe et la droite de marché supposent un taux sans risque explicite, que l'article ne donne pas.")
    st.markdown("**Cohérence des périodes.** Les deux périodes n'ont pas la même longueur (310 séances avant, environ "
                "neuf mois pendant). Les estimations de rendement, de volatilité, de VaR et de kurtosis sont très "
                "bruitées sur quelques mois, ce qui fragilise la comparaison entre les deux périodes.")

st.subheader("Ce que nous changeons")
chang = [
    ("Pas de portefeuille ni de test hors échantillon",
     "Markowitz exact, 500 tirages, clustering k = 2 puis Extension A testée sur 2026"),
    ("Features individuelles, sans covariance", "Covariance et optimisation sur les co-mouvements des titres"),
    ("Taux sans risque implicitement nul", "Taux sans risque explicite de 6,77 % en continu"),
    ("k = 7 choisi sur trois critères seulement", "Vote de quatre critères, k = 2 et k = 3 testés"),
    ("Données non reproductibles", "Données officielles BVMT, 228 opérations corrigées, code et dépôt Git"),
]
entete = st.columns(2)
entete[0].markdown("**Dans l'article**")
entete[1].markdown("**Dans notre travail**")
for avant, apres in chang:
    x, y = st.columns(2)
    x.markdown(f"- {avant}")
    y.markdown(f"- {apres}")
c.note("<b>À retenir.</b> L'article a une bonne idée, mais une preuve incomplète : il ne teste pas les portefeuilles, "
       "ne mesure pas la qualité de ses groupes et ne contrôle pas la liquidité des titres qu'il qualifie d'anormaux. "
       "Nous gardons l'idée et corrigeons le protocole.")

st.markdown("**Suite du parcours**")
p = st.columns(3)
with p[0]:
    st.page_link("pages/1_Données.py", label="Nos données", icon="📊")
with p[1]:
    st.page_link("pages/7_Portefeuilles.py", label="Portefeuilles", icon="📊")
with p[2]:
    st.page_link("pages/8_Comparaison.py", label="Extension A", icon="📊")
