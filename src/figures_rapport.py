"""Figures du rapport, réutilisées par le notebook complet.

Chaque fonction reprend le code qui a produit la figure correspondante dans
`reports/rapport/figures/` (notebooks S3, S4, S4b, scripts `extension_a.py`,
`comparaison_finale.py`, `markowitz_monte_carlo.py`) : mêmes tailles, mêmes
couleurs, mêmes titres, mêmes annotations. Le notebook recalcule les données,
puis appelle ces fonctions, de sorte que ses figures soient celles du rapport.
"""
from __future__ import annotations

import contextlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

NAVY, ORANGE, BLUE, GREEN = "#1F3A5F", "#E07A1F", "#4C78A8", "#2E8B57"
RED, GREY = "#E45756", "#8A94A6"

COULEURS = {
    "Markowitz Sharpe (univers complet)": "#1F3A5F",
    "Markowitz Sharpe (top-N retenu)": "#4A7FB5",
    "Markowitz Sharpe (3 médoïdes)": "#C0392B",
    "Clusters k=3 (médoïdes EW)": "#E07A1F",
    "1/N (univers complet)": "#2E8B57",
    "HRP (univers complet)": "#8E44AD",
}


@contextlib.contextmanager
def style_rapport():
    """Style des scripts d'origine : matplotlib par défaut, plus la grille.

    Le notebook fixe les mêmes rcParams que les scripts (`figure.dpi` 110, grille
    d'alpha 0,3) ; ce contexte ne sert donc qu'à garder les fonctions lisibles et à
    pouvoir les appeler depuis un script qui aurait un autre style.
    """
    ancien = plt.rcParams.copy()
    plt.rcParams.update({"figure.dpi": 110, "axes.grid": True, "grid.alpha": 0.3})
    try:
        yield
    finally:
        plt.rcParams.update(ancien)


# --------------------------------------------------------------------- données
def liquidite(U: pd.Series, seuil: float = 0.60):
    """Part des séances échangées, 75 titres triés (figure du rapport, §données)."""
    with style_rapport():
        u = U.dropna().sort_values()
        peu = u.values < seuil
        fig, ax = plt.subplots(figsize=(11, 3.6))
        ax.bar(range(len(u)), u.values, width=0.78,
               color=[ORANGE if p else NAVY for p in peu])
        ax.axhline(seuil, color=RED, ls="--", lw=1.4)
        ax.text(1.5, seuil + 0.025, "seuil 60 %", color=RED, fontsize=10)
        ax.set_xticks(range(len(u)))
        ax.set_xticklabels(u.index, rotation=90, fontsize=7)
        ax.set_ylabel("séances échangées")
        ax.set_ylim(0, 1.02)
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
        ax.set_title("Part des séances avec au moins une transaction "
                     "(orange : 18 titres peu liquides)")
        fig.tight_layout()
        return fig


def biat(cot: pd.DataFrame, ops: pd.DataFrame):
    """Cours brut et ajusté de BIAT (figure du rapport, §données)."""
    with style_rapport():
        b = cot.set_index("date").sort_index()
        fig, ax = plt.subplots(figsize=(11, 3.8))
        ax.plot(b.index, b["cloture"], color=GREY, lw=1.2,
                label="cours de clôture brut")
        ax.plot(b.index, b["cloture_ajustee"], color=NAVY, lw=1.6,
                label="cours ajusté (base des calculs)")
        for d in ops["date"]:
            ax.axvline(d, color=ORANGE, ls=":", lw=1.4)
        ax.set_ylabel("TND")
        ax.set_title("BIAT : cours brut et ajusté ; pointillés orange = "
                     "opérations sur titres (facteur ≠ 1)")
        ax.legend(loc="upper left")
        fig.tight_layout()
        return fig


