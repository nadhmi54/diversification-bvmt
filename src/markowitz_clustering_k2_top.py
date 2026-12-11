"""Markowitz + clustering k=2 : on garde les MEILLEURS titres de chaque cluster.

Idée : au lieu de tirer au hasard, on sélectionne dans chaque cluster les titres
avec le meilleur Sharpe individuel (pour l'objectif Sharpe max) ou la plus faible
variance (pour l'objectif variance minimale), puis on optimise Markowitz sur cette
sélection. On compare au Markowitz classique sur tous les titres.

Lancer depuis la racine du dépôt :
    python src/markowitz_clustering_k2_top.py

Sortie : reports/Markowitz_Clustering_k2_Top_2023_2026.xlsx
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

# ------------------------------------------------------------------ paramètres
K        = 2
N_TITRES = 30          # total de titres dans le portefeuille combiné (15 par cluster)
GRAINE   = 42
RF       = float(np.log(1.07))
JOURS    = 252
SEUIL    = 1e-4
EXCLUS   = ["PLTU"]

RENDEMENTS = "data/s3/rendements_log_75.csv"
TUNINDEX   = "data/s3/tunindex_rendements.csv"
UNIVERS    = "data/processed/univers.csv"
SORTIE     = "reports/Markowitz_Clustering_k2_Top_2023_2026.xlsx"

FEATURES = ["Rendement", "Volatilite", "Skewness", "CVaR 95 %", "Beta"]

# ------------------------------------------------------------------ Markowitz
def var_min(S):
    n = len(S)
    if n == 1:
        return np.ones(1)
    res = optimize.minimize(
        lambda w: w @ S @ w, np.full(n, 1/n), jac=lambda w: 2*S@w,
        bounds=[(0, 1)]*n,
        constraints=[{"type":"eq","fun":lambda w: w.sum()-1,"jac":lambda w: np.ones(n)}],
        method="SLSQP", options={"ftol":1e-14,"maxiter":1000})
    w = np.clip(res.x, 0, None)
    return w / w.sum()

def sharpe_max(mu, S, rf=RF):
    n  = len(S)
    e  = mu - rf
    if n == 1:
        return np.ones(1)
    if (e <= 0).all():
        w = np.zeros(n); w[np.argmax(e / np.sqrt(np.diag(S)))] = 1; return w
    i0 = np.argmax(e / np.sqrt(np.diag(S)))
    y0 = np.zeros(n); y0[i0] = 1/e[i0]
    res = optimize.minimize(
        lambda y: y@S@y, y0, jac=lambda y: 2*S@y,
        bounds=[(0, None)]*n,
        constraints=[{"type":"eq","fun":lambda y: y@e-1,"jac":lambda y: e}],
        method="SLSQP", options={"ftol":1e-15,"maxiter":2000})
    y = np.clip(res.x, 0, None)
    return y / y.sum()

def metriques(w, mu, S):
    rend = float(w @ mu)
    vol  = float(np.sqrt(w @ S @ w))
    sh   = (rend - RF) / vol
    return rend, vol, sh

def nettoyer(w):
    w = np.where(w > SEUIL, w, 0.0)
    s = w.sum()
    return w / s if s > 0 else w

# ------------------------------------------------------------------ données
R_all = pd.read_csv(RENDEMENTS, index_col=0, parse_dates=True)
M     = pd.read_csv(TUNINDEX,   index_col=0, parse_dates=True).iloc[:,0].reindex(R_all.index)
U     = pd.read_csv(UNIVERS).set_index("ticker")
noms  = U["nom"].to_dict()

base     = [t for t in R_all.columns if t not in EXCLUS]
liquides = [t for t in base if U.loc[t,"part_seances_echangees"] >= 0.60]
univers  = {
    f"{len(base)} titres (sans PLTU)": base,
    f"{len(liquides)} liquides":        liquides,
}

MU  = R_all.mean() * JOURS
SIG = R_all.cov()  * JOURS

def calc_features(R):
    return pd.DataFrame({
        "Rendement":  R.mean() * JOURS,
        "Volatilite": R.std(ddof=1) * np.sqrt(JOURS),
        "Skewness":   R.apply(lambda s: stats.skew(s, bias=False)),
        "CVaR 95 %":  R.apply(lambda s: s[s <= s.quantile(0.05)].mean()),
        "Beta":       R.apply(lambda s: np.cov(s, M)[0,1] / M.var(ddof=1)),
    })[FEATURES]

# ------------------------------------------------------------------ clustering
clusters_df = {}   # {univers: DataFrame avec colonnes cluster, features...}
profils     = []
medoides    = {}

for u, tickers in univers.items():
    F = calc_features(R_all[tickers])
    Z = pd.DataFrame(StandardScaler().fit_transform(F), index=F.index, columns=F.columns)

    km  = KMeans(n_clusters=K, init="k-means++", n_init=50, random_state=GRAINE).fit(Z)
    ord_= pd.Series(km.labels_).value_counts().index
    lab = pd.Series(
        pd.Series(km.labels_).map({c: i+1 for i,c in enumerate(ord_)}).values,
        index=Z.index)

    sil = float(silhouette_score(Z, lab))
    med = {}
    dist= pd.Series(0.0, index=Z.index)

    for c in sorted(lab.unique()):
        idx    = Z.index[lab == c]
        centre = Z.loc[idx].mean()
        d      = pd.Series(np.linalg.norm(Z.loc[idx].values - centre.values, axis=1), index=idx)
        dist[idx] = d
        med[int(c)] = d.idxmin()
        profils.append({
            "Univers": u, "Cluster": int(c), "Taille": len(idx),
            "Medoide": med[int(c)], "Silhouette": round(sil,3),
            **{f"{f} median": float(F.loc[idx,f].median()) for f in FEATURES},
            "Seances echangees (mediane)": float(U.loc[idx,"part_seances_echangees"].median()),
        })

    medoides[u] = med
    clusters_df[u] = pd.DataFrame({
        "cluster":  lab,
        "distance": dist,
        "medoide":  [t == med[int(lab[t])] for t in lab.index],
    }).join(F)

# ------------------------------------------------------------------ calcul Sharpe individuel
# Sharpe individuel de chaque titre (pour le tri)
sharpe_indiv = ((MU - RF) / (R_all.std(ddof=1) * np.sqrt(JOURS)))

# ------------------------------------------------------------------ portefeuilles
# On construit 4 portefeuilles par univers :
#   1. Markowitz classique — Sharpe maximal  (tous les titres)
#   2. Markowitz classique — Variance min.   (tous les titres)
#   3. Clustering k=2 Top  — Sharpe maximal  (top N/2 Sharpe individuel par cluster → Markowitz Sharpe)
#   4. Clustering k=2 Top  — Variance min.   (top N/2 volatilité inverse par cluster → Markowitz Var min)

resultats = []   # liste de dicts pour le résumé Excel

for u, tickers in univers.items():
    mu_u = MU[tickers].values
    S_u  = SIG.loc[tickers, tickers].values
    n    = len(tickers)
    pos  = {t: i for i,t in enumerate(tickers)}

    clu  = clusters_df[u]
    par  = N_TITRES // K   # 15 par cluster

    # ---- 1 & 2 : Markowitz classique sur tout l'univers ----
    for obj, f_opt in (("Sharpe maximal", lambda m,S: sharpe_max(m,S)),
                       ("Variance minimale", lambda m,S: var_min(S))):
        w_full = nettoyer(f_opt(mu_u, S_u))
        rend, vol, sh = metriques(w_full, mu_u, S_u)
        actifs = int((w_full > SEUIL).sum())
        tickers_actifs = [tickers[i] for i in range(n) if w_full[i] > SEUIL]
        poids_actifs   = [round(w_full[i],4) for i in range(n) if w_full[i] > SEUIL]
        resultats.append({
            "Univers":    u,
            "Methode":    "Markowitz classique",
            "Objectif":   obj,
            "Selection":  f"{actifs} titres actifs sur {n}",
            "Rendement":  rend,
            "Volatilite": vol,
            "Sharpe":     sh,
            "Nb actifs":  actifs,
            "Titres selectionnes": ", ".join(tickers_actifs),
            "Poids":      poids_actifs,
            "w_full":     w_full,
            "tickers":    tickers,
        })

    # ---- 3 & 4 : Clustering k=2 Top — sélection des meilleurs par cluster ----
    for obj, critere in (("Sharpe maximal",   "sharpe"),
                         ("Variance minimale", "volatilite")):

        sel_idx = []
        sel_info = {}   # {cluster: [(ticker, valeur_critere), ...]}

        for c in range(1, K+1):
            membres = [t for t in tickers if clu.loc[t,"cluster"] == c]

            if critere == "sharpe":
                # top par Sharpe individuel décroissant
                scores = sharpe_indiv[membres].sort_values(ascending=False)
            else:
                # top par volatilité croissante (moins volatile = meilleur)
                scores = clu.loc[membres,"Volatilite"].sort_values(ascending=True)

            top = scores.index[:par].tolist()
            sel_idx.extend([pos[t] for t in top])
            sel_info[c] = list(zip(top, [round(float(scores[t]),4) for t in top]))

        sel_idx = sorted(sel_idx)
        m_sel   = mu_u[sel_idx]
        S_sel   = S_u[sel_idx][:, sel_idx]
        tsel    = [tickers[i] for i in sel_idx]

        f_opt   = (lambda m,S: sharpe_max(m,S)) if obj=="Sharpe maximal" else (lambda m,S: var_min(S))
        w_sel   = nettoyer(f_opt(m_sel, S_sel))
        rend, vol, sh = metriques(w_sel, m_sel, S_sel)
        actifs  = int((w_sel > SEUIL).sum())

        # poids ramenés sur l'univers complet
        w_full2 = np.zeros(n)
        for k_i, gi in enumerate(sel_idx):
            w_full2[gi] = w_sel[k_i]

        tickers_actifs = [tsel[i] for i in range(len(tsel)) if w_sel[i] > SEUIL]
        poids_actifs   = [round(w_sel[i],4) for i in range(len(tsel)) if w_sel[i] > SEUIL]
        clusters_actifs= [int(clu.loc[t,"cluster"]) for t in tickers_actifs]

        # description de la sélection par cluster
        desc_sel = []
        for c in range(1, K+1):
            tops = [t for t,_ in sel_info[c]]
            desc_sel.append(f"Cluster {c} ({len(tops)} titres) : {', '.join(tops)}")

        resultats.append({
            "Univers":    u,
            "Methode":    "Clustering k=2 Top",
            "Objectif":   obj,
            "Selection":  f"{N_TITRES} titres pré-sélectionnés ({par}/cluster), {actifs} actifs Markowitz",
            "Rendement":  rend,
            "Volatilite": vol,
            "Sharpe":     sh,
            "Nb actifs":  actifs,
            "Titres selectionnes": " | ".join(desc_sel),
            "Poids":      poids_actifs,
            "w_full":     w_full2,
            "tickers":    tickers,
            "clusters_actifs": clusters_actifs,
            "tickers_actifs":  tickers_actifs,
        })

# ------------------------------------------------------------------ styles Excel
H_   = Font(name="Arial", bold=True, color="FFFFFF")
FILL = PatternFill("solid", fgColor="1F3864")
YEL  = PatternFill("solid", fgColor="FFF2CC")
GRN  = PatternFill("solid", fgColor="E2EFDA")
N_   = Font(name="Arial")
B_   = Font(name="Arial", bold=True)
I_   = Font(name="Arial", italic=True, color="666666")
T_   = Font(name="Arial", bold=True, size=13)
S_   = Font(name="Arial", bold=True, size=11)

def hdr(ws, r, vals, fill=FILL):
    for i, v in enumerate(vals, 1):
        c = ws.cell(r, i, v)
        c.font = H_; c.fill = fill
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

def widths(ws, ws_):
    for j, w in enumerate(ws_, 1):
        ws.column_dimensions[get_column_letter(j)].width = w

def pct(c): c.number_format = "0.00%"
def nb2(c): c.number_format = "0.00"

wb = Workbook()
wb.remove(wb.active)

# ======================================================== Feuille 1 : Résumé
ws = wb.create_sheet("Resume", 0)
ws["A1"] = "Markowitz classique vs Markowitz + Clustering k=2 (meilleurs titres par cluster)"
ws["A1"].font = T_
ws["A2"] = ("Période 2023-2026 · PLTU exclu · k=2 clusters · "
            f"{N_TITRES // K} meilleurs titres sélectionnés par cluster → Markowitz sur {N_TITRES} titres")
ws["A2"].font = I_

# ------ tableau de comparaison principal
hdr(ws, 4, ["Univers", "Méthode", "Objectif",
            "Rendement annuel", "Volatilité annuelle", "Ratio de Sharpe",
            "Nb titres actifs", "Sélection"])
ws.row_dimensions[4].height = 36

r = 5
for d in resultats:
    fill_row = GRN if d["Methode"] == "Clustering k=2 Top" else None
    vals = [d["Univers"], d["Methode"], d["Objectif"],
            d["Rendement"], d["Volatilite"], d["Sharpe"],
            d["Nb actifs"], d["Selection"]]
    for j, v in enumerate(vals, 1):
        c = ws.cell(r, j, v)
        c.font = B_ if d["Methode"] == "Clustering k=2 Top" else N_
        if fill_row: c.fill = fill_row
        if j == 4: pct(c)
        if j == 5: pct(c)
        if j == 6: nb2(c)
    r += 1

# ------ comparaison par paire (gain clustering)
r += 1
ws.cell(r, 1, "Gain du Clustering k=2 Top par rapport au Markowitz classique").font = S_
r += 1
hdr(ws, r, ["Univers", "Objectif",
            "Sharpe — Markowitz", "Sharpe — Clustering Top",
            "Gain Sharpe", "Rendement — Markowitz", "Rendement — Clustering Top",
            "Gain Rendement", "Volatilité — Markowitz", "Volatilité — Clustering Top",
            "Gain Volatilité"])
ws.row_dimensions[r].height = 44
r += 1

# grouper par (univers, objectif)
from itertools import groupby
paires = {}
for d in resultats:
    paires.setdefault((d["Univers"], d["Objectif"]), {})[d["Methode"]] = d

for (u, obj), methods in paires.items():
    mk = methods["Markowitz classique"]
    cl = methods["Clustering k=2 Top"]
    g_sh  = cl["Sharpe"]     - mk["Sharpe"]
    g_ret = cl["Rendement"]  - mk["Rendement"]
    g_vol = cl["Volatilite"] - mk["Volatilite"]   # négatif = meilleur

    vals = [u, obj,
            mk["Sharpe"], cl["Sharpe"], g_sh,
            mk["Rendement"], cl["Rendement"], g_ret,
            mk["Volatilite"], cl["Volatilite"], g_vol]

    for j, v in enumerate(vals, 1):
        c = ws.cell(r, j, v)
        c.font = N_
        if j in (3,4,5):   nb2(c)
        if j in (6,7,8):   pct(c)
        if j in (9,10,11): pct(c)
        # colorer le gain
        if j == 5:
            c.fill = GRN if g_sh  > 0 else PatternFill("solid", fgColor="FCE4D6")
        if j == 8:
            c.fill = GRN if g_ret > 0 else PatternFill("solid", fgColor="FCE4D6")
        if j == 11:
            c.fill = GRN if g_vol < 0 else PatternFill("solid", fgColor="FCE4D6")
    r += 1

r += 1
for t in (
    "Vert = le clustering améliore l'indicateur par rapport au Markowitz classique.",
    f"Sélection clustering : {N_TITRES//K} titres par cluster triés par Sharpe individuel "
    f"(objectif Sharpe max) ou par volatilité croissante (objectif variance min).",
    "Markowitz classique = optimisation sur tous les titres de l'univers sans présélection.",
):
    ws.cell(r, 1, t).font = I_
    r += 1

widths(ws, [24, 22, 20, 16, 16, 14, 12, 60])

# ======================================================== Feuille 2 : Poids détaillés
for u, tickers in univers.items():
    label = u.split()[0]
    ws2   = wb.create_sheet(f"Poids {label}")
    ws2["A1"] = f"Poids des portefeuilles — {u}"
    ws2["A1"].font = T_
    ws2["A2"] = ("Jaune = Clustering k=2 Top. Markowitz classique = optimisation sur tout l'univers. "
                 "Trié par poids Sharpe max clustering (décroissant).")
    ws2["A2"].font = I_

    hdr(ws2, 4, ["Rang", "Ticker", "Société", "Cluster",
                 "Sharpe indiv.", "Volatilité",
                 "MK Sharpe — poids", "MK Var.min — poids",
                 "Clust Top Sharpe — poids", "Clust Top Var.min — poids"])
    ws2.row_dimensions[4].height = 44

    # récupérer les 4 vecteurs de poids
    def get_w(meth, obj):
        for d in resultats:
            if d["Univers"]==u and d["Methode"]==meth and d["Objectif"]==obj:
                return np.array(d["w_full"])
        return np.zeros(len(tickers))

    w_mk_sh  = get_w("Markowitz classique",  "Sharpe maximal")
    w_mk_vm  = get_w("Markowitz classique",  "Variance minimale")
    w_cl_sh  = get_w("Clustering k=2 Top",   "Sharpe maximal")
    w_cl_vm  = get_w("Clustering k=2 Top",   "Variance minimale")

    clu = clusters_df[u]
    df  = pd.DataFrame({
        "t":    tickers,
        "cl":   [int(clu.loc[t,"cluster"])   for t in tickers],
        "sh_i": [round(float(sharpe_indiv[t]),3) for t in tickers],
        "vol":  [round(float(clu.loc[t,"Volatilite"]),4) for t in tickers],
        "mk_sh":  w_mk_sh,
        "mk_vm":  w_mk_vm,
        "cl_sh":  w_cl_sh,
        "cl_vm":  w_cl_vm,
    }).sort_values("cl_sh", ascending=False).reset_index(drop=True)

    for i, x in df.iterrows():
        in_cl_sh = x.cl_sh > SEUIL
        in_cl_vm = x.cl_vm > SEUIL
        for j, v in enumerate(
            [i+1, x.t, noms.get(x.t,""), x.cl,
             x.sh_i, x.vol,
             x.mk_sh, x.mk_vm,
             x.cl_sh, x.cl_vm], 1
        ):
            c = ws2.cell(5+i, j, v)
            c.font = N_
            if j in (5,6,7,8,9,10): c.number_format = "0.00%"
            if j == 5:              c.number_format = "0.00"
            # fond jaune sur les colonnes clustering si titre actif
            if j in (9,10) and (in_cl_sh or in_cl_vm):
                c.fill = YEL

    fin = 4 + len(df)
    ws2.cell(fin+1, 2, "Total").font = B_
    for j, col in zip(range(7,11), ["mk_sh","mk_vm","cl_sh","cl_vm"]):
        L = get_column_letter(j)
        c = ws2.cell(fin+1, j, f"=SUM({L}5:{L}{fin})")
        c.font = B_; c.number_format = "0.00%"

    widths(ws2, [5, 9, 28, 8, 11, 11, 16, 16, 18, 18])
    ws2.freeze_panes = "A5"

# ======================================================== Feuille 3 : Clusters membres
ws3 = wb.create_sheet("Clusters")
ws3["A1"] = "Membres des clusters k=2 (PLTU exclu) — triés par Sharpe individuel décroissant"
ws3["A1"].font = T_

hdr(ws3, 3, ["Univers","Cluster","Rang dans cluster","Ticker","Société","Médoïde",
             "Sharpe indiv.","Rendement","Volatilité","Skewness","CVaR 95 %","Beta",
             "Séances échangées"])
ws3.row_dimensions[3].height = 36

r = 4
for u, tickers in univers.items():
    clu = clusters_df[u]
    for c_id in sorted(clu["cluster"].unique()):
        membres = clu[clu["cluster"]==c_id].copy()
        membres["sh_i"] = sharpe_indiv[membres.index]
        membres = membres.sort_values("sh_i", ascending=False)
        for rang, (t, x) in enumerate(membres.iterrows(), 1):
            is_med = bool(x["medoide"])
            vals = [u, int(c_id), rang, t, noms.get(t,""),
                    "Oui" if is_med else "",
                    float(sharpe_indiv[t]),
                    float(x["Rendement"]), float(x["Volatilite"]),
                    float(x["Skewness"]),  float(x["CVaR 95 %"]),
                    float(x["Beta"]),
                    float(U.loc[t,"part_seances_echangees"])]
            for j, v in enumerate(vals, 1):
                c = ws3.cell(r, j, v)
                c.font = N_
                if is_med: c.fill = YEL
                if j == 7: c.number_format = "0.00"
                if j in (8,9,10,12,13): c.number_format = "0.00%"
                if j in (10,12): c.number_format = "0.00"
            r += 1

widths(ws3, [24,9,14,9,28,9,12,12,12,10,10,10,14])
ws3.freeze_panes = "A4"

# ======================================================== Feuille 4 : Paramètres
ws4 = wb.create_sheet("Parametres")
ws4["A1"] = "Paramètres"
ws4["A1"].font = T_
for i, (a, b) in enumerate([
    ("Période",           "02/01/2023 au 03/11/2026 · 959 rendements journaliers"),
    ("Titre exclu",       "PLTU (4 % des séances échangées)"),
    ("Univers",           " ; ".join(f"{u} : {len(t)} titres" for u,t in univers.items())),
    ("Clustering",        f"k = {K} · k-means++ · 50 départs · graine {GRAINE}"),
    ("Features",          "Rendement, Volatilité, Skewness, CVaR 95 %, Beta (standardisées)"),
    ("Sélection Top",     f"{N_TITRES//K} meilleurs titres par cluster = {N_TITRES} titres en tout"),
    ("Critère Sharpe max","Sharpe individuel décroissant (meilleur rendement/risque par titre)"),
    ("Critère Var. min",  "Volatilité individuelle croissante (titre le moins volatil)"),
    ("Markowitz classique",f"Optimisation sur tout l'univers (aucune présélection)"),
    ("Taux sans risque",  RF),
    ("Contraintes",       "0 ≤ poids ≤ 100 %, somme = 100 %, vente à découvert interdite"),
], 3):
    ws4.cell(i, 1, a).font = B_
    c = ws4.cell(i, 2, b); c.font = N_
    if a == "Taux sans risque": c.number_format = "0.00%"
widths(ws4, [26, 90])

wb.save(SORTIE)

# ------------------------------------------------------------------ console
print("\n=== Résultats ===")
print(f"{'Univers':<26} {'Méthode':<24} {'Objectif':<20} {'Rendement':>10} {'Volatilité':>12} {'Sharpe':>8} {'Actifs':>7}")
print("-"*110)
for d in resultats:
    print(f"{d['Univers']:<26} {d['Methode']:<24} {d['Objectif']:<20} "
          f"{d['Rendement']:>9.2%} {d['Volatilite']:>11.2%} {d['Sharpe']:>8.3f} {d['Nb actifs']:>7}")

print(f"\nFichier écrit : {SORTIE}")
