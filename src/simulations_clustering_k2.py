"""Clustering k = 2 (sans PLTU) + portefeuilles Markowitz par simulations, comparés au tirage aléatoire.

Question : le clustering aide-t-il à construire un meilleur portefeuille que Markowitz seul ?

Méthode (même protocole que Markowitz_simulations_2023_2026, période 2023-2026) :

  1. On retire PLTU (titre quasi jamais échangé) ; univers = 74 titres, plus les 57 liquides.

  2. Clustering : 5 features par titre (rendement, volatilité, skewness, CVaR 95 %, beta),
     standardisées, puis k-means avec k = 2 (k-means++, 50 départs, graine 42).

  3. Deux familles de simulations, de N_SIM tirages chacune, de N_TITRES titres :
       - "Aléatoire"       : N_TITRES titres tirés au hasard dans l'univers (= Markowitz seul) ;
       - "Clustering k=2"  : N_TITRES/2 titres tirés au hasard dans CHAQUE cluster (diversification par groupes).

  4. Pour chaque tirage : Sharpe maximal et variance minimale (sans vente à découvert, rf = ln(1,07)).

  5. Moyenne sur les simulations (indicateurs et poids) puis comparaison avec un test de Welch.

  6. Rappel de l'idée de l'article : un titre par cluster = les 2 médoïdes (portefeuilles de contrôle).

Lancer depuis la racine du dépôt (diversification-bvmt) :

    python src/simulations_clustering_k2.py

Sortie : reports/Clustering_k2_vs_Markowitz_2023_2026.xlsx
"""

import numpy as np
import pandas as pd
from scipy import optimize, stats
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

# ----------------------------------------------------------------- paramètres

K = 2                   # nombre de clusters
N_TITRES = 30           # titres par simulation (15 par cluster pour la méthode clustering)
N_SIM = 500             # simulations par univers et par méthode
GRAINE = 42
RF = float(np.log(1.07))
JOURS = 252
SEUIL_ACTIF = 1e-4
EXCLUS = ["PLTU"]       # titres ignorés

RENDEMENTS = "data/s3/rendements_log_75.csv"
TUNINDEX   = "data/s3/tunindex_rendements.csv"
UNIVERS    = "data/processed/univers.csv"
SORTIE     = "reports/Clustering_k2_vs_Markowitz_2023_2026.xlsx"

FEATURES = ["Rendement", "Volatilite", "Skewness", "CVaR 95 %", "Beta"]

# ----------------------------------------------------------------- Markowitz

def var_min(S):
    n = len(S)
    if n == 1:
        return np.ones(1)
    r = optimize.minimize(
        lambda w: w @ S @ w, np.full(n, 1 / n), jac=lambda w: 2 * S @ w,
        bounds=[(0, 1)] * n,
        constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1,
                      "jac": lambda w: np.ones(n)}],
        method="SLSQP", options={"ftol": 1e-14, "maxiter": 1000})
    w = np.clip(r.x, 0, None)
    return w / w.sum()


def sharpe_max(mu, S, rf=RF):
    n = len(S)
    e = mu - rf
    if n == 1:
        return np.ones(1)
    if (e <= 0).all():
        w = np.zeros(n)
        w[np.argmax(e / np.sqrt(np.diag(S)))] = 1
        return w
    i0 = np.argmax(e / np.sqrt(np.diag(S)))
    y0 = np.zeros(n)
    y0[i0] = 1 / e[i0]
    r = optimize.minimize(
        lambda y: y @ S @ y, y0, jac=lambda y: 2 * S @ y,
        bounds=[(0, None)] * n,
        constraints=[{"type": "eq", "fun": lambda y: y @ e - 1,
                      "jac": lambda y: e}],
        method="SLSQP", options={"ftol": 1e-15, "maxiter": 2000})
    y = np.clip(r.x, 0, None)
    return y / y.sum()


def metriques(w, mu, S):
    rend = float(w @ mu)
    vol  = float(np.sqrt(w @ S @ w))
    return rend, vol, (rend - RF) / vol


def nettoyer(w):
    w = np.where(w > SEUIL_ACTIF, w, 0.0)
    return w / w.sum()

# ----------------------------------------------------------------- données

