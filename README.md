# Diversification par apprentissage non supervisé sur la BVMT

Projet Math en assurance et finance — 5INFINI, ESPRIT, A.U. 2026-2027.

Le projet reprend, critique et prolonge l'article de Rebai, Boukhris, Ncib et Ben Lasmar (2021),
*Unsupervised Learning Diversification Applied on the Tunisian Stock Market Before and During the Covid-19 Crisis*.
Données : actions cotées à la Bourse de Tunis du **02/01/2023 au 03/11/2026** (extraction du 04/11/2026),
uniquement à partir de **sources officielles** de la Bourse (archives annuelles 2023-2025, bulletins officiels quotidiens 2026).

## Avancement

| Séance | Contenu | Où |
|---|---|---|
| S1 | Analyse critique de l'article de référence | `reports/rapport/rapport.pdf` (`rapport_complet.tex`, §2–8) |
| S2 | Collecte, nettoyage, opérations sur titres, filtres, note qualité | `src/`, `data/processed/`, `reports/note_qualite_donnees.md` |
| S3 | 7 features par titre, covariance, Markowitz (variance minimale, Sharpe maximal, frontière) | `notebooks/S3_features_markowitz.ipynb`, `data/s3/`, `reports/S3_Features_Markowitz_BVMT.pdf` |
| S4 | Standardisation, ACP, k-means (3 espaces), Isolation Forest, interprétation, comparaison 75 / 57 titres | `notebooks/S4_segmentation_anomalies.ipynb`, `data/processed/s4/` |
| S4b | Même démarche avec 5 features (kurtosis et VaR retirés : corrélations 0,92 et 0,89 avec skewness et CVaR) ; comparaison avec la S4 | `notebooks/S4b_segmentation_5_features.ipynb`, `data/processed/s4_5f/` |
| S3 + S4 | Les trois notebooks réunis en un seul, dans l'ordre d'exécution (résultats identiques) | `notebooks/S3_S4_complet.ipynb` |
| Notebook complet | Tout le projet en un seul notebook exécutable : données collectées, features, Markowitz, segmentation et anomalies, 500 tirages, clustering $k=2$, combinaison et Extension A ; **les 19 figures du rapport** recalculées avec le même code de tracé (`src/figures_rapport.py`), 31 tableaux et 32 contrôles chiffrés contre le rapport, sorties enregistrées dans le fichier | `notebooks/analyse_complete_bvmt.ipynb` |
| Markowitz classique | Référence = moyenne de 500 sous-univers tirés au hasard sur 74 titres : dispersion et centiles ; apprentissage 2023-2025, test 2026 | `src/markowitz_monte_carlo.py`, `reports/comparaison_markowitz_clusters/` |
| S5 / Extension A | Portefeuille « un titre par cluster » recalculé sur le train, HRP, Sortino, turnover, lecture sectorielle, anomalies liquides | `src/extension_a.py`, `reports/extension_a/` |
| Comparaison Markowitz vs clustering | Médoïdes k=3 recalculés sur le train, comparaison équitable avec Markowitz ; sorties détaillées | `src/portefeuille_k3.py`, `reports/comparaison_markowitz_clusters/` |
| Interface | Application Streamlit complète (10 pages : Article, données → Extension A, secteurs ICB et robustesse) | `app/` |
| Livrables finaux | Rapport LaTeX/PDF (39 p., annexe IA), présentation 31 diapos, guide LaTeX/PDF par tâche (11 p.) et texte oral 31 diapos | `reports/rapport/rapport.pdf`, `reports/Presentation_BVMT.pptx`, `reports/Guide_Complet_Soutenance_BVMT.pdf`, `reports/Pitch_Presentation_BVMT.pdf` |

## Structure

