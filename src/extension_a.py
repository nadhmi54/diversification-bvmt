"""Extension A : portefeuille « un titre par cluster » et comparaison équitable.

Protocole strict, identique à la section 18 du rapport :
  - apprentissage (IS) : séances du 03/01/2023 au 31/12/2025 (750 séances) ;
  - test (OOS)        : séances du 02/01/2026 au 03/11/2026 (209 séances).

Tous les choix sont faits sur l'apprentissage :
  1. calcul des 5 features (rendement, volatilité, skewness, CVaR 95 %, bêta) ;
  2. standardisation, k-means k = 3 (k-means++, 50 départs, graine 42) ;
  3. un médoïde par cluster (titre le plus proche du centre, distance euclidienne) ;
  4. poids des portefeuilles.

Portefeuilles comparés, pour l'univers des 75 titres et celui des 57 liquides :
  - Clusters EW           : 1/3 sur les 3 médoïdes ;
  - Clusters Markowitz    : Sharpe maximal sur les 3 médoïdes (mêmes titres, poids optimisés) ;
  - Markowitz complet     : Sharpe maximal sur tout l'univers ;
  - 1/N                   : équipondération sur tout l'univers ;
  - HRP                   : Hierarchical Risk Parity (López de Prado, 2016) ;
  - Top-3 liquidité       : contrôle, Markowitz sur les 3 titres les plus liquides ;
  - Tunindex              : référence de marché.

Métriques IS et OOS : rendement, volatilité, Sharpe, Sortino, drawdown maximal et
turnover annualisé (rééquilibrage quotidien aux poids cibles).

Lancer depuis la racine du projet :  python src/extension_a.py
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from scipy.cluster.hierarchy import linkage
from scipy.spatial.distance import squareform
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

import markowitz_selection as ms

RACINE = Path(__file__).resolve().parent.parent
OUT = RACINE / "reports" / "extension_a"

GRAINE = 42
K = 3
RF = ms.RF
JOURS = ms.JOURS
DEBUT_TEST = ms.DEBUT_TEST
POIDS_MIN = ms.POIDS_MIN_AFFICHE
FEATURES = ["rendement_annualise", "volatilite_annualisee", "skewness", "cvar_95", "beta"]
LIB = {
    "rendement_annualise": "rendement",
    "volatilite_annualisee": "volatilité",
    "skewness": "skewness",
    "cvar_95": "CVaR 95 %",
    "beta": "bêta",
}


# ------------------------------------------------------------------ données et features
def features_5f(R: pd.DataFrame, M: pd.Series) -> pd.DataFrame:
    """Les 5 features de la S4b, recalculées sur la seule période d'apprentissage."""
    cvar95 = R.apply(lambda s: s[s <= s.quantile(0.05)].mean())
    beta = R.apply(lambda s: np.cov(s, M, ddof=1)[0, 1] / M.var(ddof=1))
    F = pd.DataFrame({
        "rendement_annualise": R.mean() * JOURS,
        "volatilite_annualisee": R.std(ddof=1) * np.sqrt(JOURS),
        "skewness": R.apply(lambda s: stats.skew(s, bias=False)),
        "cvar_95": cvar95,
        "beta": beta,
    })
    return F[FEATURES]


