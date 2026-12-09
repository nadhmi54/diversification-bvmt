import streamlit as st
import commun as c

c.page("Diversification non supervisée à la Bourse de Tunis",
       "Critique de Rebai et al. (2021) et réplication sur les données officielles de la BVMT, 2023-2026")

i = c.info()
col = st.columns(5)
col[0].metric("Séances", "960", help="Du 02/01/2023 au 03/11/2026")
col[1].metric("Titres analysés", f"{len(i)}", help="Sociétés encore cotées au 03/11/2026")
col[2].metric("Titres liquides", f"{int(i.liquide.sum())}", help="Échangés au moins 60 % des séances")
col[3].metric("Opérations sur titres corrigées", "228")
col[4].metric("Taux sans risque", "6,77 %", help="TMM d'octobre 2026 (7 %) en taux continu")

st.subheader("La question")
c.note("Peut-on <b>diversifier</b> un portefeuille à la Bourse de Tunis en <b>regroupant les actions qui se ressemblent</b> "
       "(k-means) et en <b>repérant les actions anormales</b> (Isolation Forest) ? L'article de Rebai et al. (2021) répond oui. "
       "Nous refaisons l'étude sur des données récentes et officielles, en vérifiant chaque choix.")

st.subheader("Les étapes")
etapes = [
    ("1. Données", "Sources officielles BVMT, prix corrigés des opérations sur titres", "pages/1_Données.py"),
    ("2. Paramètres", "7 features par titre ; version à 5 features sans redondance", "pages/2_Paramètres.py"),
    ("3. Markowitz", "Variance minimale, Sharpe maximal, frontière efficiente", "pages/3_Markowitz.py"),
    ("4. Segmentation", "k-means dans 4 espaces, choix de k par 4 critères", "pages/4_Segmentation.py"),
    ("5. Anomalies", "Isolation Forest, stabilité, nature de chaque anomalie", "pages/5_Anomalies.py"),
    ("6. Fiche titre", "Profil complet d'une action : features, clusters, anomalies, cours", "pages/6_Fiche_titre.py"),
    ("7. Sélection N", "Top-N, seuil, glouton, tirages aléatoires (train 2023-2025, test 2026)", "pages/7_Sélection_Markowitz.py"),
    ("8. Comparaison", "Extension A : médoïdes k=3, HRP, 1/N, poids statiques et rééquilibrés", "pages/8_Comparaison.py"),
    ("9. Secteurs & Robustesse", "Secteurs ICB, comptes SOTET/AB et 7 contrôles anti-look-ahead", "pages/9_Secteurs_et_Robustesse.py"),
]
cols = st.columns(3)
for idx_e, (titre_e, desc_e, page_e) in enumerate(etapes):
    with cols[idx_e % 3]:
        st.page_link(page_e, label=f"**{titre_e}**", icon="📊")
        st.caption(desc_e)

st.subheader("Verdict hors échantillon (Extension A · test 2026)")
kpis = st.columns(4)
kpis[0].metric("Markowitz complet (OOS)", "3,83 / 3,77", help="Sharpe OOS 75 titres / 57 liquides (rééquilibrage quotidien)")
kpis[1].metric("1/N équipondéré (OOS)", "3,82 / 3,54", help="Sharpe OOS 75 titres / 57 liquides")
kpis[2].metric("HRP López de Prado (OOS)", "3,46 / 3,56", help="Turnover réduit (110 % vs 162 % sur 75 titres)")
kpis[3].metric("Clusters k=3 EW (OOS)", "−0,66 / 3,28", help="PLTU pénalise les 75 titres ; sous-performe même sur 57 liquides")

st.subheader("Ce qu'il faut retenir")
a, b = st.columns(2)
with a:
    c.note("<b>Les groupes ne suivent pas les secteurs.</b> Avec 7 ou 5 features, k-means trouve 3 groupes : "
           "les titres liquides et liés au marché (dont les banques sauf BTE), les titres volatils et peu liés au marché, "
           "et PLTU seule. La structure reste faible (silhouette inférieure à 0,5).")
    c.note("<b>Le Sharpe de 4,93 n'est pas une performance réalisable</b> : il est calculé sur les mêmes données que l'optimisation, "
           "dans un marché très haussier. La variance minimale est piégée par PLTU, presque jamais échangée.")
with b:
    c.note("<b>La plupart des anomalies sont de l'illiquidité.</b> PLTU, SIMPA et BHASS sont signalées parce que leur prix "
           "ne bouge presque jamais. SOTET et AB sont de vrais extrêmes de performance, justifiés par les comptes 2025 et les communiqués 2026. "
           "Aucune anomalie n'est présentée comme une société en difficulté.")
    c.note("<b>Hors échantillon (2026)</b> : réduire Markowitz à 10 ou 20 titres dégrade le Sharpe, le portefeuille « un titre par cluster » "
           "sous-performe (Sharpe OOS −0,66 sur 75 titres, 3,28 sur 57 liquides en rééquilibrage quotidien), et 1/N fait presque aussi bien que Markowitz complet.")

st.subheader("Comment utiliser l'interface")
st.markdown("""
- Le menu à gauche donne une page par étape, plus une **fiche par titre**.
- Par défaut, chaque page affiche **les résultats du projet** : ce sont les mêmes chiffres que dans les notebooks et la présentation.
- Les réglages (k, taux de contamination, taux sans risque, titres liquides seulement) permettent d'**explorer**. Quand un réglage s'écarte du projet, la page le signale.
""")
st.caption("Les calculs reprennent exactement ceux des notebooks S3, S4 et S4b ; le script app/verifier_coherence.py le contrôle (21 contrôles).")