```
src/                     collecte, bulletins PDF, construction du dataset (S2) ; sélection Markowitz, Extension A, synthèse IS/OOS, robustesse et génération PPTX
notebooks/               S3, S4, S4b, le notebook réuni S3_S4_complet et le notebook complet analyse_complete_bvmt, exécutables de bout en bout (chemins relatifs, graine fixe)
data/raw/                données brutes — NON versionnées (voir ci-dessous), sauf manifeste_bulletins.csv
data/interim/            extractions intermédiaires des bulletins 2026
data/processed/          jeu de données de la S2 ; sorties de la S4 dans data/processed/s4/, de la S4b dans data/processed/s4_5f/
data/s3/                 sorties de la S3
reports/comparaison_markowitz_clusters/   sélection du nombre de titres de Markowitz et clusters k=3 train-only (CSV, figures, contrôles)
reports/extension_a/     Extension A : clusters, médoïdes, HRP, secteurs, métriques IS/OOS et figures
reports/rapport/         rapport LaTeX (rapport_complet.tex, fichier unique pour Overleaf ; rapport.pdf 39 p. ; figures/, annexes/)
app/                     interface Streamlit (Accueil.py, 9 pages/, commun.py, verifier_coherence.py)
reports/                 note qualité (S2), rapport S3, Presentation_BVMT.pptx, Pitch_Presentation_BVMT.pdf/.tex, Guide_Complet_Soutenance_BVMT.pdf/.tex
reports/archives/        anciennes sources conservées pour l'historique (pitch non-v5, base v3 du générateur de slides)
```

## Reproduire

```bash
pip install -r requirements.txt

# S2 — données (les données brutes ne sont pas dans le dépôt : on les retélécharge)
python src/collecte.py                                    # -> data/raw/  (sources officielles BVMT)
python src/parse_bulletins.py data/raw/bulletins/pdf      # -> data/interim/bulletins_2026.csv  (~3 min)
python src/parse_tunindex_bulletins.py                    # -> data/interim/tunindex_2026.csv
python src/build_dataset.py                               # -> data/processed/*

# S3 et S4 — à lancer depuis le dossier notebooks/
jupyter nbconvert --to notebook --execute --inplace notebooks/S3_features_markowitz.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/S4_segmentation_anomalies.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/S4b_segmentation_5_features.ipynb

# ou tout d'un coup (S3 + S4 + S4b)
jupyter nbconvert --to notebook --execute --inplace notebooks/S3_S4_complet.ipynb

# Notebook complet : données -> Extension A (≈ 10 min, 500 tirages inclus)
jupyter nbconvert --to notebook --execute --inplace notebooks/analyse_complete_bvmt.ipynb

# Markowitz avec sélection de titres (≈ 30 s) — depuis la racine du projet
python src/markowitz_selection.py                         # -> reports/comparaison_markowitz_clusters/

# Markowitz classique : 500 sous-univers tirés au hasard (≈ 3 min)
python src/markowitz_monte_carlo.py                       # -> simulations_markowitz.csv, synthese_simulations_markowitz.csv, simulations_markowitz.png

# Extension A : clusters train-only, HRP, secteurs, drawdown (~ 20 s)
python src/extension_a.py                                 # -> reports/extension_a/

# Comparaison Markowitz vs clustering : médoïdes k=3 au format détaillé (~ 10 s)
python src/portefeuille_k3.py                             # -> reports/comparaison_markowitz_clusters/clusters_train_*.csv

# Synthèse IS/OOS (prompts 3-4) : poids statiques, figures, Excel (~ 10 s)
python src/comparaison_finale.py                          # -> reports/comparaison_markowitz_clusters/

# Contrôles anti-look-ahead et robustesse (prompt 5, ~ 30 s)
python src/controles_robustesse.py                        # -> controles_robustesse.csv, note_robustesse.md

# Markowitz combiné au clustering k=2 : top 15 titres par cluster puis Markowitz (en échantillon 2023-2026)
python src/markowitz_clustering_k2_top.py                 # -> reports/Markowitz_Clustering_k2_Top_2023_2026.xlsx

# Markowitz combiné au clustering k=2 : 500 tirages équilibrés contre 500 tirages libres (en échantillon)
python src/simulations_clustering_k2.py                   # -> reports/Clustering_k2_vs_Markowitz_2023_2026.xlsx

# tableaux du rapport — depuis reports/rapport/
python gen_tables.py                                      # -> reports/rapport/annexes/tab_*.tex
python gen_tables_selection.py                            # -> reports/rapport/annexes/tab_sel_*.tex
python gen_tables_extension.py                            # -> reports/rapport/annexes/tab_ext_a_*.tex

# présentation PowerPoint complète (31 slides) - depuis la racine du projet
python src/ajouter_slides_extension.py                    # -> reports/Presentation_BVMT.pptx

# guide de soutenance : source LaTeX puis PDF (11 pages, aligné rapport 39 p. / présentation 31 diapos)
python src/generer_guide_latex.py                         # -> reports/Guide_Complet_Soutenance_BVMT.tex
pdflatex -output-directory=reports reports/Guide_Complet_Soutenance_BVMT.tex
pdflatex -output-directory=reports reports/Guide_Complet_Soutenance_BVMT.tex

# texte oral : source LaTeX puis PDF (31 diapos, ~19 min 40 s)
pdflatex -output-directory=reports reports/Pitch_Presentation_BVMT.tex
pdflatex -output-directory=reports reports/Pitch_Presentation_BVMT.tex

# variante historique du guide (reportlab, 12 pages)
python src/generer_guide_soutenance.py                    # -> reports/Guide_Complet_Soutenance_BVMT.pdf
```