def correlations(F7: pd.DataFrame, lib: dict):
    """Corrélations Pearson et Spearman des sept features (figure du rapport)."""
    with style_rapport():
        corr_p = F7.corr(method="pearson")
        corr_s = F7.corr(method="spearman")
        fig, ax = plt.subplots(1, 2, figsize=(15.5, 5.6))
        fig.subplots_adjust(wspace=0.35)
        for a, (m, t) in zip(ax, [(corr_p, "Pearson"), (corr_s, "Spearman")]):
            im = a.imshow(m.values, cmap="RdBu_r", vmin=-1, vmax=1)
            n = m.shape[0]
            a.set_xticks(range(n))
            a.set_yticks(range(n))
            a.set_xticklabels([lib[c] for c in m.columns], rotation=45, ha="right")
            a.set_yticklabels([lib[c] for c in m.index])
            for i in range(n):
                for j in range(n):
                    v = m.values[i, j]
                    a.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=9,
                           color="white" if abs(v) > 0.6 else "black",
                           fontweight="bold" if (abs(v) >= 0.85 and i != j) else "normal")
            a.set_title(f"Corrélation {t} entre features (75 titres)")
            a.grid(False)
        fig.colorbar(im, ax=ax, shrink=0.8)
        return fig


# ------------------------------------------------------------------- Markowitz
def frontiere(vol: pd.Series, mu: pd.Series, front: pd.DataFrame, perf, w_ms, w_gmv,
              liq: pd.Series, rf: float):
    """Nuage des 75 titres, frontière efficiente et points remarquables."""
    with style_rapport():
        fig, ax = plt.subplots(figsize=(9, 6))
        ax.scatter(vol[liq], mu[liq], s=18, c="#4C78A8",
                   label=f"titres liquides ({(liq).sum()})")
        ax.scatter(vol[~liq], mu[~liq], s=18, c="#E45756", marker="x",
                   label=f"titres peu liquides ({(~liq).sum()})")
        ax.plot(front.volatilite, front.rendement, c="black", lw=2,
                label="frontière efficiente (w ≥ 0)")
        r, v, s = perf(w_ms)
        ax.scatter(v, r, marker="*", s=250, c="gold", ec="k", zorder=5,
                   label=f"Sharpe max ({s:.2f})")
        r, v, s = perf(w_gmv)
        ax.scatter(v, r, marker="D", s=70, c="green", ec="k", zorder=5,
                   label="variance min. (w ≥ 0)")
        r, v, s = perf(np.full(len(mu), 1 / len(mu)))
        ax.scatter(v, r, marker="s", s=60, c="gray", ec="k", zorder=5, label="1/N")
        x = np.linspace(0, 0.11, 10)
        ax.plot(x, rf + perf(w_ms)[2] * x, ls="--", c="goldenrod", lw=1,
                label="droite de marché des capitaux")
        ax.axhline(rf, c="gray", lw=0.8, ls=":")
        ax.text(0.345, rf + 0.012, "r_f = 6,77 %", color="gray", fontsize=8)
        for tk in ["PLTU", "SIMPA", "BHASS"]:
            if tk in vol.index:
                ax.annotate(tk, (vol[tk], mu[tk]), fontsize=8, color="#E45756")
        ax.set_xlabel("Volatilité annualisée")
        ax.set_ylabel("Rendement annualisé (log)")
        ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
        ax.set_title("BVMT, 75 titres, 03/01/2023 – 03/11/2026")
        ax.set_ylim(-0.45, 0.75)
        ax.legend(fontsize=8, loc="lower left", framealpha=0.95)
        ax.grid(alpha=0.3)
        fig.tight_layout()
        return fig