R_all = pd.read_csv(RENDEMENTS, index_col=0, parse_dates=True)
M     = pd.read_csv(TUNINDEX,   index_col=0, parse_dates=True).iloc[:, 0].reindex(R_all.index)
U     = pd.read_csv(UNIVERS).set_index("ticker")
noms  = U["nom"].to_dict()

base    = [t for t in R_all.columns if t not in EXCLUS]
liquides = [t for t in base if U.loc[t, "part_seances_echangees"] >= 0.60]

univers = {
    f"{len(base)} titres (sans PLTU)": base,
    f"{len(liquides)} liquides":        liquides,
}

MU  = R_all.mean() * JOURS
SIG = R_all.cov()  * JOURS


def features(R):
    return pd.DataFrame({
        "Rendement":  R.mean() * JOURS,
        "Volatilite": R.std(ddof=1) * np.sqrt(JOURS),
        "Skewness":   R.apply(lambda s: stats.skew(s, bias=False)),
        "CVaR 95 %":  R.apply(lambda s: s[s <= s.quantile(0.05)].mean()),
        "Beta":       R.apply(lambda s: np.cov(s, M)[0, 1] / M.var(ddof=1)),
    })[FEATURES]

# ----------------------------------------------------------------- clustering k = 2

clusters, profils, medoides = {}, [], {}

for u, tickers in univers.items():
    F = features(R_all[tickers])
    Z = pd.DataFrame(
        StandardScaler().fit_transform(F), index=F.index, columns=F.columns)

    km  = KMeans(n_clusters=K, init="k-means++", n_init=50,
                 random_state=GRAINE).fit(Z)

    # renumérotation : cluster 1 = le plus grand
    ordre = pd.Series(km.labels_).value_counts().index
    lab = pd.Series(
        pd.Series(km.labels_).map(
            {c: i + 1 for i, c in enumerate(ordre)}).values,
        index=Z.index)

    sil = float(silhouette_score(Z, lab))

    med  = {}
    dist = pd.Series(0.0, index=Z.index)

    for c in sorted(lab.unique()):
        idx    = Z.index[lab == c]
        centre = Z.loc[idx].mean()
        d      = pd.Series(
            np.linalg.norm(Z.loc[idx].values - centre.values, axis=1),
            index=idx)
        dist[idx] = d
        med[int(c)] = d.idxmin()

        profils.append({
            "Univers":             u,
            "Cluster":             int(c),
            "Taille":              len(idx),
            "Medoide":             med[int(c)],
            "Silhouette (k=2)":    sil,
            **{f"{f} median": float(F.loc[idx, f].median()) for f in FEATURES},
            "Seances echangees (mediane)":
                float(U.loc[idx, "part_seances_echangees"].median()),
        })

    medoides[u] = med
    clusters[u] = pd.DataFrame({
        "cluster":  lab,
        "distance": dist,
        "medoide":  [t == med[int(lab[t])] for t in lab.index],
    }).join(F)

# ----------------------------------------------------------------- simulations

sims, poids = [], {}
ref, medo_res = {}, []

