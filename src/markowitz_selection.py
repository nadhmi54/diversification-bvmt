"""Markowitz avec sélection du nombre de titres N et de la combinaison.

Découpe temporelle : apprentissage (train) = séances < 2026-01-01, test = séances >= 2026-01-01.
Tous les choix (titres, N, poids) sont faits sur le train ; le test ne sert qu'à mesurer.

Trois approches de sélection, chacune pour deux objectifs (Sharpe maximal, variance minimale) :
  a. Top-N par liquidité calculée sur le train (N = 5, 10, ...).
  b. Seuil de poids : Markowitz sur l'univers complet, on garde les titres de poids > seuil
     (1, 2, 5 %) et on ré-optimise sur ce sous-ensemble.
  c. Combinaison : ajout glouton (forward greedy) jusqu'à N = 20, et recherche aléatoire de
     1 000 sous-ensembles de 10 titres.

Contraintes : poids >= 0, somme = 1 (pas de vente à découvert).
Le vrai optimum sous contrainte de cardinalité (exactement N titres) est un problème
quadratique en nombres mixtes (MIQP) ; le glouton et la recherche aléatoire sont des
heuristiques, sans garantie d'optimalité.

Lancer depuis la racine du projet :  python src/markowitz_selection.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import optimize

RACINE = Path(__file__).resolve().parent.parent
P = RACINE / "data" / "processed"
S3 = RACINE / "data" / "s3"
OUT = RACINE / "reports" / "comparaison_markowitz_clusters"

GRAINE = 42
JOURS = 252
RF = float(np.log(1.07))                 # taux sans risque continu, ln(1,07)
DEBUT_TEST = pd.Timestamp("2026-01-01")
SEUILS = [0.01, 0.02, 0.05]
N_GREEDY = [10, 20]
N_GREEDY_MAX = 20
N_ALEA, TAILLE_ALEA = 1000, 10
POIDS_MIN_AFFICHE = 1e-4


# ------------------------------------------------------------------ données
def charger():
    c = pd.read_csv(P / "cotations_long.csv", parse_dates=["date"],
                    usecols=["date", "ticker", "rendement_log", "echange", "capitaux", "cloture_ajustee"])
    q = pd.read_csv(P / "qualite_par_titre.csv").dropna(subset=["ticker"])
    tickers_75 = pd.read_csv(S3 / "features_titres.csv")["ticker"].tolist()

    non_cote = q["motif_exclusion"].fillna("").str.startswith("non coté")
    univ75 = sorted(set(q.loc[~non_cote, "ticker"]) & set(tickers_75))
    retenu = q["retenu"].astype(str).str.lower().eq("true")
    univ57 = sorted(set(q.loc[retenu, "ticker"]) & set(univ75))
    assert len(univ75) == 75 and len(univ57) == 57, (len(univ75), len(univ57))

    c = c[c.ticker.isin(univ75)]
    R = c.pivot(index="date", columns="ticker", values="rendement_log").sort_index()
    R = R.iloc[1:]                                    # première séance : pas de rendement
    assert R.notna().all().all(), "rendements manquants"
    ech = c.pivot(index="date", columns="ticker", values="echange").sort_index().astype(bool)
    cap = c.pivot(index="date", columns="ticker", values="capitaux").sort_index()

    t = pd.read_csv(P / "tunindex.csv", parse_dates=["date"]).set_index("date")["rendement_log"].reindex(R.index)
    return R, ech, cap, t, univ75, univ57


def decouper(R):
    tr, te = R[R.index < DEBUT_TEST], R[R.index >= DEBUT_TEST]
    assert tr.index.max() < DEBUT_TEST <= te.index.min()
    return tr, te


def liquidite_train(ech, cap, tickers):
    """Classement par liquidité, calculé uniquement sur les séances du train."""
    e, k = ech.loc[ech.index < DEBUT_TEST, tickers], cap.loc[cap.index < DEBUT_TEST, tickers]
    d = pd.DataFrame({"part_seances_echangees_train": e.mean(),
                      "capitaux_median_train": k.where(e).median().fillna(0.0)})
    return d.sort_values(["part_seances_echangees_train", "capitaux_median_train"], ascending=False)


# ------------------------------------------------------------------ optimisation (train uniquement)
def moments(Rtr):
    return Rtr.mean().values * JOURS, Rtr.cov().values * JOURS


def var_min(S):
    n = len(S)
    if n == 1:
        return np.ones(1)
    cons = [{"type": "eq", "fun": lambda w: w.sum() - 1, "jac": lambda w: np.ones(n)}]
    r = optimize.minimize(lambda w: w @ S @ w, np.full(n, 1 / n), jac=lambda w: 2 * S @ w,
                          bounds=[(0, 1)] * n, constraints=cons, method="SLSQP",
                          options={"ftol": 1e-14, "maxiter": 1000})
    w = np.clip(r.x, 0, None)
    return w / w.sum()


def sharpe_max(mu, S, rf=RF):
    """Sharpe maximal sans vente à découvert (changement de variable de Cornuéjols-Tütüncü)."""
    n = len(S); e = mu - rf
    if n == 1:
        return np.ones(1)
    if (e <= 0).all():                         # aucun titre au-dessus de rf : on prend le moins mauvais
        w = np.zeros(n); w[np.argmax(e / np.sqrt(np.diag(S)))] = 1; return w
    i0 = np.argmax(e / np.sqrt(np.diag(S))); y0 = np.zeros(n); y0[i0] = 1 / e[i0]
    r = optimize.minimize(lambda y: y @ S @ y, y0, jac=lambda y: 2 * S @ y, bounds=[(0, None)] * n,
                          constraints=[{"type": "eq", "fun": lambda y: y @ e - 1, "jac": lambda y: e}],
                          method="SLSQP", options={"ftol": 1e-15, "maxiter": 2000})
    y = np.clip(r.x, 0, None)
    return y / y.sum()


def optimiser(Rtr, tickers, objectif):
    mu, S = moments(Rtr[tickers])
    w = sharpe_max(mu, S) if objectif == "sharpe" else var_min(S)
    return pd.Series(w, index=tickers)


def score_train(Rtr, tickers, objectif):
    """Critère de choix sur le train : Sharpe ex ante (à maximiser) ou variance (à minimiser)."""
    w = optimiser(Rtr, tickers, objectif)
    mu, S = moments(Rtr[tickers])
    v = float(w.values @ S @ w.values)
    return (float((w.values @ mu - RF) / np.sqrt(v)) if objectif == "sharpe" else -v), w


# ------------------------------------------------------------------ évaluation (poids fixes)
def performance(R, w):
    """Portefeuille rééquilibré chaque jour aux poids w : rendement journalier simple."""
    w = w[w > 0]
    rp = (np.expm1(R[w.index]) @ w.values)
    lr = np.log1p(rp)
    rend = lr.mean() * JOURS
    vol = lr.std() * np.sqrt(JOURS)
    valeur = np.exp(lr.cumsum())
    dd = float((valeur / valeur.cummax() - 1).min())
    return {"rendement": rend, "volatilite": vol, "sharpe": (rend - RF) / vol, "drawdown_max": dd}


def ligne(univ, methode, objectif, w, Rtr, Rte, **extra):
    w = w[w > POIDS_MIN_AFFICHE]; w = w / w.sum()
    ins, oos = performance(Rtr, w), performance(Rte, w)
    d = {"Univers": univ, "Methode": methode, "Objectif": objectif, "N": int(len(w)), **extra}
    for k, v in ins.items():
        d[f"{k}_IS"] = v
    for k, v in oos.items():
        d[f"{k}_OOS"] = v
    d["titres"] = " ".join(w.sort_values(ascending=False).index)
    return d, w


# ------------------------------------------------------------------ les trois approches
def top_n(Rtr, Rte, liq, univ, tickers):
    lignes, poids = [], {}
    Ns = list(range(5, len(tickers), 5)) + [len(tickers)]
    ordre = [t for t in liq.index if t in tickers]
    for obj in ["sharpe", "variance"]:
        for n in Ns:
            sel = ordre[:n]
            sc, w = score_train(Rtr, sel, obj)
            d, w = ligne(univ, "top_N_liquidite", obj, w, Rtr, Rte, N_candidats=n, critere_train=sc)
            lignes.append(d); poids[(univ, "top_N_liquidite", obj, n)] = w
    return lignes, poids


def seuil_poids(Rtr, Rte, univ, tickers):
    lignes, poids = [], {}
    for obj in ["sharpe", "variance"]:
        w_full = optimiser(Rtr, tickers, obj)
        for s in SEUILS:
            sel = list(w_full.index[w_full > s])
            sc, w = score_train(Rtr, sel, obj)
            d, w = ligne(univ, f"seuil_{int(s * 100)}pct", obj, w, Rtr, Rte, N_candidats=len(sel), critere_train=sc)
            lignes.append(d); poids[(univ, f"seuil_{int(s * 100)}pct", obj)] = w
    return lignes, poids


def greedy(Rtr, Rte, univ, tickers):
    """Ajout glouton : à chaque étape, le titre qui améliore le plus le critère train."""
    chemins, lignes, poids = [], [], {}
    for obj in ["sharpe", "variance"]:
        choisis, restants = [], list(tickers)
        for n in range(1, N_GREEDY_MAX + 1):
            best = None
            for t in restants:
                sc, w = score_train(Rtr, choisis + [t], obj)
                if best is None or sc > best[0]:
                    best = (sc, t, w)
            sc, t, w = best
            choisis.append(t); restants.remove(t)
            d, wn = ligne(univ, "greedy", obj, w, Rtr, Rte, N_candidats=n, critere_train=sc, ajout=t)
            chemins.append(d)
            if n in N_GREEDY:
                lignes.append(d); poids[(univ, "greedy", obj, n)] = wn
    return chemins, lignes, poids


def aleatoire(Rtr, Rte, univ, tickers):
    rng = np.random.default_rng(GRAINE)
    lignes, poids = [], {}
    tirages = [sorted(rng.choice(tickers, TAILLE_ALEA, replace=False)) for _ in range(N_ALEA)]
    for obj in ["sharpe", "variance"]:
        best = None
        for sel in tirages:
            sc, w = score_train(Rtr, list(sel), obj)
            if best is None or sc > best[0]:
                best = (sc, w)
        d, w = ligne(univ, f"aleatoire_{N_ALEA}x{TAILLE_ALEA}", obj, best[1], Rtr, Rte,
                     N_candidats=TAILLE_ALEA, critere_train=best[0])
        lignes.append(d); poids[(univ, f"aleatoire_{N_ALEA}x{TAILLE_ALEA}", obj)] = w
    return lignes, poids


def references(Rtr, Rte, t, univ, tickers):
    lignes = []
    w = pd.Series(1 / len(tickers), index=tickers)
    d, _ = ligne(univ, "reference_1_sur_N", "aucun", w, Rtr, Rte); lignes.append(d)
    for obj in ["sharpe", "variance"]:
        sc, w = score_train(Rtr, list(tickers), obj)
        d, _ = ligne(univ, "reference_univers_complet", obj, w, Rtr, Rte, critere_train=sc); lignes.append(d)
    ti, to = t[t.index < DEBUT_TEST], t[t.index >= DEBUT_TEST]
    def perf_idx(x):
        rend, vol = x.mean() * JOURS, x.std() * np.sqrt(JOURS)
        v = np.exp(x.cumsum())
        return {"rendement": rend, "volatilite": vol, "sharpe": (rend - RF) / vol, "drawdown_max": float((v / v.cummax() - 1).min())}
    d = {"Univers": univ, "Methode": "reference_tunindex", "Objectif": "aucun", "N": np.nan}
    for k, v in perf_idx(ti).items():
        d[f"{k}_IS"] = v
    for k, v in perf_idx(to).items():
        d[f"{k}_OOS"] = v
    lignes.append(d)
    return lignes


# ------------------------------------------------------------------ choix de N (train uniquement)
def choisir_N(df):
    """Pour chaque univers, méthode et objectif : la ligne au meilleur critère train."""
    lignes = []
    for (u, m, o), g in df[df.Methode.isin(["top_N_liquidite", "greedy"]) | df.Methode.str.startswith("seuil")].groupby(
            ["Univers", "Methode", "Objectif"]):
        g = g.dropna(subset=["critere_train"]).copy()
        # meilleur critère train ; à égalité (titres ajoutés avec un poids nul), le plus petit N
        g["c"] = g.critere_train.round(6)
        best = g.sort_values(["c", "N_candidats"], ascending=[False, True]).iloc[0]
        lignes.append({"Univers": u, "Methode": m, "Objectif": o, "N_candidats_retenu": int(best.N_candidats),
                       "N_retenu_train": int(best.N),
                       "critere": "Sharpe ex ante train (max)" if o == "sharpe" else "variance train (min)",
                       "valeur_critere": best.critere_train if o == "sharpe" else -best.critere_train,
                       "sharpe_IS": best.sharpe_IS, "sharpe_OOS": best.sharpe_OOS,
                       "volatilite_IS": best.volatilite_IS, "volatilite_OOS": best.volatilite_OOS,
                       "N_maximal_teste": int(g.N.max())})
    return pd.DataFrame(lignes)


def choisir_N_validation(R, liq, univ, tickers):
    """Variante sans test : estimation 2023-2024, validation 2025, choix de N sur la validation.

    Sur le train complet, les ensembles top-N sont emboîtés : le critère train augmente
    toujours avec N, donc il choisit mécaniquement le N maximal. Cette variante choisit N
    sur une période que l'optimisation n'a pas vue, sans toucher à 2026.
    """
    est = R[R.index < pd.Timestamp("2025-01-01")]
    val = R[(R.index >= pd.Timestamp("2025-01-01")) & (R.index < DEBUT_TEST)]
    ordre = [t for t in liq.index if t in tickers]
    Ns = list(range(5, len(tickers), 5)) + [len(tickers)]
    lignes = []
    for obj in ["sharpe", "variance"]:
        for n in Ns:
            w = optimiser(est, ordre[:n], obj)
            p = performance(val, w[w > POIDS_MIN_AFFICHE])
            lignes.append({"Univers": univ, "Objectif": obj, "N": n, "sharpe_validation_2025": p["sharpe"],
                           "volatilite_validation_2025": p["volatilite"]})
    return pd.DataFrame(lignes)


# ------------------------------------------------------------------ contrôle de non-fuite
def controle_sans_fuite(R, ech, cap, univ75):
    """On remplace les rendements 2026 par du bruit : les sélections doivent rester identiques."""
    rng = np.random.default_rng(0)
    Rb = R.copy(); m = Rb.index >= DEBUT_TEST
    Rb.loc[m] = rng.normal(0, 0.05, size=Rb.loc[m].shape)
    echb, capb = ech.copy(), cap.copy()
    echb.loc[echb.index >= DEBUT_TEST] = ~echb.loc[echb.index >= DEBUT_TEST]
    capb.loc[capb.index >= DEBUT_TEST] = 0
    res = {}
    for nom, (RR, ee, cc) in {"original": (R, ech, cap), "test_brouille": (Rb, echb, capb)}.items():
        tr, _ = decouper(RR)
        liq = liquidite_train(ee, cc, univ75)
        sel = {"top20": list(liq.index[:20]),
               "sharpe_full": optimiser(tr, univ75, "sharpe").round(8).tolist(),
               "seuil2_sharpe": sorted(optimiser(tr, univ75, "sharpe").pipe(lambda w: w[w > 0.02]).index)}
        ch, rest = [], list(univ75)
        for _ in range(5):
            t = max(rest, key=lambda x: score_train(tr, ch + [x], "sharpe")[0]); ch.append(t); rest.remove(t)
        sel["greedy5"] = ch
        res[nom] = sel
    return res["original"] == res["test_brouille"], res["original"]


# ------------------------------------------------------------------ figures
def figures(df, chemins, val):
    plt.rcParams.update({"font.size": 10, "axes.grid": True, "grid.alpha": 0.3})
    fig, axes = plt.subplots(2, 2, figsize=(13, 8.5), sharey="row")
    for j, u in enumerate(["75 titres", "57 liquides"]):
        for i, obj in enumerate(["sharpe", "variance"]):
            a = axes[i, j]
            g = df[(df.Univers == u) & (df.Methode == "top_N_liquidite") & (df.Objectif == obj)].sort_values("N_candidats")
            a.plot(g.N_candidats, g.sharpe_IS, "o-", c="#1F3A5F", label="Sharpe IS (train 2023-2025)")
            a.plot(g.N_candidats, g.sharpe_OOS, "s--", c="#E07A1F", label="Sharpe OOS (test 2026)")
            v = val[(val.Univers == u) & (val.Objectif == obj)]
            a.plot(v.N, v.sharpe_validation_2025, "^:", c="#2E8B57", label="Sharpe validation 2025 (estimé sur 2023-2024)")
            r = df[(df.Univers == u) & (df.Methode == "reference_1_sur_N")].iloc[0]
            a.axhline(r.sharpe_OOS, c="#8A94A6", lw=1, ls="-.", label="1/N, OOS")
            a.set_title(f"{u} — {'Sharpe maximal' if obj == 'sharpe' else 'variance minimale'}")
            a.set_xlabel("N = nombre de titres les plus liquides (classement train)")
            if j == 0:
                a.set_ylabel("ratio de Sharpe (r_f = 6,77 %)")
    axes[0, 0].legend(fontsize=8)
    fig.suptitle("Top-N par liquidité : Sharpe en échantillon et hors échantillon selon N", fontweight="bold")
    fig.tight_layout(); fig.savefig(OUT / "sharpe_vs_N_topN.png", dpi=160); plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.3), sharey=True)
    for a, u in zip(axes, ["75 titres", "57 liquides"]):
        for obj, coul in [("sharpe", "#1F3A5F"), ("variance", "#2E8B57")]:
            g = chemins[(chemins.Univers == u) & (chemins.Objectif == obj)]
            a.plot(g.N_candidats, g.sharpe_IS, "o-", c=coul, label=f"greedy {obj} : IS")
            a.plot(g.N_candidats, g.sharpe_OOS, "o--", c=coul, alpha=0.6, mfc="white", label=f"greedy {obj} : OOS")
        a.set_title(f"{u} — sélection gloutonne"); a.set_xlabel("N (titres ajoutés un par un)")
        a.set_xticks(range(1, N_GREEDY_MAX + 1, 1 if N_GREEDY_MAX <= 20 else 2)); a.set_ylim(-3, 7)
    axes[0].set_ylabel("ratio de Sharpe"); axes[0].legend(fontsize=8)
    fig.text(0.01, 0.005, "Axe limité à [-3 ; 7] : avec un seul titre peu liquide (variance minimale, N = 1), le Sharpe OOS sort du cadre.",
             fontsize=8, color="#6B7686")
    fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(OUT / "sharpe_vs_N_greedy.png", dpi=160); plt.close(fig)


# ------------------------------------------------------------------ programme principal
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    R, ech, cap, t, univ75, univ57 = charger()
    Rtr, Rte = decouper(R)
    print(f"Train : {Rtr.index.min():%d/%m/%Y} → {Rtr.index.max():%d/%m/%Y} ({len(Rtr)} séances) ; "
          f"test : {Rte.index.min():%d/%m/%Y} → {Rte.index.max():%d/%m/%Y} ({len(Rte)} séances)")

    toutes, chemins, poids_greedy, vals, liqs = [], [], {}, [], []
    for univ, tickers in [("75 titres", univ75), ("57 liquides", univ57)]:
        liq = liquidite_train(ech, cap, tickers); liqs.append(liq.assign(Univers=univ))
        l, _ = top_n(Rtr, Rte, liq, univ, tickers); toutes += l
        l, _ = seuil_poids(Rtr, Rte, univ, tickers); toutes += l
        ch, l, pw = greedy(Rtr, Rte, univ, tickers); toutes += l; chemins += ch; poids_greedy.update(pw)
        l, pw = aleatoire(Rtr, Rte, univ, tickers); toutes += l; poids_greedy.update(pw)
        toutes += references(Rtr, Rte, t, univ, tickers)
        vals.append(choisir_N_validation(R[R.index < DEBUT_TEST], liq, univ, tickers))
        print(f"  {univ} : terminé")

    df = pd.DataFrame(toutes); chemins = pd.DataFrame(chemins); val = pd.concat(vals, ignore_index=True)
    cols = ["Univers", "Methode", "Objectif", "N", "N_candidats", "critere_train",
            "sharpe_IS", "sharpe_OOS", "rendement_IS", "rendement_OOS", "volatilite_IS", "volatilite_OOS",
            "drawdown_max_IS", "drawdown_max_OOS", "titres"]
    df[cols].to_csv(OUT / "selection_N.csv", index=False, float_format="%.6f")

    nr = choisir_N(df)
    vb = val.loc[val.groupby(["Univers", "Objectif"]).sharpe_validation_2025.idxmax()]
    vb = vb.rename(columns={"N": "N_candidats"}).merge(
        df[df.Methode == "top_N_liquidite"][["Univers", "Objectif", "N_candidats", "N", "sharpe_IS", "sharpe_OOS", "volatilite_IS", "volatilite_OOS"]],
        on=["Univers", "Objectif", "N_candidats"])
    vb = vb.assign(Methode="top_N_liquidite (N choisi sur validation 2025)", N_candidats_retenu=vb.N_candidats, N_retenu_train=vb.N,
                   critere="Sharpe validation 2025 (max), estimation 2023-2024",
                   valeur_critere=vb.sharpe_validation_2025, N_maximal_teste=np.nan)
    nr = pd.concat([nr, vb[nr.columns]], ignore_index=True)
    nr.to_csv(OUT / "N_retenu_train.csv", index=False, float_format="%.6f")
    val.to_csv(OUT / "choix_N_validation_2025.csv", index=False, float_format="%.6f")
    chemins[["Univers", "Objectif", "N", "ajout", "critere_train", "sharpe_IS", "sharpe_OOS",
             "volatilite_IS", "volatilite_OOS"]].to_csv(OUT / "greedy_chemin.csv", index=False, float_format="%.6f")
    pd.concat(liqs).to_csv(OUT / "liquidite_train.csv", float_format="%.6f")

    g = []
    for (u, m, o, *n), w in poids_greedy.items():
        r = df[(df.Univers == u) & (df.Methode == m) & (df.Objectif == o) & ((df.N_candidats == n[0]) if n else True)].iloc[0]
        for tk, wi in w.sort_values(ascending=False).items():
            g.append({"Univers": u, "Methode": m, "Objectif": o, "N_cible": n[0] if n else TAILLE_ALEA, "ticker": tk, "poids": wi,
                      "sharpe_IS": r.sharpe_IS, "sharpe_OOS": r.sharpe_OOS, "volatilite_IS": r.volatilite_IS,
                      "volatilite_OOS": r.volatilite_OOS, "drawdown_max_OOS": r.drawdown_max_OOS})
    pd.DataFrame(g).to_csv(OUT / "selection_greedy.csv", index=False, float_format="%.6f")

    figures(df, chemins, val)

    ok, _ = controle_sans_fuite(R, ech, cap, univ75)
    meta = {"train": [str(Rtr.index.min().date()), str(Rtr.index.max().date()), len(Rtr)],
            "test": [str(Rte.index.min().date()), str(Rte.index.max().date()), len(Rte)],
            "rf": RF, "graine": GRAINE, "controle_sans_fuite_2026": bool(ok),
            "note": "greedy et recherche aléatoire = heuristiques ; l'optimum sous contrainte de cardinalité est un MIQP"}
    json.dump(meta, open(OUT / "parametres_et_controles.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    print("\nN retenu sur le train :")
    print(nr[["Univers", "Methode", "Objectif", "N_candidats_retenu", "N_retenu_train", "sharpe_IS", "sharpe_OOS"]].round(3).to_string(index=False))
    print(f"\nContrôle de non-fuite (2026 brouillé → mêmes sélections) : {'OK' if ok else 'ÉCHEC'}")
    assert ok


if __name__ == "__main__":
    main()