# ---------------------------------------------------------------- segmentation
def acp(var, n80, charges, scores, info, titre):
    """ACP : variance expliquée et plan PC1-PC2 (figure du rapport, S4)."""
    with style_rapport():
        fig, ax = plt.subplots(1, 2, figsize=(14, 5.5),
                               gridspec_kw={"width_ratios": [1, 1.4]})
        x = np.arange(1, len(var) + 1)
        ax[0].bar(x, var.variance_expliquee, color=BLUE, label="variance expliquée")
        ax[0].plot(x, var.variance_cumulee, "o-", c="black", label="variance cumulée")
        ax[0].axhline(0.8, ls="--", c=RED, lw=1)
        ax[0].text(len(var) - 0.4, 0.82, "80 %", color=RED, ha="right")
        ax[0].axvline(n80, ls=":", c="gray")
        ax[0].set_xticks(x)
        ax[0].set_xticklabels(var.index)
        ax[0].yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
        ax[0].set_title(f"Variance expliquée ({n80} composantes pour 80 %)")
        ax[0].legend(loc="center right")
        liq = info.liquide.reindex(scores.index)
        ax[1].scatter(scores.PC1[liq], scores.PC2[liq], s=22, c=BLUE, label="liquide")
        ax[1].scatter(scores.PC1[~liq], scores.PC2[~liq], s=30, c=RED, marker="x",
                      label="peu liquide")
        lim = np.abs(scores[["PC1", "PC2"]]).max().max()
        for f, (a, b) in charges[["PC1", "PC2"]].iterrows():
            ax[1].arrow(0, 0, a * lim * 0.6, b * lim * 0.6, color="gray", alpha=0.7,
                        head_width=0.08 * lim / 6)
            ax[1].text(a * lim * 0.67, b * lim * 0.67, f, fontsize=8, color="dimgray",
                       ha="center")
        loin = (scores.PC1 ** 2 + scores.PC2 ** 2).sort_values(ascending=False).index[:8]
        for t in loin:
            ax[1].annotate(t, (scores.PC1[t], scores.PC2[t]), fontsize=8,
                           xytext=(3, 3), textcoords="offset points")
        ax[1].set_xlabel(f"PC1 ({var.variance_expliquee.iloc[0]:.0%})")
        ax[1].set_ylabel(f"PC2 ({var.variance_expliquee.iloc[1]:.0%})")
        ax[1].set_title("Titres dans le plan PC1-PC2 (flèches : charges des features)")
        ax[1].legend()
        fig.suptitle(titre, fontweight="bold")
        fig.tight_layout()
        return fig


def choix_k_multi(tabs, kret, titre, coude):
    """Choix de k sur plusieurs espaces (figure du rapport, S4)."""
    crit = [("inertie", "Coude (inertie)", None), ("silhouette", "Silhouette ↑", "max"),
            ("calinski_harabasz", "Calinski-Harabasz ↑", "max"),
            ("davies_bouldin", "Davies-Bouldin ↓", "min")]
    with style_rapport():
        fig, ax = plt.subplots(len(tabs), 4, figsize=(16, 3.1 * len(tabs)),
                               sharex=True, squeeze=False)
        for i, (nom, t) in enumerate(tabs.items()):
            for j, (c, lab, sens) in enumerate(crit):
                a = ax[i, j]
                a.plot(t.index, t[c], "o-", c=BLUE)
                vote = (coude(list(t.index), t.inertie.tolist()) if sens is None
                        else (t[c].idxmax() if sens == "max" else t[c].idxmin()))
                a.scatter([vote], [t.loc[vote, c]], marker="*", s=260, c="gold", ec="k",
                          zorder=6, label="meilleur k du critère")
                a.axvline(kret[nom], c=RED, ls="--", lw=1.5, label="k retenu")
                if i == 0 and j == 0:
                    a.legend(fontsize=7, loc="upper right")
                a.axvspan(2.6, 3.4, color="orange", alpha=0.08)
                a.axvspan(7.6, 8.4, color="orange", alpha=0.08)
                if i == 0:
                    a.set_title(lab)
                if j == 0:
                    a.set_ylabel(f"Espace {nom}", fontweight="bold")
                if i == len(tabs) - 1:
                    a.set_xlabel("k")
        fig.suptitle(titre + " — étoile : meilleur k de chaque critère ; trait rouge : "
                     "k retenu (vote) ; zones orange : bords de la plage", fontweight="bold")
        fig.tight_layout()
        return fig


def choix_k(t, k_ret, titre, coude):
    """Choix de k sur un espace (figure du rapport, S4b)."""
    crit = [("inertie", "Coude (inertie)", None), ("silhouette", "Silhouette ↑", "max"),
            ("calinski_harabasz", "Calinski-Harabasz ↑", "max"),
            ("davies_bouldin", "Davies-Bouldin ↓", "min")]
    with style_rapport():
        fig, ax = plt.subplots(1, 4, figsize=(16, 3.4))
        for a, (c, lab, sens) in zip(ax, crit):
            a.plot(t.index, t[c], "o-", c=BLUE)
            vote = (coude(list(t.index), t.inertie.tolist()) if sens is None
                    else (t[c].idxmax() if sens == "max" else t[c].idxmin()))
            a.scatter([vote], [t.loc[vote, c]], marker="*", s=260, c="gold", ec="k",
                      zorder=6, label="meilleur k du critère")
            a.axvline(k_ret, c=RED, ls="--", lw=1.5, label="k retenu")
            a.set_title(lab)
            a.set_xlabel("k")
        ax[0].legend(fontsize=7)
        fig.suptitle(titre, fontweight="bold")
        fig.tight_layout()
        return fig