for u, tickers in univers.items():
    n = len(tickers)
    mu_u = MU[tickers].values
    S_u  = SIG.loc[tickers, tickers].values
    pos  = {t: i for i, t in enumerate(tickers)}

    groupes = [
        np.array([pos[t] for t in tickers if clusters[u].loc[t, "cluster"] == c])
        for c in range(1, K + 1)
    ]
    par_cluster = N_TITRES // K

    assert all(len(g) >= par_cluster for g in groupes), \
        "un cluster est trop petit pour le tirage"

    # ---- références : tous les titres, puis médoïdes
    for obj, f in (
        ("Sharpe maximal",  lambda m, S: sharpe_max(m, S)),
        ("Variance minimale", lambda m, S: var_min(S)),
    ):
        w = nettoyer(f(mu_u, S_u))
        ref[(u, obj)] = metriques(w, mu_u, S_u) + (int((w > SEUIL_ACTIF).sum()),)

    im = [pos[medoides[u][c]] for c in range(1, K + 1)]
    mm, Sm = mu_u[im], S_u[im][:, im]

    for nom, w in (
        ("Medoides poids egaux",        np.full(K, 1 / K)),
        ("Medoides Sharpe maximal",     nettoyer(sharpe_max(mm, Sm))),
        ("Medoides variance minimale",  nettoyer(var_min(Sm))),
    ):
        medo_res.append(
            (u, nom,
             " + ".join(f"{medoides[u][c]} {w[c-1]:.0%}" for c in range(1, K + 1)))
            + metriques(w, mm, Sm)
        )

    # ---- boucle de simulation
    for methode in ("Aleatoire", "Clustering k=2"):
        rng = np.random.default_rng(GRAINE)
        W = {
            "Sharpe maximal":   np.zeros((N_SIM, n)),
            "Variance minimale": np.zeros((N_SIM, n)),
        }

        for s in range(N_SIM):
            if methode == "Aleatoire":
                idx = np.sort(rng.choice(n, size=N_TITRES, replace=False))
            else:
                idx = np.sort(np.concatenate([
                    rng.choice(g, size=par_cluster, replace=False)
                    for g in groupes
                ]))

            m, S = mu_u[idx], S_u[idx][:, idx]

            for obj, w in (
                ("Sharpe maximal",   sharpe_max(m, S)),
                ("Variance minimale", var_min(S)),
            ):
                w = nettoyer(w)
                W[obj][s, idx] = w
                rend, vol, sh = metriques(w, m, S)

                sims.append({
                    "Univers":              u,
                    "Methode":              methode,
                    "Objectif":             obj,
                    "Simulation":           s + 1,
                    "Rendement":            rend,
                    "Volatilite":           vol,
                    "Sharpe":               sh,
                    "Titres actifs":        int((w > SEUIL_ACTIF).sum()),
                    "Plus gros poids":      float(w.max()),
                    "Titre du plus gros poids": tickers[idx[int(np.argmax(w))]],
                })

        for obj in W:
            poids[(u, methode, obj)] = W[obj].mean(axis=0)

sims = pd.DataFrame(sims)

# ----------------------------------------------------------------- comparaison statistique

comp = []

for u in univers:
    mu_u = MU[univers[u]].values
    S_u  = SIG.loc[univers[u], univers[u]].values

    for obj in ("Sharpe maximal", "Variance minimale"):
        a = sims[(sims.Univers == u) & (sims.Methode == "Aleatoire")     & (sims.Objectif == obj)]
        c = sims[(sims.Univers == u) & (sims.Methode == "Clustering k=2") & (sims.Objectif == obj)]

        t_stat, p = stats.ttest_ind(c.Sharpe, a.Sharpe, equal_var=False)
        diff = c.Sharpe.mean() - a.Sharpe.mean()

        if p < 0.05 and diff > 0:
            verdict = "Oui : le clustering ameliore le Sharpe"
        elif p < 0.05 and diff < 0:
            verdict = "Non : le clustering fait moins bien"
        else:
            verdict = "Non : pas de difference significative"

        fin = {m: metriques(poids[(u, m, obj)], mu_u, S_u)
               for m in ("Aleatoire", "Clustering k=2")}

        comp.append({
            "u":       u,
            "obj":     obj,
            "sd_a":    float(a.Sharpe.std(ddof=1)),
            "sd_c":    float(c.Sharpe.std(ddof=1)),
            "p":       float(p),
            "verdict": verdict,
            "fin":     fin,
        })

# ----------------------------------------------------------------- Excel

H_    = Font(name="Arial", bold=True, color="FFFFFF")
FILL  = PatternFill("solid", fgColor="1F3864")
YEL   = PatternFill("solid", fgColor="FFF2CC")
N_    = Font(name="Arial")
B_    = Font(name="Arial", bold=True)
I_    = Font(name="Arial", italic=True, color="666666")
T_    = Font(name="Arial", bold=True, size=12)


def hdr(ws, r, vals):
    for i, v in enumerate(vals, 1):
        c = ws.cell(r, i, v)
        c.font      = H_
        c.fill      = FILL
        c.alignment = Alignment(
            horizontal="center", vertical="center", wrap_text=True)


def widths(ws, ws_):
    for j, w in enumerate(ws_, 1):
        ws.column_dimensions[get_column_letter(j)].width = w


