import streamlit as st

import commun as c

c.page("Diversification non supervisée à la Bourse de Tunis",
       "Critique de Rebai et al. (2021) et réplication sur les données officielles de la BVMT, 2023-2026")

i = c.info()
col = st.columns(3)
col[0].metric("Séances", "960", help="Du 02/01/2023 au 03/11/2026")
col[1].metric("Titres analysés", f"{len(i)}", help="Sociétés encore cotées au 03/11/2026")
col[2].metric("Titres liquides", f"{int(i.liquide.sum())}", help="Échangés au moins 60 % des séances")
col2 = st.columns(2)
col2[0].metric("Opérations sur titres corrigées", "228")
col2[1].metric("Taux sans risque", "6,77 %", help="TMM d'octobre 2026 (7 %) en taux continu")

st.subheader("La question")
c.note("Peut-on <b>diversifier</b> un portefeuille à la Bourse de Tunis en <b>regroupant les actions qui se ressemblent</b> "
       "(k-means) et en <b>repérant les actions anormales</b> (Isolation Forest) ? L'article de Rebai et al. (2021) répond oui. "
       "Nous refaisons l'étude sur des données récentes et officielles, en vérifiant chaque choix.")

st.subheader("Le plan : sept étapes")
etapes = [
    ("Article", "L'idée de Rebai et al. (2021), ses données, sa méthode, ses résultats et ses limites. "
                "Rapport, partie I.", [("Article", "pages/0_Article.py")]),
    ("Nos données", "Sources officielles BVMT, prix corrigés des opérations sur titres, 75 titres dont 57 liquides.",
     [("Données", "pages/1_Données.py")]),
    ("Paramètres", "7 features par titre, puis 5 features sans redondance pour le contrôle de robustesse.",
     [("Paramètres", "pages/2_Paramètres.py")]),
    ("Markowitz", "Variance minimale, Sharpe maximal et frontière efficiente sur nos données.",
     [("Markowitz", "pages/3_Markowitz.py")]),
    ("Segmentation et anomalies", "k-means dans plusieurs espaces, choix de k par quatre critères, Isolation Forest "
                                  "et fiche par titre.",
     [("Segmentation", "pages/4_Segmentation.py"), ("Anomalies", "pages/5_Anomalies.py"),
      ("Fiche titre", "pages/6_Fiche_titre.py")]),
    ("Portefeuilles", "Markowitz classique (moyenne de 500 tirages sur 74 titres), clustering k=2 seul, "
                      "puis combinaison des deux.", [("Portefeuilles", "pages/7_Portefeuilles.py")]),
    ("Extension A", "La règle « un titre par cluster » testée hors échantillon (train 2023-2025, test 2026), "
                    "comparée à 1/N et au HRP, puis lecture sectorielle et robustesse.",
     [("Comparaison", "pages/8_Comparaison.py"), ("Secteurs", "pages/9_Secteurs_et_Robustesse.py")]),
]
cols = st.columns(2)
for idx_e, (titre_e, desc_e, pages_e) in enumerate(etapes):
    with cols[idx_e % len(cols)]:
        st.markdown(f"**{idx_e + 1}. {titre_e}**")
        st.caption(desc_e)
        for libelle_e, page_e in pages_e:
            st.page_link(page_e, label=libelle_e, icon="📊")

st.subheader("Markowitz : la référence")
mk = st.columns(2)
mk[0].metric("500 tirages · 74 titres", "3,29", help="Sharpe OOS moyen sur 2026 ; portefeuille complet : 3,83")
mk[1].metric("500 tirages · 57 liquides", "3,36", help="Sharpe OOS moyen sur 2026 ; portefeuille complet : 3,77")
mk[0].metric("Optimum exact 2023-2026", "4,93 / 4,52", help="Sharpe maximal sur 74 titres / 57 liquides ; variance minimale : 1,33 / 1,96")
mk[1].metric("k=2 · 15 meilleurs par cluster", "4,74", help="Contre 4,93 sur 74 titres (4,40 contre 4,52 sur 57 liquides) ; variance minimale : 0,29 contre 1,33")
st.caption("La moyenne des 500 tirages est la référence de robustesse ; l'optimum exact sur l'univers complet sert de point "
           "de comparaison à la combinaison avec le clustering k=2. Les 500 tirages équilibrés entre clusters font moins bien "
           "que les tirages libres (3,48 contre 3,55, p = 0,004).")