def scores_if(SC, SIG, titre, taux_if, taux_retenu):
    """Scores Isolation Forest par espace (figure du rapport, S4)."""
    with style_rapport():
        fig, ax = plt.subplots(1, len(SC.columns), figsize=(16, 4.6), squeeze=False)
        ax = ax[0]
        for a, c in zip(ax, SC.columns):
            nom = c.replace("score_if_", "")
            s = SC[c].sort_values(ascending=False)
            n5 = int(np.ceil(taux_retenu * len(s)))
            couleurs = [RED if i < n5 else BLUE for i in range(len(s))]
            a.bar(range(len(s)), s.values, color=couleurs, width=0.85)
            for taux, ls in zip(taux_if, [":", "--", "-.", "-"]):
                n = int(np.ceil(taux * len(s)))
                a.axvline(n - 0.5, ls=ls, c="gray", lw=0.9)
                a.text(n - 0.4, s.max() * (1.0 - 0.04 * taux_if.index(taux)),
                       f"{taux:.0%}", fontsize=7, color="gray")
            for i, t in enumerate(s.index[:8]):
                a.text(i, s.iloc[i] + 0.004, t, rotation=90, fontsize=7,
                       ha="center", va="bottom")
            a.set_ylim(s.min() * 0.95, s.max() * 1.18)
            a.set_title(f"Espace {nom}")
            a.set_xlabel("titres triés par score")
            a.set_xticks([])
        ax[0].set_ylabel("score d'anomalie (plus haut = plus anormal)")
        fig.suptitle(titre + f" — en rouge : signalés à {taux_retenu:.0%} ; "
                     "traits : seuils 3, 5, 8, 10 %", fontweight="bold")
        fig.tight_layout()
        return fig


def clusters_s4(ESP, CL, SIG, pcs, titre, taux):
    """Clusters k-means dans trois espaces (figure du rapport, S4)."""
    with style_rapport():
        fig, ax = plt.subplots(1, 3, figsize=(18, 5.6))
        vues = [("RV", ESP["RV"].iloc[:, 0], ESP["RV"].iloc[:, 1],
                 "rendement standardisé", "volatilité standardisée"),
                ("7F", pcs.PC1, pcs.PC2, "PC1", "PC2"),
                ("ACP", pcs.PC1, pcs.PC2, "PC1", "PC2")]
        cmap = plt.get_cmap("tab10")
        for a, (nom, x, y, xl, yl) in zip(ax, vues):
            lab = CL[f"cluster_{nom}"]
            for k in sorted(lab.unique()):
                m = lab == k
                a.scatter(x[m], y[m], s=30, color=cmap(k - 1),
                          label=f"cluster {k} ({m.sum()})")
            s = SIG[(nom, taux)]
            a.scatter(x[s], y[s], s=170, facecolors="none", edgecolors="black",
                      lw=1.6, label=f"anomalie IF ({taux:.0%})")
            for t in lab.index[s]:
                a.annotate(t, (x[t], y[t]), fontsize=8, xytext=(5, 4),
                           textcoords="offset points", fontweight="bold")
            a.set_xlabel(xl)
            a.set_ylabel(yl)
            a.set_title(f"Espace {nom} : k = {lab.nunique()}"
                        + (" (affiché dans le plan PC1-PC2)" if nom != "RV" else ""))
            a.legend(fontsize=7, loc="best")
        fig.suptitle(titre, fontweight="bold")
        fig.tight_layout()
        return fig