wb = Workbook()
wb.remove(wb.active)

# --- Paramètres -------------------------------------------------------
ws = wb.create_sheet("Parametres")
ws["A1"] = "Parametres"
ws["A1"].font = T_

for i, (a, b) in enumerate([
    ("Periode",      "02/01/2023 au 03/11/2026 (959 rendements journaliers)"),
    ("Titre exclu",  ", ".join(EXCLUS) + " (4 % des seances echangees)"),
    ("Univers",      " ; ".join(f"{u} : {len(t)} titres" for u, t in univers.items())),
    ("Clusters",     f"k = {K} (k-means++, 50 departs, graine {GRAINE})"),
    ("Features",     "rendement, volatilite, skewness, CVaR 95 %, beta (standardisees)"),
    ("Simulations",  f"{N_SIM} par univers et par methode, {N_TITRES} titres chacune"),
    ("Methode Aleatoire",      f"{N_TITRES} titres tires au hasard dans l'univers (Markowitz seul)"),
    ("Methode Clustering k=2", f"{N_TITRES // K} titres tires au hasard dans chaque cluster"),
    ("Taux sans risque", RF),
    ("Contraintes",  "somme des poids = 100 %, 0 <= poids <= 100 %, titre actif si poids > 0,01 %"),
    ("Test",         "Welch sur le Sharpe des simulations, seuil 5 %"),
], 3):
    ws.cell(i, 1, a).font = B_
    c = ws.cell(i, 2, b)
    c.font = N_
    if a == "Taux sans risque":
        c.number_format = "0.00%"

widths(ws, [26, 100])

# --- Clusters k=2 -----------------------------------------------------
ws = wb.create_sheet("Clusters k=2")
ws["A1"] = "Clusters k = 2 (PLTU exclu), calcules sur 2023-2026"
ws["A1"].font = T_

pc = (["Univers", "Cluster", "Taille", "Medoide", "Silhouette (k=2)"]
      + [f"{f} median" for f in FEATURES]
      + ["Seances echangees (mediane)"])

hdr(ws, 3, pc)
ws.row_dimensions[3].height = 44

for i, p in enumerate(profils, 4):
    for j, k in enumerate(pc, 1):
        c = ws.cell(i, j, p[k])
        c.font = N_
        if k in ("Rendement median", "Volatilite median",
                  "CVaR 95 % median", "Seances echangees (mediane)"):
            c.number_format = "0.0%"
        elif isinstance(p[k], float):
            c.number_format = "0.00"

r0 = 4 + len(profils) + 2
ws.cell(r0 - 1, 1,
        "Membres de chaque cluster (medoide en jaune)").font = B_

mc = (["Univers", "Cluster", "Ticker", "Societe", "Medoide", "Distance au centre"]
      + FEATURES)
hdr(ws, r0, mc)

r = r0 + 1
for u in univers:
    d = clusters[u].sort_values(["cluster", "distance"])
    for t, x in d.iterrows():
        vals = ([u, int(x.cluster), t, noms.get(t, ""),
                 "Oui" if x.medoide else "", round(float(x.distance), 3)]
                + [float(x[f]) for f in FEATURES])
        for j, v in enumerate(vals, 1):
            c = ws.cell(r, j, v)
            c.font = N_
            if x.medoide:
                c.fill = YEL
            if j in (7, 8, 10):          # Rendement, Volatilite, CVaR
                c.number_format = "0.0%"
            elif j in (9, 11):           # Skewness, Beta
                c.number_format = "0.00"
        r += 1

widths(ws, [20, 9, 11, 26, 11, 12, 13, 13, 12, 12, 12, 14])
ws.freeze_panes = "A4"

# --- Simulations (données brutes) ------------------------------------
ws = wb.create_sheet("Simulations")
cols = ["Univers", "Methode", "Objectif", "Simulation",
        "Rendement", "Volatilite", "Sharpe",
        "Titres actifs", "Plus gros poids", "Titre du plus gros poids"]
hdr(ws, 1, cols)

for r, row in enumerate(sims[cols].itertuples(index=False), 2):
    for j, v in enumerate(row, 1):
        c = ws.cell(r, j, v)
        c.font = N_
        if j in (5, 6, 9):
            c.number_format = "0.00%"
        if j == 7:
            c.number_format = "0.00"