## Markowitz classique : 500 tirages et moyenne (74 titres)

La référence Markowitz n'est pas une optimisation unique : c'est la moyenne de 500 tirages sur l'univers de comparaison de 74 titres (57 liquides), sans PLTU.
Pour tester la dépendance au choix des titres, 500 sous-univers de même
taille que le portefeuille complet (35 et 32 titres pour le Sharpe maximal ; 66 et 54 pour la variance minimale)
sont tirés au hasard (graine 42), optimisés sur 2023-2025 puis évalués en 2026, avec rééquilibrage quotidien.
Le Sharpe OOS moyen vaut 3,29 (74 titres, Sharpe), 3,73 (74, variance), 3,36 (57, Sharpe) et 3,72 (57, variance).
Le portefeuille complet reste au-dessus de la moyenne mais seulement au 78e/74e centile (Sharpe) et au
59e/55e centile (variance) : 22 % à 26 % des tirages font mieux en Sharpe, 41 % à 45 % en variance. Le portefeuille des poids moyens obtient
3,73 / 3,85 / 3,64 / 3,75. La dispersion est bien plus forte pour le Sharpe maximal (écart-type 0,65 et 0,61) que
pour la variance minimale (0,27 et 0,15). Sorties : `simulations_markowitz.csv`,
`synthese_simulations_markowitz.csv`, `simulations_markowitz.png`.

## S5 / Extension A : Markowitz vs clustering

Question : l'idée de l'article — un titre par groupe — fait-elle mieux qu'un Markowitz classique ?
Protocole strict : apprentissage 2023-2025, test 2026 ; les 5 features (rendement, volatilité, skewness,
CVaR 95 %, bêta), la standardisation et le k-means ($k=3$, k-means++, 50 départs, graine 42) sont estimés
sur le train uniquement. Le médoïde d'un cluster est le titre le plus proche du centre (distance euclidienne
dans l'espace standardisé). Le portefeuille met 1/3 sur les 3 médoïdes.

**Scripts et sorties**