def segmenter(F: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Standardisation puis k-means k = 3 ; clusters renumérotés du plus grand au plus petit."""
    Z = pd.DataFrame(StandardScaler().fit_transform(F), index=F.index, columns=F.columns)
    km = KMeans(n_clusters=K, init="k-means++", n_init=50, random_state=GRAINE).fit(Z)
    ordre = pd.Series(km.labels_).value_counts().index
    lab = pd.Series(
        pd.Series(km.labels_).map({c: i + 1 for i, c in enumerate(ordre)}).values,
        index=Z.index, name="cluster",
    )
    return Z, lab


def medoides(Z: pd.DataFrame, lab: pd.Series) -> dict[int, str]:
    """Médoïde = titre le plus proche du centre du cluster (distance euclidienne)."""
    med = {}
    for c in sorted(lab.unique()):
        idx = Z.index[lab == c]
        centre = Z.loc[idx].mean()
        d = np.linalg.norm(Z.loc[idx].values - centre.values, axis=1)
        med[int(c)] = idx[int(np.argmin(d))]
    return med


# ------------------------------------------------------------------ HRP
def _cov2corr(cov: pd.DataFrame) -> pd.DataFrame:
    std = np.sqrt(np.diag(cov))
    corr = cov / np.outer(std, std)
    return pd.DataFrame(np.clip(corr, -1, 1), index=cov.index, columns=cov.columns)


def _ivp(cov: pd.DataFrame) -> np.ndarray:
    ivp = 1.0 / np.diag(cov)
    return ivp / ivp.sum()


def _cluster_var(cov: pd.DataFrame, items: list[str]) -> float:
    c = cov.loc[items, items]
    w = _ivp(c).reshape(-1, 1)
    return float((w.T @ c.values @ w).item())


def _quasi_diag(link: np.ndarray) -> list[int]:
    link = link.astype(int)
    sort_ix = pd.Series([link[-1, 0], link[-1, 1]])
    num_items = link[-1, 3]
    while sort_ix.max() >= num_items:
        sort_ix.index = range(0, sort_ix.shape[0] * 2, 2)
        df0 = sort_ix[sort_ix >= num_items]
        i = df0.index
        j = df0.values - num_items
        sort_ix[i] = link[j, 0]
        df0 = pd.Series(link[j, 1], index=i + 1)
        sort_ix = pd.concat([sort_ix, df0]).sort_index()
        sort_ix.index = range(sort_ix.shape[0])
    return sort_ix.tolist()


def _rec_bipart(cov: pd.DataFrame, sort_ix: list[str]) -> pd.Series:
    w = pd.Series(1.0, index=sort_ix)
    c_items = [sort_ix]
    while len(c_items) > 0:
        c_items = [i[j:k] for i in c_items for j, k in ((0, len(i) // 2), (len(i) // 2, len(i))) if len(i) > 1]
        for i in range(0, len(c_items), 2):
            c0, c1 = c_items[i], c_items[i + 1]
            v0, v1 = _cluster_var(cov, c0), _cluster_var(cov, c1)
            alpha = 1 - v0 / (v0 + v1)
            w[c0] *= alpha
            w[c1] *= 1 - alpha
    return w


def hrp_poids(Rtr: pd.DataFrame) -> pd.Series:
    """Poids HRP estimés sur la covariance d'apprentissage."""
    cov = Rtr.cov()
    corr = _cov2corr(cov)
    dist = np.sqrt(0.5 * (1 - corr))
    link = linkage(squareform(dist.values, checks=False), method="single")
    ordre = [cov.index[i] for i in _quasi_diag(link)]
    return _rec_bipart(cov, ordre).reindex(cov.index).fillna(0.0)


# ------------------------------------------------------------------ performance
def performance(R: pd.DataFrame, w: pd.Series, rf: float = RF) -> dict:
    """Performance d'un portefeuille rééquilibré chaque jour aux poids cibles w."""
    w = w[w > POIDS_MIN]
    w = w / w.sum()
    W = w.reindex(R.columns).fillna(0.0)
    rs = np.expm1(R[W.index].values)
    rp = rs @ W.values
    lr = np.log1p(rp)

    rend = float(lr.mean() * JOURS)
    vol = float(lr.std(ddof=1) * np.sqrt(JOURS))
    downside = float(np.sqrt(np.mean(np.minimum(lr - rf / JOURS, 0.0) ** 2)) * np.sqrt(JOURS))
    valeur = np.exp(np.cumsum(lr))
    dd = float(np.min(valeur / np.maximum.accumulate(valeur) - 1.0))

    # turnover : écart entre les poids cibles et les poids dérivés par les rendements du jour
    tour = []
    for t in range(len(R)):
        derive = W.values * (1 + rs[t]) / (1 + rp[t])
        tour.append(0.5 * np.abs(W.values - derive).sum())
    turnover = float(np.mean(tour) * JOURS)

    return {
        "rendement": rend,
        "volatilite": vol,
        "sharpe": (rend - rf) / vol,
        "sortino": (rend - rf) / downside if downside > 0 else np.nan,
        "drawdown_max": dd,
        "turnover_annuel": turnover,
    }


def performance_indice(x: pd.Series, rf: float = RF) -> dict:
    rend = float(x.mean() * JOURS)
    vol = float(x.std(ddof=1) * np.sqrt(JOURS))
    downside = float(np.sqrt(np.mean(np.minimum(x - rf / JOURS, 0.0) ** 2)) * np.sqrt(JOURS))
    valeur = np.exp(np.cumsum(x.values))
    dd = float(np.min(valeur / np.maximum.accumulate(valeur) - 1.0))
    return {"rendement": rend, "volatilite": vol, "sharpe": (rend - rf) / vol,
            "sortino": (rend - rf) / downside if downside > 0 else np.nan,
            "drawdown_max": dd, "turnover_annuel": 0.0}


def ligne(univ: str, nom: str, w: pd.Series, Rtr: pd.DataFrame, Rte: pd.DataFrame) -> dict:
    w = w[w > POIDS_MIN]
    w = w / w.sum()
    p_is = performance(Rtr, w)
    p_oos = performance(Rte, w)
    d = {"Univers": univ, "Portefeuille": nom, "N": int(len(w))}
    for k, v in p_is.items():
        d[f"{k}_IS"] = v
    for k, v in p_oos.items():
        d[f"{k}_OOS"] = v
    d["titres"] = " ".join(w.sort_values(ascending=False).index)
    return d


# ------------------------------------------------------------------ construction
def construire(R: pd.DataFrame, M: pd.Series, ech: pd.DataFrame, cap: pd.DataFrame,
               univ: str, tickers: list[str], liq: pd.DataFrame) -> tuple[list[dict], list[dict], dict]:
    Rtr, Rte = ms.decouper(R)
    Rtr, Rte = Rtr[tickers], Rte[tickers]

    F = features_5f(Rtr, M[M.index < DEBUT_TEST])
    Z, lab = segmenter(F)
    med = medoides(Z, lab)
    med_list = [med[c] for c in sorted(med)]

    lignes, poids = [], []

    def ajouter(nom: str, w: pd.Series) -> None:
        w = w[w > POIDS_MIN]
        w = w / w.sum()
        lignes.append(ligne(univ, nom, w, Rtr, Rte))
        for t, x in w.sort_values(ascending=False).items():
            poids.append({"Univers": univ, "Portefeuille": nom, "ticker": t, "poids": float(x)})

    # --- portefeuilles de clusters (un titre par cluster)
    w_ew = pd.Series(1.0 / K, index=med_list)
    ajouter("Clusters EW (1 titre par cluster)", w_ew)
    ajouter("Clusters Markowitz (mêmes médoïdes)", ms.optimiser(Rtr, med_list, "sharpe"))
    ajouter("Clusters variance minimale (mêmes médoïdes)", ms.optimiser(Rtr, med_list, "variance"))

    # --- références sur l'univers complet
    ajouter("Markowitz Sharpe complet", ms.optimiser(Rtr, tickers, "sharpe"))
    ajouter("Markowitz variance minimale complète", ms.optimiser(Rtr, tickers, "variance"))
    ajouter("1/N", pd.Series(1.0 / len(tickers), index=tickers))
    ajouter("HRP", hrp_poids(Rtr))

    # --- contrôle : Markowitz sur les 3 titres les plus liquides (sans clustering)
    top3 = [t for t in liq.index if t in tickers][:3]
    ajouter("Top-3 liquidité Markowitz (contrôle)", ms.optimiser(Rtr, top3, "sharpe"))

    return lignes, poids, {"Z": Z, "lab": lab, "med": med, "F": F}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    R, ech, cap, t, univ75, univ57 = ms.charger()
    Rtr, Rte = ms.decouper(R)
    Mtr = t[t.index < DEBUT_TEST]
    print(f"Train : {Rtr.index.min():%d/%m/%Y} → {Rtr.index.max():%d/%m/%Y} ({len(Rtr)} séances) ; "
          f"test : {Rte.index.min():%d/%m/%Y} → {Rte.index.max():%d/%m/%Y} ({len(Rte)} séances)")

    toutes, tous_poids, infos = [], [], {}
    for univ, tickers in [("75 titres", univ75), ("57 liquides", univ57)]:
        liq = ms.liquidite_train(ech, cap, tickers)
        lignes, poids, info = construire(R, t, ech, cap, univ, tickers, liq)
        toutes += lignes
        tous_poids += poids
        infos[univ] = info
        print(f"  {univ} : k={K}, médoïdes = {', '.join(info['med'][c] for c in sorted(info['med']))}")

    # --- Tunindex (référence, pas de choix)
    ti, to = t[t.index < DEBUT_TEST], t[t.index >= DEBUT_TEST]
    d = {"Univers": "marché", "Portefeuille": "Tunindex", "N": np.nan}
    for k, v in performance_indice(ti).items():
        d[f"{k}_IS"] = v
    for k, v in performance_indice(to).items():
        d[f"{k}_OOS"] = v
    d["titres"] = "TUNINDEX"
    toutes.append(d)

    df = pd.DataFrame(toutes)
    cols = ["Univers", "Portefeuille", "N",
            "rendement_IS", "volatilite_IS", "sharpe_IS", "sortino_IS", "drawdown_max_IS", "turnover_annuel_IS",
            "rendement_OOS", "volatilite_OOS", "sharpe_OOS", "sortino_OOS", "drawdown_max_OOS", "turnover_annuel_OOS",
            "titres"]
    df[cols].to_csv(OUT / "resultats_extension_a.csv", index=False, float_format="%.6f")
    pd.DataFrame(tous_poids).to_csv(OUT / "poids_extension_a.csv", index=False, float_format="%.6f")

    # --- clusters, médoïdes et profils
    med_lignes, cl_lignes = [], []
    for univ, info in infos.items():
        F, Z, lab, med = info["F"], info["Z"], info["lab"], info["med"]
        for tk in lab.index:
            cl = int(lab[tk])
            cl_lignes.append({"Univers": univ, "ticker": tk, "cluster": cl,
                              "medoide": tk == med[cl],
                              "distance_au_centre": float(np.linalg.norm(Z.loc[tk].values - Z[lab == cl].mean().values))})
        for c in sorted(med):
            g = F[lab == c]
            med_lignes.append({"Univers": univ, "cluster": c, "taille": int(len(g)), "medoide": med[c],
                               **{f"{x}_median": float(g[x].median()) for x in FEATURES}})
    pd.DataFrame(cl_lignes).to_csv(OUT / "clusters_train.csv", index=False, float_format="%.6f")
    pd.DataFrame(med_lignes).to_csv(OUT / "medoides.csv", index=False, float_format="%.6f")
    for univ, info in infos.items():
        info["F"].to_csv(OUT / f"features_train_{univ.split()[0]}.csv", float_format="%.6f")

    # --- lecture sectorielle (classification BVMT)
    sect = pd.read_csv(RACINE / "data" / "processed" / "secteurs.csv").set_index("ticker")
    sec_lignes = []
    for univ, info in infos.items():
        lab = info["lab"]
        d = pd.DataFrame({"cluster": lab, "secteur": sect.loc[lab.index, "secteur"]})
        ct = pd.crosstab(d.cluster, d.secteur)
        for c in ct.index:
            for s in ct.columns:
                sec_lignes.append({"Univers": univ, "cluster": int(c), "secteur": s,
                                   "n": int(ct.loc[c, s]),
                                   "part_cluster": float(ct.loc[c, s] / ct.loc[c].sum()),
                                   "part_secteur": float(ct.loc[c, s] / ct[s].sum())})
    pd.DataFrame(sec_lignes).to_csv(OUT / "secteurs_clusters.csv", index=False, float_format="%.6f")

    # --- figures
    plt.rcParams.update({"font.size": 10, "axes.grid": True, "grid.alpha": 0.3})

    # nuage des clusters dans le plan PC1-PC2 (calculé sur le train)
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    for a, univ in zip(axes, ["75 titres", "57 liquides"]):
        info = infos[univ]
        P = PCA(n_components=2, random_state=GRAINE).fit_transform(info["Z"])
        for c in sorted(info["lab"].unique()):
            m = (info["lab"] == c).values
            a.scatter(P[m, 0], P[m, 1], s=26, label=f"cluster {c} ({(info['lab'] == c).sum()})")
        for c, tk in info["med"].items():
            i = list(info["Z"].index).index(tk)
            a.scatter(P[i, 0], P[i, 1], s=180, facecolors="none", edgecolors="k", lw=1.6)
            a.annotate(tk, (P[i, 0], P[i, 1]), xytext=(5, 4), textcoords="offset points",
                       fontsize=8, fontweight="bold")
        a.set_title(f"{univ} — k = {K}, train 2023-2025")
        a.set_xlabel("PC1"); a.legend(fontsize=7)
    axes[0].set_ylabel("PC2")
    fig.suptitle("Clusters d'apprentissage et médoïdes (cercles noirs)", fontweight="bold")
    fig.tight_layout(); fig.savefig(OUT / "clusters_train.png", dpi=160); plt.close(fig)

    # composition sectorielle des clusters
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    for a, univ in zip(axes, ["75 titres", "57 liquides"]):
        lab = infos[univ]["lab"]
        d = pd.DataFrame({"cluster": lab, "secteur": sect.loc[lab.index, "secteur"]})
        ct = pd.crosstab(d.cluster, d.secteur, normalize="index")
        ct.plot(kind="bar", stacked=True, ax=a, colormap="tab20", width=0.7)
        a.set_title(univ); a.set_xlabel("cluster"); a.set_ylabel("part des titres du cluster")
        a.legend(fontsize=6, bbox_to_anchor=(1, 1), title="secteur")
        a.tick_params(axis="x", rotation=0)
    fig.suptitle("Composition sectorielle des clusters (train 2023-2025, classification BVMT)", fontweight="bold")
    fig.tight_layout(); fig.savefig(OUT / "secteurs_clusters.png", dpi=160); plt.close(fig)

    # performance cumulée OOS
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.6), sharey=False)
    for a, univ in zip(axes, ["75 titres", "57 liquides"]):
        for nom in ["Clusters EW (1 titre par cluster)", "Clusters Markowitz (mêmes médoïdes)",
                    "Markowitz Sharpe complet", "1/N", "HRP"]:
            w = pd.read_csv(OUT / "poids_extension_a.csv")
            w = w[(w.Univers == univ) & (w.Portefeuille == nom)].set_index("ticker")["poids"]
            rr = np.expm1(Rte[w.index].values) @ w.values
            a.plot(Rte.index, np.exp(np.log1p(rr).cumsum()), label=nom, lw=1.6)
        ti = t[t.index >= DEBUT_TEST]
        a.plot(ti.index, np.exp(ti.cumsum()), label="Tunindex", c="k", lw=1.2, ls="--")
        a.set_title(univ); a.set_ylabel("valeur (base 1)")
        a.tick_params(axis="x", rotation=30)
    axes[0].legend(fontsize=7)
    fig.suptitle("Performance hors échantillon (2026), poids fixés sur 2023-2025", fontweight="bold")
    fig.tight_layout(); fig.savefig(OUT / "performance_oos.png", dpi=160); plt.close(fig)

    # drawdown OOS (mêmes portefeuilles que la figure de performance)
    poids_df = pd.DataFrame(tous_poids)
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.4), sharey=True)
    for a, univ in zip(axes, ["75 titres", "57 liquides"]):
        for nom in ["Clusters EW (1 titre par cluster)", "Clusters Markowitz (mêmes médoïdes)",
                    "Markowitz Sharpe complet", "1/N", "HRP"]:
            w = poids_df[(poids_df.Univers == univ) & (poids_df.Portefeuille == nom)].set_index("ticker")["poids"]
            rr = np.expm1(Rte[w.index].values) @ w.values
            valeur = np.exp(np.log1p(rr).cumsum())
            a.plot(Rte.index, valeur / np.maximum.accumulate(valeur) - 1.0, label=nom, lw=1.6)
        ti = t[t.index >= DEBUT_TEST]
        valeur = np.exp(ti.cumsum())
        a.plot(ti.index, valeur / np.maximum.accumulate(valeur) - 1.0, label="Tunindex", c="k", lw=1.2, ls="--")
        a.set_title(univ); a.set_ylabel("drawdown")
        a.tick_params(axis="x", rotation=30)
    axes[0].legend(fontsize=7)
    fig.suptitle("Drawdown hors échantillon (2026), poids fixés sur 2023-2025", fontweight="bold")
    fig.tight_layout(); fig.savefig(OUT / "drawdown_oos.png", dpi=160); plt.close(fig)

    # barres Sharpe / Sortino OOS
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.4), sharey=True)
    for a, univ in zip(axes, ["75 titres", "57 liquides"]):
        g = df[(df.Univers == univ) & (df.Portefeuille != "Markowitz variance minimale complète")]
        x = np.arange(len(g)); larg = 0.38
        a.bar(x - larg / 2, g.sharpe_OOS, larg, label="Sharpe OOS", color="#1F3A5F")
        a.bar(x + larg / 2, g.sortino_OOS, larg, label="Sortino OOS", color="#E07A1F")
        a.set_xticks(x); a.set_xticklabels([n.replace(" (", "\n(") for n in g.Portefeuille], rotation=35, ha="right", fontsize=7)
        a.set_title(univ)
    axes[0].set_ylabel("ratio"); axes[0].legend(fontsize=8)
    fig.suptitle("Sharpe et Sortino hors échantillon (2026)", fontweight="bold")
    fig.tight_layout(); fig.savefig(OUT / "sharpe_sortino_oos.png", dpi=160); plt.close(fig)

    # --- résumé console
    print("\nRésultats (Sharpe / Sortino OOS) :")
    print(df[["Univers", "Portefeuille", "N", "sharpe_IS", "sharpe_OOS", "sortino_OOS",
              "drawdown_max_OOS", "turnover_annuel_OOS"]].round(3).to_string(index=False))
    print(f"\nFichiers écrits dans {OUT}")


if __name__ == "__main__":
    main()