def clusters_7f_5f(P, lab7, lab5, an7, an5, k5):
    """Clusters 7 features et 5 features dans le même plan (figure du rapport)."""
    with style_rapport():
        fig, ax = plt.subplots(1, 2, figsize=(15, 5.4), sharex=True, sharey=True)
        paires = [(lab7, "7 features, k = 3", an7), (lab5, f"5 features, k = {k5}", an5)]
        for a, (lab, titre, an) in zip(ax, paires):
            for c in sorted(lab.unique()):
                m = lab == c
                a.scatter(P.PC1[m], P.PC2[m], s=28, label=f"cluster {c} ({m.sum()})")
            for t in an.index[np.asarray(an, dtype=bool)]:
                a.scatter(P.PC1[t], P.PC2[t], s=170, facecolors="none", edgecolors="k",
                          lw=1.5)
                a.annotate(t, (P.PC1[t], P.PC2[t]), xytext=(5, 4),
                           textcoords="offset points", fontsize=8, fontweight="bold")
            a.set_title(titre + " — cercles : anomalies IF à 5 %")
            a.set_xlabel("PC1 (de l'espace 5F)")
            a.legend(fontsize=8)
        ax[0].set_ylabel("PC2 (de l'espace 5F)")
        fig.suptitle("Clusters affichés dans le même plan PC1-PC2 (calculé sur les "
                     "5 features) pour comparer", fontweight="bold")
        fig.tight_layout()
        return fig


# ------------------------------------------------------------- 500 simulations
def simulations_mc(distributions):
    """Distribution du Sharpe des 500 sous-univers (figure du rapport, §Markowitz)."""
    with style_rapport():
        fig, axes = plt.subplots(2, 2, figsize=(12.5, 7.2), sharey="row")
        for ligne, nom in enumerate(["Sharpe max.", "Variance min."]):
            for col, univ in enumerate(["74 titres", "57 liquides"]):
                a = axes[ligne, col]
                vals, p_complet, p_un, p_ti = distributions[(univ, nom)]
                a.hist(vals, bins=35, color="#4A7FB5", alpha=0.75, edgecolor="white")
                a.axvline(vals.mean(), color=ORANGE, lw=2,
                          label=f"moyenne {vals.mean():.2f}")
                a.axvline(p_complet["sharpe"], color=NAVY, lw=2,
                          label=f"portefeuille complet {p_complet['sharpe']:.2f}")
                a.axvline(p_un["sharpe"], color=GREEN, lw=1.6, ls="--",
                          label=f"1/N {p_un['sharpe']:.2f}")
                a.axvline(p_ti["sharpe"], color="black", lw=1.3, ls=":",
                          label=f"Tunindex {p_ti['sharpe']:.2f}")
                a.set_title(f"{univ} — {nom}")
                a.set_xlabel("Sharpe OOS (2026)")
                a.grid(alpha=0.3)
        axes[0, 0].set_ylabel("nombre de simulations")
        axes[1, 0].set_ylabel("nombre de simulations")
        axes[0, 0].legend(fontsize=7)
        fig.suptitle("Markowitz classique : 500 sous-univers tirés au hasard "
                     "(même taille que le portefeuille complet)", fontweight="bold")
        fig.tight_layout()
        return fig


# --------------------------------------------------- synthèse poids statiques
def synthese_sharpe(df: pd.DataFrame, univ: str):
    """Barres Sharpe IS/OOS, poids statiques (figure du rapport, §combinaison)."""
    with style_rapport():
        g = df[(df.Univers == univ) & (~df.Strategie.str.contains("top-N"))].copy()
        x = np.arange(len(g))
        fig, ax = plt.subplots(figsize=(10.5, 4.6))
        ax.bar(x - 0.2, g.sharpe_IS, 0.4, label="Sharpe IS (2023-2025)", color=GREY)
        ax.bar(x + 0.2, g.sharpe_OOS, 0.4, label="Sharpe OOS (2026)", color=NAVY)
        ax.axhline(0, color="black", lw=0.8)
        ax.set_xticks(x)
        ax.set_xticklabels([s.replace(" (", "\n(") for s in g.Strategie],
                           rotation=30, ha="right", fontsize=8)
        ax.set_ylabel("ratio de Sharpe")
        ax.set_title(f"Sharpe IS et OOS — {univ} — poids estimés sur le train, "
                     "appliqués sans rééquilibrage")
        ax.legend(fontsize=8)
        ax.grid(axis="y", alpha=0.3)
        fig.tight_layout()
        return fig