| Élément | Chemin |
|---|---|
| Analyse Extension A (clusters, HRP, secteurs, drawdown) | `src/extension_a.py` → `reports/extension_a/` |
| Médoïdes k=3 au format détaillé | `src/portefeuille_k3.py` → `reports/comparaison_markowitz_clusters/` |
| Synthèse IS/OOS (prompt 3) | `src/comparaison_finale.py` → `synthese_IS_OOS.csv`, `sharpe_IS_OOS_75.png`, `sharpe_IS_OOS_57.png`, `valeur_OOS_2026.png`, `comparaison_markowitz_clusters.xlsx` |
| Extension A à poids statiques (prompt 4) | `src/comparaison_finale.py` → `extension_A_train_2023_2025_test_2026.csv`, `drawdown_OOS_2026.png` |
| Contrôles et note de robustesse (prompt 5) | `src/controles_robustesse.py` → `controles_robustesse.csv`, `note_robustesse.md` |
| Markowitz classique : 500 tirages et moyenne | `src/markowitz_monte_carlo.py` → `simulations_markowitz.csv`, `synthese_simulations_markowitz.csv`, `simulations_markowitz.png` |
| Markowitz + clustering k=2 : top 15 par cluster | `src/markowitz_clustering_k2_top.py` → `reports/Markowitz_Clustering_k2_Top_2023_2026.xlsx` |
| Markowitz + clustering k=2 : 500 tirages équilibrés | `src/simulations_clustering_k2.py` → `reports/Clustering_k2_vs_Markowitz_2023_2026.xlsx` |
| Sections du rapport | `reports/rapport/rapport_complet.tex` (« Markowitz classique : 500 tirages et moyenne », « Clustering k=2 », « Markowitz combiné au clustering k=2 », puis « Extension A » avec « Synthèse IS/OOS ») |
| Présentation | `reports/Presentation_BVMT.pptx` (31 slides, alignées sur les sections 18 à 21 du rapport) |

Fichiers de la comparaison : `clusters_train_75.csv`, `clusters_train_57.csv`,
`portefeuille_cluster_75.csv`, `portefeuille_cluster_57.csv`, `metriques_cluster_IS_OOS.csv`
(dans `reports/comparaison_markowitz_clusters/`).

**Résultats (Sharpe OOS 2026)**

| Portefeuille | 75 titres | 57 liquides |
|---|---|---|
| Markowitz complet | 3,83 (35 titres) | 3,77 (32 titres) |
| Clusters EW (3 médoïdes) | −0,66 | 3,28 |
| Clusters Markowitz (mêmes 3 titres) | −0,52 (100 % UMED) | 1,82 (100 % SOTUV) |
| Clusters variance minimale | −3,45 | 2,89 |
| 1/N | 3,82 | 3,54 |
| HRP | 3,46 | 3,56 |
| Tunindex | 2,64 | 2,64 |

- Sur 75 titres, le cluster singleton PLTU ruine le portefeuille : PLTU est presque jamais échangé.
- Sur 57 liquides, l'équipondération des 3 médoïdes (ICF, SOTUV, MNP) fait 3,28, mais Markowitz sur ces
  mêmes 3 titres se concentre sur SOTUV et tombe à 1,82. Le clustering ne bat ni Markowitz complet ni 1/N.
- Les clusters ne sont pas des secteurs (V de Cramér 0,24 ; $p$ = 0,40 à 0,60).
- HRP est proche de 1/N avec un turnover plus faible ; SOTET et AB sont des anomalies liquides justifiées
  par les comptes 2025 et les communiqués 2026, pas par une simple illiquidité.

Interprétation : le problème vient du nombre de titres (3) et du choix des médoïdes, pas de l'optimisation
de Markowitz. Un portefeuille de trois titres centraux est trop fragile pour la BVMT.

**Markowitz combiné au clustering k=2 (en échantillon, 2023-2026).** Après le Markowitz classique et le
clustering k=2 (PLTU retiré, car isolé seul dans un troisième cluster), deux expériences mesurent l'apport
du clustering, sans découpage train/test : les chiffres sont donc en échantillon et mesurent la sélection,
pas la performance future.

- Sélectionner les 15 meilleurs titres de chaque cluster (30 titres), puis optimiser Markowitz, coûte du
  Sharpe : 4,74 contre 4,93 sur 74 titres et 4,40 contre 4,52 sur 57 liquides. La variance minimale
  s'effondre (0,29 contre 1,33 ; 1,42 contre 1,96), faute de largeur d'univers (30 candidats au lieu de
  62/51 titres actifs).
- 500 tirages de 15 titres par cluster font moins bien que 500 tirages libres de 30 titres : Sharpe moyen
  3,48 contre 3,55 sur 74 titres ($p$ = 0,004) et 3,55 contre 3,69 sur 57 liquides ($p$ < 0,001) ; la
  variance minimale passe de 1,22 à 1,12 et de 1,86 à 1,59. Les clusters étant de taille inégale (41/33 et
  34/23), imposer 50 % de chaque côté surpondère le petit cluster.

