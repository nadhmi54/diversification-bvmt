"""Markowitz répété : plusieurs portefeuilles tirés au hasard, puis moyenne.

Le portefeuille Markowitz classique n'est qu'un seul tirage : l'univers complet, optimisé
une fois. Pour savoir si le résultat dépend des titres retenus, on tire au hasard
500 sous-univers de même taille que le portefeuille complet, on optimise chacun sur
l'apprentissage 2023-2025 (Sharpe maximal ou variance minimale) et on mesure le test 2026.

La taille des sous-univers est le nombre de titres de poids non nul du portefeuille complet
(35 et 32 pour le Sharpe maximal ; 66 et 54 pour la variance minimale). On moyenne ensuite
les performances, et on évalue aussi le portefeuille des poids moyens. L'univers de référence
compte 74 titres (sans PLTU) et 57 titres liquides, comme les sections de comparaison.

Sorties (reports/comparaison_markowitz_clusters/) :
  - simulations_markowitz.csv          : une ligne par simulation
  - synthese_simulations_markowitz.csv : moyennes, dispersion, comparaison aux références
  - simulations_markowitz.png          : distribution du Sharpe OOS
  - tableau LaTeX reports/rapport/annexes/tab_simulations.tex

Lancer depuis la racine du projet :  python src/markowitz_monte_carlo.py
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import extension_a as ea
import markowitz_selection as ms

RACINE = Path(__file__).resolve().parent.parent
OUT = RACINE / "reports" / "comparaison_markowitz_clusters"
ANNEXES = RACINE / "reports" / "rapport" / "annexes"
FIG = RACINE / "reports" / "rapport" / "figures"

N_SIM = 500
GRAINE = 42
RF = ms.RF


def performance_indice(x: pd.Series) -> dict:
    return ea.performance_indice(x)


def moyenne_ponderee(poids: list[pd.Series], tickers: list[str]) -> pd.Series:
    total = pd.Series(0.0, index=tickers)
    for w in poids:
        total = total.add(w.reindex(tickers).fillna(0.0), fill_value=0.0)
    return total / len(poids)


def _fr(x: float, dec: int = 2) -> str:
    return f"{x:.{dec}f}".replace(".", "{,}")


def ecrire_tableau_latex(synth: pd.DataFrame, chemin: Path) -> None:
    lignes = [
        r"\begin{table}[htbp]\centering\scriptsize",
        r"\caption{Markowitz classique : 500 sous-univers tirés au hasard à taille égale sur 74 titres (57 liquides), "
        r"optimisés sur 2023-2025 et évalués en 2026.}\label{tab:simulations}",
        r"{\setlength{\tabcolsep}{1.2pt}\begin{tabular}{llrrrrrrr}\toprule",
        r"Univers & Objectif & $N$ & Sharpe IS moyen & Sharpe OOS moyen & Écart-type & "
        r"$p_5$--$p_{95}$ & Part $>$ 1/N & Portefeuille complet \\ \midrule",
    ]
    for _, r in synth.iterrows():
        lignes.append(
            f"{r.Univers} & {r.Objectif} & {int(r.N_candidats)} & {_fr(r.sharpe_IS_moyen)} & "
            f"{_fr(r.sharpe_OOS_moyen)} & {_fr(r.sharpe_OOS_std)} & "
            f"{_fr(r.sharpe_OOS_p5)}--{_fr(r.sharpe_OOS_p95)} & "
            f"{_fr(100 * r.part_battre_1N, 0)}~\\% & {_fr(r.sharpe_OOS_complet)} \\\\"
        )
    lignes += [
        r"\bottomrule\end{tabular}}",
        r"\par\smallskip{\footnotesize Chaque ligne résume 500 simulations. $N$ : taille des "
        r"sous-univers tirés, égale au nombre de titres de poids non nul du portefeuille complet. "
        r"Les portefeuilles sont rééquilibrés chaque jour aux poids cibles ; IS : 2023-2025, "
        r"OOS : 2026. Sharpe avec $r_f=\ln(1{,}07)$, annualisation 252 séances.}",
        r"\end{table}",
    ]
    chemin.write_text("\n".join(lignes) + "\n", encoding="utf-8")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    ANNEXES.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    R, ech, cap, t, univ75, univ57 = ms.charger()
    univ74 = [x for x in univ75 if x != "PLTU"]
    Rtr, Rte = ms.decouper(R)
    ti = t[t.index >= ms.DEBUT_TEST]

    rng = np.random.default_rng(GRAINE)
    simulations, synthese, distributions = [], [], {}
    for univ, tickers in [("74 titres", univ74), ("57 liquides", univ57)]:
        p_un = ms.performance(Rte, pd.Series(1.0 / len(tickers), index=tickers))
        p_ti = performance_indice(ti)
        for objectif, nom in [("sharpe", "Sharpe max."), ("variance", "Variance min.")]:
            w_complet = ms.optimiser(Rtr[tickers], tickers, objectif)
            w_complet = w_complet[w_complet > ms.POIDS_MIN_AFFICHE]
            n_eff = int(len(w_complet))
            p_complet = ms.performance(Rte, w_complet)
            poids_sim, sharpe_oos = [], []
            for k in range(N_SIM):
                sub = list(rng.choice(tickers, size=n_eff, replace=False))
                w = ms.optimiser(Rtr[sub], sub, objectif)
                w = w[w > ms.POIDS_MIN_AFFICHE]
                w = w / w.sum()
                p_is = ms.performance(Rtr[sub], w)
                p_oos = ms.performance(Rte[sub], w)
                poids_sim.append(w)
                sharpe_oos.append(p_oos["sharpe"])
                simulations.append({
                    "Univers": univ, "Objectif": nom, "Simulation": k + 1,
                    "N_candidats": n_eff, "N_effectif": int(len(w)),
                    "sharpe_IS": p_is["sharpe"], "sharpe_OOS": p_oos["sharpe"],
                    "rendement_OOS": p_oos["rendement"], "volatilite_OOS": p_oos["volatilite"],
                    "drawdown_OOS": p_oos["drawdown_max"],
                    "titres": " ".join(w.sort_values(ascending=False).index),
                })
            sharpe_oos = np.array(sharpe_oos)
            w_moyen = moyenne_ponderee(poids_sim, tickers)
            p_moyen = ms.performance(Rte, w_moyen)
            distributions[(univ, nom)] = (sharpe_oos, p_complet, p_un, p_ti)
            synthese.append({
                "Univers": univ, "Objectif": nom, "N_candidats": n_eff,
                "N_simulations": N_SIM,
                "N_effectif_moyen": float(np.mean([s["N_effectif"] for s in simulations
                                                   if s["Univers"] == univ and s["Objectif"] == nom])),
                "sharpe_IS_moyen": float(np.mean([s["sharpe_IS"] for s in simulations
                                                  if s["Univers"] == univ and s["Objectif"] == nom])),
                "sharpe_OOS_moyen": float(sharpe_oos.mean()),
                "sharpe_OOS_median": float(np.median(sharpe_oos)),
                "sharpe_OOS_std": float(sharpe_oos.std(ddof=1)),
                "sharpe_OOS_p5": float(np.percentile(sharpe_oos, 5)),
                "sharpe_OOS_p95": float(np.percentile(sharpe_oos, 95)),
                "rendement_OOS_moyen": float(np.mean([s["rendement_OOS"] for s in simulations
                                                      if s["Univers"] == univ and s["Objectif"] == nom])),
                "volatilite_OOS_moyen": float(np.mean([s["volatilite_OOS"] for s in simulations
                                                       if s["Univers"] == univ and s["Objectif"] == nom])),
                "drawdown_OOS_moyen": float(np.mean([s["drawdown_OOS"] for s in simulations
                                                     if s["Univers"] == univ and s["Objectif"] == nom])),
                "part_battre_1N": float((sharpe_oos > p_un["sharpe"]).mean()),
                "part_battre_Tunindex": float((sharpe_oos > p_ti["sharpe"]).mean()),
                "sharpe_OOS_portefeuille_moyen": p_moyen["sharpe"],
                "sharpe_OOS_complet": p_complet["sharpe"],
                "sharpe_IS_complet": ms.performance(Rtr, w_complet)["sharpe"],
                "sharpe_OOS_1N": p_un["sharpe"],
                "sharpe_OOS_tunindex": p_ti["sharpe"],
            })
            print(f"{univ} / {nom} : N={n_eff}, Sharpe OOS moyen {sharpe_oos.mean():.3f} "
                  f"(écart-type {sharpe_oos.std(ddof=1):.3f}, p5-p95 "
                  f"{np.percentile(sharpe_oos, 5):.2f}-{np.percentile(sharpe_oos, 95):.2f}) ; "
                  f"complet {p_complet['sharpe']:.3f} ; 1/N {p_un['sharpe']:.3f} ; "
                  f"poids moyens {p_moyen['sharpe']:.3f}")

    sim = pd.DataFrame(simulations)
    sim.to_csv(OUT / "simulations_markowitz.csv", index=False, float_format="%.6f")
    synth = pd.DataFrame(synthese)
    synth.to_csv(OUT / "synthese_simulations_markowitz.csv", index=False, float_format="%.6f")
    ecrire_tableau_latex(synth, ANNEXES / "tab_simulations.tex")

    # --- figure : distribution du Sharpe OOS
    fig, axes = plt.subplots(2, 2, figsize=(12.5, 7.2), sharey="row")
    for ligne, nom in enumerate(["Sharpe max.", "Variance min."]):
        for col, univ in enumerate(["74 titres", "57 liquides"]):
            a = axes[ligne, col]
            vals, p_complet, p_un, p_ti = distributions[(univ, nom)]
            a.hist(vals, bins=35, color="#4A7FB5", alpha=0.75, edgecolor="white")
            a.axvline(vals.mean(), color="#E07A1F", lw=2, label=f"moyenne {vals.mean():.2f}")
            a.axvline(p_complet["sharpe"], color="#1F3A5F", lw=2,
                      label=f"portefeuille complet {p_complet['sharpe']:.2f}")
            a.axvline(p_un["sharpe"], color="#2E8B57", lw=1.6, ls="--",
                      label=f"1/N {p_un['sharpe']:.2f}")
            a.axvline(p_ti["sharpe"], color="black", lw=1.3, ls=":",
                      label=f"Tunindex {p_ti['sharpe']:.2f}")
            a.set_title(f"{univ} — {nom}")
            a.set_xlabel("Sharpe OOS (2026)")
            a.grid(alpha=0.3)
    axes[0, 0].set_ylabel("nombre de simulations")
    axes[1, 0].set_ylabel("nombre de simulations")
    axes[0, 0].legend(fontsize=7)
    fig.suptitle("Markowitz classique : 500 sous-univers tirés au hasard (même taille que le portefeuille complet)",
                 fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT / "simulations_markowitz.png", dpi=160)
    fig.savefig(FIG / "simulations_markowitz.png", dpi=160)
    plt.close(fig)

    print("\nSynthèse des simulations :")
    print(synth[["Univers", "Objectif", "N_candidats", "sharpe_OOS_moyen", "sharpe_OOS_std",
                 "sharpe_OOS_portefeuille_moyen", "sharpe_OOS_complet", "sharpe_OOS_1N"]]
          .round(3).to_string(index=False))
    print(f"\nFichiers écrits dans {OUT}")


if __name__ == "__main__":
    main()