LAST = len(sims) + 1
widths(ws, [22, 16, 18, 11, 11, 11, 9, 11, 14, 22])
ws.freeze_panes = "A2"
ws.auto_filter.ref = f"A1:J{LAST}"

# --- Résumé (feuille principale) -------------------------------------
ws = wb.create_sheet("Resume", 0)
ws["A1"] = (f"Le clustering (k = 2, sans PLTU) aide-t-il Markowitz ? "
            f"Moyenne de {N_SIM} simulations de {N_TITRES} titres")
ws["A1"].font = T_
ws["A2"] = ("Comparaison a nombre de titres egal : tirage aleatoire (Markowitz seul) "
            "contre tirage equilibre entre les 2 clusters. Periode 2023-2026.")
ws["A2"].font = I_

hdr(ws, 4, [
    "Univers", "Portefeuille",
    "Sharpe moyen Aleatoire", "Sharpe moyen Clustering",
    "Difference (Clustering - Aleatoire)", "p-value (Welch)",
    "Volatilite moyenne Aleatoire", "Volatilite moyenne Clustering",
    "Rendement moyen Aleatoire", "Rendement moyen Clustering",
    "Verdict",
])
ws.row_dimensions[4].height = 58

rg = lambda col: f"Simulations!${col}$2:${col}${LAST}"

r = 5
for cp in comp:
    def av(col, met, _r=r):
        return (f'=AVERAGEIFS({rg(col)},{rg("A")},$A{_r},'
                f'{rg("C")},$B{_r},{rg("B")},"{met}")')

    vals = [
        cp["u"], cp["obj"],
        av("G", "Aleatoire"), av("G", "Clustering k=2"),
        f"=D{r}-C{r}", cp["p"],
        av("F", "Aleatoire"), av("F", "Clustering k=2"),
        av("E", "Aleatoire"), av("E", "Clustering k=2"),
        cp["verdict"],
    ]
    for j, v in enumerate(vals, 1):
        c = ws.cell(r, j, v)
        c.font = B_ if j == 11 else N_
        if j in (3, 4, 5):
            c.number_format = "0.00"
        if j == 6:
            c.number_format = "0.0000"
        if j in (7, 8, 9, 10):
            c.number_format = "0.00%"
    r += 1

r += 1
ws.cell(r, 1,
        "Portefeuille final = poids moyens des simulations "
        "(somme = 100 %), indicateurs 2023-2026").font = B_
r += 1
hdr(ws, r, ["Univers", "Portefeuille", "Methode",
            "Rendement", "Volatilite", "Sharpe"])
r += 1

for cp in comp:
    for m, v in cp["fin"].items():
        for j, x in enumerate([cp["u"], cp["obj"], m, *v], 1):
            c = ws.cell(r, j, x)
            c.font = N_
            if j in (4, 5):
                c.number_format = "0.00%"
            if j == 6:
                c.number_format = "0.00"
            if j >= 3 and m == "Clustering k=2":
                c.fill = YEL
        r += 1

r += 1
ws.cell(r, 1, "References sans simulation").font = B_
r += 1
hdr(ws, r, ["Univers", "Portefeuille", "Composition",
            "Rendement", "Volatilite", "Sharpe"])
r += 1

for (u, obj), (rend, vol, sh, na) in ref.items():
    for j, x in enumerate(
        [u, f"Markowitz {obj.lower()}, tous les titres",
         f"{na} titres actifs", rend, vol, sh], 1
    ):
        c = ws.cell(r, j, x)
        c.font = N_
        if j in (4, 5):
            c.number_format = "0.00%"
        if j == 6:
            c.number_format = "0.00"
    r += 1

for u, nom, comp_txt, rend, vol, sh in medo_res:
    for j, x in enumerate([u, f"Un titre par cluster : {nom}",
                            comp_txt, rend, vol, sh], 1):
        c = ws.cell(r, j, x)
        c.font = N_
        if j in (4, 5):
            c.number_format = "0.00%"
        if j == 6:
            c.number_format = "0.00"
    r += 1