Conclusion : ni $k=3$ ni le choix des médoïdes ne sont en cause ; la contrainte de réduire l'univers et de
forcer une répartition entre groupes coûte de la performance.

**Deux conventions de rééquilibrage.** Le tableau ci-dessus rééquilibre chaque jour aux poids cibles. La
synthèse `synthese_IS_OOS.csv` (prompt 4) applique les mêmes poids **sans rééquilibrage** (poids statiques,
turnover nul). Les Sharpe OOS y sont légèrement différents : clusters EW 3,09 (57), Markowitz complet 3,91
(57) et 3,89 (75), 1/N 3,76 (57) et 4,04 (75), Tunindex 2,64. Le classement ne change pas : le clustering
ne bat ni Markowitz complet ni 1/N.

**Contrôles (prompt 5).** `controles_robustesse.csv` et `note_robustesse.md` : anti-look-ahead OK ; les 57
liquides recalculés avec la liquidité du train sont identiques ; le bootstrap du Sharpe OOS donne des
intervalles larges ; sans PLTU, les clusters EW des 75 titres remontent à 0,90 mais restent loin de Markowitz
et de 1/N ; la variante « 1/3 par cluster sur tous les membres » donne 3,53, ce qui montre que la règle
« un seul titre par cluster » est le point faible. Alertes : biais du survivant (10 sociétés non cotées
exclues) et sensibilité du classement au taux sans risque.

### Interface (Streamlit)

L'interface présente tout le projet dans le navigateur : article de Rebai et al. (idée, données, méthode, résultats,
limites), données, paramètres, Markowitz, segmentation, anomalies, fiche par titre, portefeuilles (500 tirages et
clustering k=2), comparaison Extension A (rééquilibrée et statique), secteurs ICB et robustesse.
Elle lit les sorties des notebooks (`data/processed/`, `data/s3/`) et des scripts (`reports/`) et refait les calculs
avec les mêmes paramètres (graine 42) : par défaut, elle affiche exactement les résultats du projet.

#### 1. Installer les dépendances (une seule fois)

Depuis le dossier du projet :

```powershell
cd "chemin\vers\diversification-bvmt"
python -m pip install -r requirements.txt
```

L'interface n'a besoin que de `pandas`, `numpy`, `scipy`, `scikit-learn`, `streamlit`, `plotly` et `openpyxl`. Si seule
l'installation de `jupyterlab` échoue sous Windows (erreur de chemin trop long), on peut l'ignorer : elle ne sert
pas à l'interface.

#### 2. Lancer l'interface

Toujours depuis le dossier du projet (pas depuis `app/`) :

```powershell
python -m streamlit run app/Accueil.py
```

Le navigateur s'ouvre sur <http://localhost:8501> (sinon, copier cette adresse dans Chrome ou Edge).
Au premier lancement, Streamlit peut demander une adresse e-mail : appuyer sur Entrée pour passer.

On utilise `python -m streamlit` plutôt que `streamlit` : avec le Python du Microsoft Store, la commande
`streamlit` seule n'est pas reconnue (elle n'est pas dans le PATH).

#### 3. Utiliser l'interface

| Page | Contenu | Réglages (barre de gauche) |
|---|---|---|
| Accueil | Chiffres clés, liens vers les 10 pages, verdict OOS Extension A et téléchargement des quatre livrables (rapport, présentation, guide, texte oral) | — |
| Article | Idée, données, 7 features, Markowitz de l'article, k-means et Isolation Forest, résultats, 5 limites | — |
| Données | Liquidité des 75 titres ; cours brut et ajusté d'un titre avec ses opérations sur titres | choix du titre |
| Paramètres | Tableau des 7 features, corrélations, passage à 5 features | Pearson / Spearman, feature affichée |
| Markowitz | Frontière efficiente interactive, poids du Sharpe maximal et de la variance minimale | taux sans risque, titres liquides seulement |
| Segmentation | Vote des 4 critères pour k, carte des groupes, profil de chaque groupe | espace (7F, 5F, ACP, RV), k, titres liquides seulement |
| Anomalies | Scores Isolation Forest, nature de chaque anomalie, stabilité sur 12 tests | espace, taux de contamination, titres liquides seulement |
| Fiche titre | Features en écarts-types, groupe dans chaque espace, anomalie ou non, cours | choix du titre |
| Portefeuilles | Markowitz classique (optimum exact et 500 tirages), clusters k=2, combinaison 15 titres par cluster | univers, objectif |
| Comparaison | Markowitz vs clustering : tableau IS/OOS, valeur cumulée et drawdown 2026 (rééquilibrés ou statiques), poids, médoïdes | univers, portefeuille de référence, convention |
| Secteurs et Robustesse | Composition sectorielle ICB ($V$ de Cramér), comptes SOTET/AB, 7 contrôles anti-look-ahead | univers |