st.subheader("Extension A : verdict hors échantillon (test 2026)")
kpis = st.columns(2)
kpis[0].metric("Markowitz complet", "3,83 / 3,77", help="Sharpe OOS 75 titres / 57 liquides, rééquilibrage quotidien")
kpis[1].metric("1/N équipondéré", "3,82 / 3,54", help="Sharpe OOS 75 titres / 57 liquides")
kpis[0].metric("HRP López de Prado", "3,46 / 3,56", help="Turnover plus faible que 1/N (110 % contre 162 % sur 75 titres)")
kpis[1].metric("Un titre par cluster (EW)", "−0,66 / 3,28", help="75 titres / 57 liquides ; PLTU, seul dans son cluster, est forcé dans le portefeuille")
st.caption("Poids estimés sur 2023-2025, puis figés et appliqués à 2026. Performances brutes de frais ; le test ne compte "
           "que 209 séances et un seul régime de marché.")

st.subheader("Ce qu'il faut retenir")
c.note("<b>Les groupes ne suivent pas les secteurs.</b> Les clusters séparent les profils de liquidité, de volatilité et de "
       "sensibilité au marché ; l'indépendance vis-à-vis des secteurs ICB n'est pas rejetée (V de Cramér 0,24, p de 0,40 à 0,60). "
       "La structure reste faible (silhouette 0,36 pour k=2, inférieure à 0,5).")
c.note("<b>Le Sharpe de 4,93 n'est pas une performance réalisable</b> : il est calculé sur les mêmes données que l'optimisation, "
       "dans un marché très haussier. Répétée sur 500 sous-univers, la même optimisation ne conserve en moyenne que 3,29 de Sharpe "
       "hors échantillon sur 74 titres (3,36 sur 57 liquides). Le clustering k=2 n'améliore pas Markowitz : 4,74 contre 4,93 avec "
       "les 15 meilleurs titres de chaque cluster, et la variance minimale tombe de 1,33 à 0,29.")
c.note("<b>La plupart des anomalies sont de l'illiquidité.</b> PLTU, SIMPA et BHASS sont signalées parce que leur prix ne bouge "
       "presque jamais. SOTET et AB sont de vrais extrêmes de performance, justifiés par les comptes 2025 et les communiqués 2026, "
       "mais surtout par une revalorisation de multiples. Aucune anomalie n'est présentée comme une société en difficulté.")
c.note("<b>L'Extension A échoue hors échantillon.</b> Le portefeuille « un titre par cluster » obtient −0,66 de Sharpe sur 75 titres "
       "(3,28 sur 57 liquides), contre 3,83 et 3,77 pour Markowitz complet. Sur 75 titres, le singleton PLTU ruine le portefeuille ; "
       "sur 57 liquides, Markowitz sur les trois médoïdes se concentre sur SOTUV et tombe à 1,82. Le HRP fait presque aussi bien que 1/N "
       "avec un turnover plus faible, mais ne bat pas Markowitz sur cette période.")

st.subheader("Comment utiliser l'interface")
st.markdown("""
- Le menu à gauche donne une page par thème, plus une **fiche par titre**.
- Par défaut, chaque page affiche **les résultats du projet** : ce sont les mêmes chiffres que dans le rapport et la présentation.
- Les réglages (k, taux de contamination, taux sans risque, titres liquides seulement) permettent d'**explorer**. Quand un réglage s'écarte du projet, la page le signale.
""")
st.caption("Les pages reprennent les sorties des notebooks S3, S4 et S4b et des scripts des sections 18 à 21 ; "
           "le script app/verifier_coherence.py contrôle les 21 résultats des notebooks.")

st.subheader("Livrables")
st.caption("Les documents finaux de la soutenance, dans leur version déposée.")
LIVRABLES = [
    ("Rapport complet", "PDF · 39 pages, annexe IA incluse", "reports/rapport/rapport.pdf", "application/pdf"),
    ("Présentation", "PPTX · 31 diapositives", "reports/Presentation_BVMT.pptx",
     "application/vnd.openxmlformats-officedocument.presentationml.presentation"),
    ("Guide de soutenance", "PDF · 11 pages, 10 sections et Q&A jury", "reports/Guide_Complet_Soutenance_BVMT.pdf",
     "application/pdf"),
    ("Texte oral", "PDF · 31 diapositives, 19 min 40 s", "reports/Pitch_Presentation_BVMT.pdf", "application/pdf"),
]


@st.cache_data(show_spinner=False)
def _lire_livrable(chemin: str) -> bytes | None:
    fichier = c.RACINE / chemin
    return fichier.read_bytes() if fichier.is_file() else None


cols = st.columns(2)
for idx_l, (titre_l, detail_l, chemin_l, mime_l) in enumerate(LIVRABLES):
    contenu = _lire_livrable(chemin_l)
    with cols[idx_l % len(cols)]:
        st.markdown(f"**{titre_l}**")
        st.caption(detail_l)
        if contenu is None:
            st.caption("Fichier absent du dépôt.")
        else:
            st.download_button(
                f"Télécharger · {chemin_l.rsplit('/', 1)[-1]}",
                contenu,
                file_name=chemin_l.rsplit('/', 1)[-1],
                mime=mime_l,
                key=f"livrable_{idx_l}",
            )