r += 1
for t in (
    "Verdict : 'Oui' seulement si le Sharpe moyen du tirage par clusters "
    "est superieur a celui du tirage aleatoire avec p < 0,05.",
    "Tout est calcule dans l'echantillon (2023-2026) : cela mesure la qualite "
    "de la selection des titres, pas une performance future.",
    "Les moyennes de la feuille Simulations sont des formules ; ecart-type, "
    "p-value et poids moyens sont calcules en Python.",
):
    ws.cell(r, 1, t).font = I_
    r += 1

widths(ws, [22, 44, 16, 16, 18, 12, 16, 16, 16, 16, 40])
ws.freeze_panes = "C5"

# --- Poids moyens par univers ----------------------------------------
for u, tickers in univers.items():
    label = u.split()[0]       # "74" ou nombre de liquides
    ws = wb.create_sheet(f"Poids moyens {label}")
    ws["A1"] = (f"Portefeuilles finaux (poids moyens de {N_SIM} simulations) : {u}")
    ws["A1"].font = T_
    ws["A2"] = ("Clustering = tirage equilibre entre les 2 clusters ; "
                "Aleatoire = tirage libre. Trie par poids Sharpe max. (clustering).")
    ws["A2"].font = I_

    hdr(ws, 4, [
        "Rang", "Ticker", "Societe", "Cluster",
        "Clustering : Sharpe max.", "Clustering : Variance min.",
        "Aleatoire : Sharpe max.",  "Aleatoire : Variance min.",
    ])
    ws.row_dimensions[4].height = 44

    df = pd.DataFrame({
        "t":   tickers,
        "cl":  [int(clusters[u].loc[t, "cluster"]) for t in tickers],
        "cs":  poids[(u, "Clustering k=2",   "Sharpe maximal")],
        "cv":  poids[(u, "Clustering k=2",   "Variance minimale")],
        "as_": poids[(u, "Aleatoire",          "Sharpe maximal")],
        "av":  poids[(u, "Aleatoire",          "Variance minimale")],
    }).sort_values(["cs", "cv"], ascending=False).reset_index(drop=True)

    for i, x in df.iterrows():
        for j, v in enumerate(
            [i + 1, x.t, noms.get(x.t, ""), x.cl,
             x.cs, x.cv, x.as_, x.av], 1
        ):
            c = ws.cell(5 + i, j, v)
            c.font = N_
            if j >= 5:
                c.number_format = "0.00%"

    fin = 4 + len(df)
    ws.cell(fin + 1, 3, "Total").font = B_
    for j in range(5, 9):
        L = get_column_letter(j)
        c = ws.cell(fin + 1, j, f"=SUM({L}5:{L}{fin})")
        c.font, c.number_format = B_, "0.00%"

    widths(ws, [6, 9, 28, 9, 16, 16, 16, 16])
    ws.freeze_panes = "A5"

# ----------------------------------------------------------------- sauvegarde
wb.save(SORTIE)

# ----------------------------------------------------------------- affichage console
print("\n=== Clusters ===")
for p in profils:
    print(f"  {p['Univers']}  cluster {p['Cluster']}  "
          f"taille {p['Taille']}  medoide {p['Medoide']}  "
          f"silhouette {round(p['Silhouette (k=2)'], 3)}")

print("\n=== Moyennes des simulations ===")
print(sims.groupby(["Univers", "Objectif", "Methode"])[
    ["Rendement", "Volatilite", "Sharpe", "Titres actifs"]
].mean().round(3).to_string())

print("\n=== Tests de Welch ===")
for cp in comp:
    print(f"  {cp['u']}  {cp['obj']}  p = {round(cp['p'], 4)}  ->  {cp['verdict']}")
    print(f"    final : { {m: [round(x, 3) for x in v] for m, v in cp['fin'].items()} }")

print("\n=== Références (tous les titres) ===")
for k, v in ref.items():
    print(f"  {k}  {[round(x, 4) for x in v[:3]]}  {v[3]} titres actifs")

print("\n=== Médoïdes (1 titre par cluster) ===")
for x in medo_res:
    print(f"  {x[0]}  {x[1]}  {x[2]}  {[round(v, 4) for v in x[3:]]}")

print(f"\nFichier ecrit : {SORTIE}")