def valeur_oos(series: dict, t: pd.Series, index_test: pd.DatetimeIndex,
               drawdown: bool = False):
    """Valeur cumulée ou drawdown OOS, poids statiques (figure du rapport)."""
    with style_rapport():
        fig, axes = plt.subplots(1, 2, figsize=(13, 4.6))
        noms = ["Markowitz Sharpe (univers complet)",
                "Markowitz Sharpe (3 médoïdes)",
                "Clusters k=3 (médoïdes EW)",
                "1/N (univers complet)"]
        for a, univ in zip(axes, ["75 titres", "57 liquides"]):
            for nom in noms:
                lr = series[(univ, nom)]
                valeur = np.exp(lr.cumsum())
                y = (valeur / np.maximum.accumulate(valeur) - 1.0
                     if drawdown else valeur)
                a.plot(lr.index, y, label=nom, lw=1.6, color=COULEURS[nom])
            ind = t.reindex(index_test)
            valeur = np.exp(ind.cumsum())
            y = valeur / np.maximum.accumulate(valeur) - 1.0 if drawdown else valeur
            a.plot(ind.index, y, label="Tunindex", color="black", lw=1.2, ls="--")
            a.set_title(univ)
            a.set_ylabel("drawdown" if drawdown else "valeur (base 1)")
            a.tick_params(axis="x", rotation=30)
            a.grid(alpha=0.3)
        axes[0].legend(fontsize=7)
        titre = ("Drawdown hors échantillon (2026), poids statiques (aucun rééquilibrage)"
                 if drawdown else
                 "Valeur cumulée hors échantillon (2026), poids statiques "
                 "(aucun rééquilibrage)")
        fig.suptitle(titre, fontweight="bold")
        fig.tight_layout()
        return fig


# ---------------------------------------------------------------- Extension A
def ea_clusters(infos: dict, K: int):
    """Nuage des clusters d'apprentissage et médoïdes (figure du rapport)."""
    with style_rapport():
        fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
        for a, univ in zip(axes, ["75 titres", "57 liquides"]):
            info = infos[univ]
            from sklearn.decomposition import PCA
            P = PCA(n_components=2, random_state=42).fit_transform(info["Z"])
            for c in sorted(info["lab"].unique()):
                m = (info["lab"] == c).values
                a.scatter(P[m, 0], P[m, 1], s=26,
                          label=f"cluster {c} ({(info['lab'] == c).sum()})")
            for c, tk in info["med"].items():
                i = list(info["Z"].index).index(tk)
                a.scatter(P[i, 0], P[i, 1], s=180, facecolors="none", edgecolors="k",
                          lw=1.6)
                a.annotate(tk, (P[i, 0], P[i, 1]), xytext=(5, 4),
                           textcoords="offset points", fontsize=8, fontweight="bold")
            a.set_title(f"{univ} — k = {K}, train 2023-2025")
            a.set_xlabel("PC1")
            a.legend(fontsize=7)
        axes[0].set_ylabel("PC2")
        fig.suptitle("Clusters d'apprentissage et médoïdes (cercles noirs)",
                     fontweight="bold")
        fig.tight_layout()
        return fig


def ea_secteurs(infos: dict, sect: pd.DataFrame):
    """Composition sectorielle des clusters (figure du rapport)."""
    with style_rapport():
        fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
        for a, univ in zip(axes, ["75 titres", "57 liquides"]):
            lab = infos[univ]["lab"]
            d = pd.DataFrame({"cluster": lab, "secteur": sect.loc[lab.index, "secteur"]})
            ct = pd.crosstab(d.cluster, d.secteur, normalize="index")
            ct.plot(kind="bar", stacked=True, ax=a, colormap="tab20", width=0.7)
            a.set_title(univ)
            a.set_xlabel("cluster")
            a.set_ylabel("part des titres du cluster")
            a.legend(fontsize=6, bbox_to_anchor=(1, 1), title="secteur")
            a.tick_params(axis="x", rotation=0)
        fig.suptitle("Composition sectorielle des clusters (train 2023-2025, "
                     "classification BVMT)", fontweight="bold")
        fig.tight_layout()
        return fig