- Avec les réglages par défaut, chaque page affiche les résultats du projet (bandeau vert).
- Quand un réglage s'écarte des choix du projet, la page l'indique (bandeau orange) : c'est de l'exploration.
- La première ouverture des pages Markowitz et Segmentation prend quelques secondes, ensuite c'est instantané.

#### 4. Arrêter l'interface

Dans le terminal, appuyer sur **Ctrl+C**.

#### 5. Vérifier la cohérence avec les notebooks (facultatif)

```powershell
python app/verifier_coherence.py
```

Résultat attendu : `21/21 contrôles réussis` (k retenus, groupes, scores Isolation Forest et signalements identiques
à la S4 et à la S4b ; Sharpe 4,93, poids et meilleur portefeuille aléatoire identiques à la S3).

#### En cas de problème

| Message | Solution |
|---|---|
| `streamlit n'est pas reconnu` | utiliser `python -m streamlit run app/Accueil.py` |
| `No module named streamlit` (ou `plotly`, `sklearn`) | `python -m pip install streamlit plotly scikit-learn` |
| `File does not exist: app/Accueil.py` | se placer dans le dossier du projet, pas dans `app/` |
| `FileNotFoundError` sur un fichier de `data/` | exécuter d'abord les notebooks (S3, S4, S4b) pour produire leurs sorties |
| Le port 8501 est déjà utilisé | `python -m streamlit run app/Accueil.py --server.port 8502` |

#### Organisation du code

```
app/
  Accueil.py               page d'accueil (point d'entrée)
  commun.py                chargement des données et calculs partagés (Markowitz, k-means, Isolation Forest)
  verifier_coherence.py    contrôle : l'interface redonne les résultats des notebooks
  pages/                   une page par étape (Article, Données, Paramètres, Markowitz, Segmentation, Anomalies, Fiche titre, Portefeuilles, Comparaison, Secteurs et Robustesse)
.streamlit/config.toml     couleurs de l'interface
```

`src/unpack_bulletins.py` ne sert que pour les paquets `.bin` produits par la collecte initiale faite depuis un navigateur.
La liste exacte des 209 bulletins utilisés (URL, taille, date d'extraction) est dans `data/raw/bulletins/manifeste_bulletins.csv`.

## Choix principaux

- **Univers** : 75 actions cotées au 03/11/2026, dont 57 liquides (au moins 60 % de séances avec une transaction).
  Les résultats sont donnés sur les 75 titres et sur les 57 titres liquides.
- **Opérations sur titres** : neutralisées par le cours de référence officiel (dividendes, attributions gratuites, divisions).
- **Rendements** : logarithmiques journaliers ; features et covariance annualisées (× 252).
- **Taux sans risque** : TMM d'octobre 2026 (7 %), converti en taux continu ln(1,07) = 6,77 %.
- **Limites connues** : volumes 2026 non publiés dans les bulletins ; biais du survivant (10 sociétés radiées depuis 2023
  hors univers) ; test hors échantillon sur une seule fenêtre de 10 mois (209 séances haussières en 2026), sans frais de transaction.

## Usage de l'IA générative

Une partie du code et de la rédaction a été produite avec l'aide d'un assistant IA. Cet usage est déclaré
en annexe du rapport, conformément au cahier des charges.