def _poids(poids_df, univ, nom):
    return (poids_df[(poids_df.Univers == univ) & (poids_df.Portefeuille == nom)]
            .set_index("ticker")["poids"])


NOMS_EA = ["Clusters EW (1 titre par cluster)",
           "Clusters Markowitz (mêmes médoïdes)",
           "Markowitz Sharpe complet", "1/N", "HRP"]


def ea_performance(Rte: pd.DataFrame, t: pd.Series, poids_df: pd.DataFrame):
    """Performance cumulée OOS des portefeuilles Extension A (figure du rapport)."""
    with style_rapport():
        fig, axes = plt.subplots(1, 2, figsize=(13, 4.6), sharey=False)
        for a, univ in zip(axes, ["75 titres", "57 liquides"]):
            for nom in NOMS_EA:
                w = _poids(poids_df, univ, nom)
                rr = np.expm1(Rte[w.index].values) @ w.values
                a.plot(Rte.index, np.exp(np.log1p(rr).cumsum()), label=nom, lw=1.6)
            ti = t[t.index >= Rte.index.min()]
            a.plot(ti.index, np.exp(ti.cumsum()), label="Tunindex", c="k", lw=1.2, ls="--")
            a.set_title(univ)
            a.set_ylabel("valeur (base 1)")
            a.tick_params(axis="x", rotation=30)
        axes[0].legend(fontsize=7)
        fig.suptitle("Performance hors échantillon (2026), poids fixés sur 2023-2025",
                     fontweight="bold")
        fig.tight_layout()
        return fig


def ea_drawdown(Rte: pd.DataFrame, t: pd.Series, poids_df: pd.DataFrame):
    """Drawdown OOS des portefeuilles Extension A (figure du rapport)."""
    with style_rapport():
        fig, axes = plt.subplots(1, 2, figsize=(13, 4.4), sharey=True)
        for a, univ in zip(axes, ["75 titres", "57 liquides"]):
            for nom in NOMS_EA:
                w = _poids(poids_df, univ, nom)
                rr = np.expm1(Rte[w.index].values) @ w.values
                valeur = np.exp(np.log1p(rr).cumsum())
                a.plot(Rte.index, valeur / np.maximum.accumulate(valeur) - 1.0,
                       label=nom, lw=1.6)
            ti = t[t.index >= Rte.index.min()]
            valeur = np.exp(ti.cumsum())
            a.plot(ti.index, valeur / np.maximum.accumulate(valeur) - 1.0,
                   label="Tunindex", c="k", lw=1.2, ls="--")
            a.set_title(univ)
            a.set_ylabel("drawdown")
            a.tick_params(axis="x", rotation=30)
        axes[0].legend(fontsize=7)
        fig.suptitle("Drawdown hors échantillon (2026), poids fixés sur 2023-2025",
                     fontweight="bold")
        fig.tight_layout()
        return fig


def ea_sharpe_sortino(df: pd.DataFrame):
    """Barres Sharpe et Sortino OOS (figure du rapport, Extension A)."""
    with style_rapport():
        fig, axes = plt.subplots(1, 2, figsize=(13, 4.4), sharey=True)
        for a, univ in zip(axes, ["75 titres", "57 liquides"]):
            g = df[(df.Univers == univ)
                   & (df.Portefeuille != "Markowitz variance minimale complète")]
            x = np.arange(len(g))
            larg = 0.38
            a.bar(x - larg / 2, g.sharpe_OOS, larg, label="Sharpe OOS", color=NAVY)
            a.bar(x + larg / 2, g.sortino_OOS, larg, label="Sortino OOS", color=ORANGE)
            a.set_xticks(x)
            a.set_xticklabels([n.replace(" (", "\n(") for n in g.Portefeuille],
                              rotation=35, ha="right", fontsize=7)
            a.set_title(univ)
        axes[0].set_ylabel("ratio")
        axes[0].legend(fontsize=8)
        fig.suptitle("Sharpe et Sortino hors échantillon (2026)", fontweight="bold")
        fig.tight_layout()
        return fig
