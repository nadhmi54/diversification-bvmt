"""Prompts 3 et 4 : synthèse IS/OOS et Extension A avec poids statiques.

Prompt 3 : comparer, sur le même découpage, Markowitz (univers complet et top-N retenu),
Markowitz sur les 3 médoïdes, le portefeuille clustering k = 3 (poids égaux), 1/N et le
Tunindex. Les poids sont estimés sur le train 2023-2025 ; le test 2026 ne sert qu'à mesurer.

Prompt 4 : les poids sont appliqués au test SANS rééquilibrage (poids statiques). Le
portefeuille initial est acheté au premier jour du test puis laissé dériver : le turnover
est nul par construction. La même convention est utilisée en apprentissage (IS).

Sorties (reports/comparaison_markowitz_clusters/) :
  - synthese_IS_OOS.csv
  - sharpe_IS_OOS_75.png, sharpe_IS_OOS_57.png
  - valeur_OOS_2026.png, drawdown_OOS_2026.png
  - comparaison_markowitz_clusters.xlsx
  - extension_A_train_2023_2025_test_2026.csv
  - tableau LaTeX reports/rapport/annexes/tab_synthese.tex

Lancer depuis la racine du projet :  python src/comparaison_finale.py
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

RF = ms.RF
JOURS = ms.JOURS
DEBUT_TEST = ms.DEBUT_TEST
POIDS_MIN = ms.POIDS_MIN_AFFICHE


# ------------------------------------------------------------------ métriques poids statiques
def rendements_statiques(R: pd.DataFrame, w: pd.Series) -> pd.Series:
    """Rendements log du portefeuille acheté au début et laissé dériver (aucun rééquilibrage).

    La valeur du portefeuille est sum_i w_i * exp(cumsum r_i) : c'est exactement le
    buy-and-hold, avec des poids qui dérivent au fil des rendements.
    """
    w = w[w > POIDS_MIN]
    if w.empty:
        raise ValueError("portefeuille vide")
    w = w / w.sum()
    W = w.reindex(R.columns).fillna(0.0)
    valeur = (np.exp(R[W.index].cumsum()) * W).sum(axis=1)
    lr = np.log(valeur).diff()
    lr.iloc[0] = np.log(valeur.iloc[0])       # premier rendement : valeur de départ = 1
    return lr


def performance_statique(R: pd.DataFrame, w: pd.Series, rf: float = RF) -> dict:
    """Performance buy-and-hold : turnover nul par construction."""
    lr = rendements_statiques(R, w)
    rend = float(lr.mean() * JOURS)
    vol = float(lr.std(ddof=1) * np.sqrt(JOURS))
    downside = float(np.sqrt(np.mean(np.minimum(lr - rf / JOURS, 0.0) ** 2)) * np.sqrt(JOURS))
    valeur = np.exp(lr.cumsum())
    dd = float((valeur / np.maximum.accumulate(valeur) - 1.0).min())
    return {
        "rendement": rend,
        "volatilite": vol,
        "sharpe": (rend - rf) / vol,
        "sortino": (rend - rf) / downside if downside > 0 else np.nan,
        "drawdown_max": dd,
        "turnover_annuel": 0.0,
    }


# ------------------------------------------------------------------ construction des poids
def clusters_medoides(Rtr: pd.DataFrame, Mtr: pd.Series, tickers: list[str]):
    F = ea.features_5f(Rtr[tickers], Mtr)
    Z, lab = ea.segmenter(F)
    med = ea.medoides(Z, lab)
    return F, Z, lab, med


def n_retenu(univ: str) -> dict[str, int]:
    """N retenu au prompt 1 (variante validation 2025, sans information 2026)."""
    d = pd.read_csv(OUT / "N_retenu_train.csv")
    d = d[d.Methode == "top_N_liquidite (N choisi sur validation 2025)"]
    d = d[d.Univers == univ]
    if d.empty:
        raise FileNotFoundError(f"N retenu absent pour {univ}")
    # N_candidats_retenu (70, 65, 55, 57) est le nombre de titres gardés avant
    # l'optimisation ; N_retenu_train est le nombre de titres effectivement actifs
    # après optimisation. Pour reconstruire le portefeuille top-N, il faut le
    # premier, pas le second.
    return {o: int(d[d.Objectif == o].N_candidats_retenu.iloc[0]) for o in ["sharpe", "variance"]}


def poids_strategies(Rtr: pd.DataFrame, Mtr: pd.Series, ech, cap, univ: str,
                     tickers: list[str]) -> tuple[dict[str, pd.Series], dict[str, str], dict[str, int]]:
    F, Z, lab, med = clusters_medoides(Rtr, Mtr, tickers)
    med_list = [med[c] for c in sorted(med)]
    liq = ms.liquidite_train(ech, cap, tickers)
    ordre = [t for t in liq.index if t in tickers]
    n = n_retenu(univ)

    poids = {
        "Markowitz Sharpe (univers complet)": ms.optimiser(Rtr[tickers], tickers, "sharpe"),
        "Markowitz variance min. (univers complet)": ms.optimiser(Rtr[tickers], tickers, "variance"),
        "Markowitz Sharpe (top-N retenu)": ms.optimiser(Rtr[ordre[: n["sharpe"]]], ordre[: n["sharpe"]], "sharpe"),
        "Markowitz variance min. (top-N retenu)": ms.optimiser(
            Rtr[ordre[: n["variance"]]], ordre[: n["variance"]], "variance"),
        "Markowitz Sharpe (3 médoïdes)": ms.optimiser(Rtr[med_list], med_list, "sharpe"),
        "Markowitz variance min. (3 médoïdes)": ms.optimiser(Rtr[med_list], med_list, "variance"),
        "Clusters k=3 (médoïdes EW)": pd.Series(1.0 / ea.K, index=med_list),
        "1/N (univers complet)": pd.Series(1.0 / len(tickers), index=tickers),
        "HRP (univers complet)": ea.hrp_poids(Rtr[tickers]),
    }
    familles = {
        "Markowitz Sharpe (univers complet)": "Markowitz",
        "Markowitz variance min. (univers complet)": "Markowitz",
        "Markowitz Sharpe (top-N retenu)": "Markowitz",
        "Markowitz variance min. (top-N retenu)": "Markowitz",
        "Markowitz Sharpe (3 médoïdes)": "Clustering",
        "Markowitz variance min. (3 médoïdes)": "Clustering",
        "Clusters k=3 (médoïdes EW)": "Clustering",
        "1/N (univers complet)": "Passif",
        "HRP (univers complet)": "Passif",
    }
    return poids, familles, {"N_top_sharpe": n["sharpe"], "N_top_variance": n["variance"]}


def ligne_statique(univ: str, nom: str, famille: str, w: pd.Series,
                   Rtr: pd.DataFrame, Rte: pd.DataFrame) -> dict:
    w = w[w > POIDS_MIN]
    w = w / w.sum()
    p_is = performance_statique(Rtr, w)
    p_oos = performance_statique(Rte, w)
    d = {"Univers": univ, "Strategie": nom, "Famille": famille, "N": int(len(w))}
    for k, v in p_is.items():
        d[f"{k}_IS"] = v
    for k, v in p_oos.items():
        d[f"{k}_OOS"] = v
    d["degradation_sharpe"] = d["sharpe_OOS"] - d["sharpe_IS"]
    d["titres"] = " ".join(w.sort_values(ascending=False).index)
    return d


# ------------------------------------------------------------------ figures
COULEURS = {
    "Markowitz Sharpe (univers complet)": "#1F3A5F",
    "Markowitz Sharpe (top-N retenu)": "#4A7FB5",
    "Markowitz Sharpe (3 médoïdes)": "#C0392B",
    "Clusters k=3 (médoïdes EW)": "#E07A1F",
    "1/N (univers complet)": "#2E8B57",
    "HRP (univers complet)": "#8E44AD",
}


def figure_sharpe(df: pd.DataFrame, univ: str, chemin: Path) -> None:
    # Le top-N a été retiré du rapport : on ne le trace pas dans les figures.
    g = df[(df.Univers == univ) & (~df.Strategie.str.contains("top-N"))].copy()
    x = np.arange(len(g))
    fig, ax = plt.subplots(figsize=(10.5, 4.6))
    ax.bar(x - 0.2, g.sharpe_IS, 0.4, label="Sharpe IS (2023-2025)", color="#8A94A6")
    ax.bar(x + 0.2, g.sharpe_OOS, 0.4, label="Sharpe OOS (2026)", color="#1F3A5F")
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels([s.replace(" (", "\n(") for s in g.Strategie], rotation=30, ha="right", fontsize=8)
    ax.set_ylabel("ratio de Sharpe")
    ax.set_title(f"Sharpe IS et OOS — {univ} — poids estimés sur le train, appliqués sans rééquilibrage")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(chemin, dpi=160)
    plt.close(fig)


def figure_valeur(series: dict[tuple[str, str], pd.Series], t: pd.Series,
                  index_test: pd.DatetimeIndex, chemin: Path, drawdown: bool = False) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.6))
    for a, univ in zip(axes, ["75 titres", "57 liquides"]):
        for nom in [
            "Markowitz Sharpe (univers complet)",
            "Markowitz Sharpe (3 médoïdes)",
            "Clusters k=3 (médoïdes EW)",
            "1/N (univers complet)",
        ]:
            lr = series[(univ, nom)]
            valeur = np.exp(lr.cumsum())
            y = valeur / np.maximum.accumulate(valeur) - 1.0 if drawdown else valeur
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
             if drawdown else "Valeur cumulée hors échantillon (2026), poids statiques (aucun rééquilibrage)")
    fig.suptitle(titre, fontweight="bold")
    fig.tight_layout()
    fig.savefig(chemin, dpi=160)
    plt.close(fig)


def _fr(x: float, dec: int = 3) -> str:
    return f"{x:.{dec}f}".replace(".", "{,}")


LABELS_LATEX = {
    "Markowitz Sharpe (univers complet)": "Markowitz Sharpe (complet)",
    "Markowitz variance min. (univers complet)": "Markowitz variance min. (complet)",
    "Markowitz Sharpe (top-N retenu)": "Markowitz Sharpe (top-N)",
    "Markowitz variance min. (top-N retenu)": "Markowitz variance min. (top-N)",
    "Markowitz Sharpe (3 médoïdes)": "Markowitz Sharpe (3 médoïdes)",
    "Markowitz variance min. (3 médoïdes)": "Markowitz variance min. (3 médoïdes)",
    "Clusters k=3 (médoïdes EW)": "Clusters k=3 (EW)",
    "1/N (univers complet)": "1/N (complet)",
    "HRP (univers complet)": "HRP (complet)",
}


def ecrire_tableau_latex(df: pd.DataFrame, chemin: Path) -> None:
    # Le top-N (section « nombre limité de titres ») n'est plus repris dans le rapport.
    df = df[~df.Strategie.str.contains("top-N")].copy()
    lignes = [
        r"\begin{table}[htbp]\centering\scriptsize",
        r"\caption{Synthèse IS/OOS : Markowitz, médoïdes, clustering et 1/N. "
        r"Poids estimés sur 2023-2025, appliqués sans rééquilibrage en 2026.}\label{tab:synthese}",
        r"{\setlength{\tabcolsep}{1.8pt}\begin{tabular}{lrrrrrrrr}\toprule",
        r"Stratégie & $N$ & Sharpe IS & Sharpe OOS & $\Delta$ Sharpe & Rdt OOS & Vol.\ OOS & Sortino OOS & DD OOS \\ \midrule",
    ]
    for univ in ["75 titres", "57 liquides"]:
        lignes.append(rf"\multicolumn{{9}}{{l}}{{\textbf{{{univ}}}}} \\")
        for _, r in df[df.Univers == univ].iterrows():
            n = "--" if pd.isna(r.N) else str(int(r.N))
            nom = LABELS_LATEX.get(r.Strategie, r.Strategie)
            lignes.append(
                f"{nom} & {n} & {_fr(r.sharpe_IS)} & {_fr(r.sharpe_OOS)} & "
                f"{_fr(r.degradation_sharpe)} & {_fr(100 * r.rendement_OOS, 1)}~\\% & "
                f"{_fr(100 * r.volatilite_OOS, 1)}~\\% & {_fr(r.sortino_OOS)} & "
                f"{_fr(100 * r.drawdown_max_OOS, 1)}~\\% \\\\"
            )
        lignes.append(r"\midrule")
    lignes[-1] = r"\bottomrule"
    lignes += [
        r"\end{tabular}}",
        r"\par\smallskip{\footnotesize $N$ : nombre de titres de poids non nul. $\Delta$ Sharpe = "
        r"Sharpe OOS $-$ Sharpe IS (négatif = dégradation). Poids statiques : le portefeuille est "
        r"acheté au premier jour du test puis laissé dériver, donc le turnover est nul par construction. "
        r"IS : 03/01/2023-31/12/2025 (750 séances) ; OOS : 02/01/2026-03/11/2026 (209 séances). "
        r"Sharpe avec $r_f=\ln(1{,}07)$, annualisation 252 séances.}",
        r"\end{table}",
    ]
    chemin.write_text("\n".join(lignes) + "\n", encoding="utf-8")


# ------------------------------------------------------------------ programme
def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    ANNEXES.mkdir(parents=True, exist_ok=True)
    R, ech, cap, t, univ75, univ57 = ms.charger()
    Rtr, Rte = ms.decouper(R)
    Mtr = t[t.index < DEBUT_TEST]
    print(f"Train : {Rtr.index.min():%d/%m/%Y} → {Rtr.index.max():%d/%m/%Y} ({len(Rtr)} séances)")
    print(f"Test  : {Rte.index.min():%d/%m/%Y} → {Rte.index.max():%d/%m/%Y} ({len(Rte)} séances)")
    print("Poids estimés sur le train ; évaluation buy-and-hold sur le test (turnover = 0).\n")

    lignes, series = [], {}
    for univ, tickers in [("75 titres", univ75), ("57 liquides", univ57)]:
        poids, familles, n = poids_strategies(Rtr, Mtr, ech, cap, univ, tickers)
        for nom, w in poids.items():
            d = ligne_statique(univ, nom, familles[nom], w, Rtr, Rte)
            lignes.append(d)
            series[(univ, nom)] = rendements_statiques(Rte, w[w > POIDS_MIN])
        print(f"{univ} : N candidats top-N = {n['N_top_sharpe']} (Sharpe), "
              f"{n['N_top_variance']} (variance)")

    # Tunindex : même convention, aucun choix.
    d = {"Univers": "marché", "Strategie": "Tunindex", "Famille": "Passif", "N": np.nan}
    for periode, x in [("IS", t[t.index < DEBUT_TEST]), ("OOS", t[t.index >= DEBUT_TEST])]:
        p = ea.performance_indice(x)
        for k, v in p.items():
            d[f"{k}_{periode}"] = v
    d["degradation_sharpe"] = d["sharpe_OOS"] - d["sharpe_IS"]
    d["titres"] = "TUNINDEX"
    for univ in ["75 titres", "57 liquides"]:
        lignes.append({**d, "Univers": univ})

    cols = ["Univers", "Strategie", "Famille", "N",
            "rendement_IS", "volatilite_IS", "sharpe_IS", "sortino_IS", "drawdown_max_IS", "turnover_annuel_IS",
            "rendement_OOS", "volatilite_OOS", "sharpe_OOS", "sortino_OOS", "drawdown_max_OOS",
            "turnover_annuel_OOS", "degradation_sharpe", "titres"]
    df = pd.DataFrame(lignes)[cols]
    df.to_csv(OUT / "synthese_IS_OOS.csv", index=False, float_format="%.6f")

    # Prompt 4 : le même tableau, nommé explicitement Extension A (poids statiques).
    df.to_csv(OUT / "extension_A_train_2023_2025_test_2026.csv", index=False, float_format="%.6f")

    # Figures Prompt 3.
    figure_sharpe(df, "75 titres", OUT / "sharpe_IS_OOS_75.png")
    figure_sharpe(df, "57 liquides", OUT / "sharpe_IS_OOS_57.png")
    index_test = Rte.index
    figure_valeur(series, t, index_test, OUT / "valeur_OOS_2026.png", drawdown=False)
    figure_valeur(series, t, index_test, OUT / "drawdown_OOS_2026.png", drawdown=True)

    # Classeur Excel : synthèse + sélection N + clusters.
    with pd.ExcelWriter(OUT / "comparaison_markowitz_clusters.xlsx", engine="openpyxl") as xl:
        df.to_excel(xl, sheet_name="Synthese", index=False)
        pd.read_csv(OUT / "selection_N.csv").to_excel(xl, sheet_name="Selection_N", index=False)
        pd.read_csv(OUT / "N_retenu_train.csv").to_excel(xl, sheet_name="N_retenu", index=False)
        pd.read_csv(OUT / "clusters_train_75.csv").to_excel(xl, sheet_name="Clusters_75", index=False)
        pd.read_csv(OUT / "clusters_train_57.csv").to_excel(xl, sheet_name="Clusters_57", index=False)

    # Tableau et figures du rapport.
    ecrire_tableau_latex(df, ANNEXES / "tab_synthese.tex")
    FIG = RACINE / "reports" / "rapport" / "figures"
    FIG.mkdir(parents=True, exist_ok=True)
    for src, dst in [("sharpe_IS_OOS_75.png", "synthese_sharpe_75.png"),
                     ("sharpe_IS_OOS_57.png", "synthese_sharpe_57.png"),
                     ("valeur_OOS_2026.png", "valeur_OOS_2026.png"),
                     ("drawdown_OOS_2026.png", "drawdown_OOS_2026.png")]:
        (FIG / dst).write_bytes((OUT / src).read_bytes())

    # --- résumé console
    print("\nSynthèse IS/OOS (poids statiques) :")
    print(df[["Univers", "Strategie", "N", "sharpe_IS", "sharpe_OOS",
              "degradation_sharpe", "turnover_annuel_OOS"]].round(3).to_string(index=False))
    print("\nLecture :")
    for univ in ["75 titres", "57 liquides"]:
        g = df[df.Univers == univ].set_index("Strategie")
        cl = g.loc["Clusters k=3 (médoïdes EW)"]
        mk3 = g.loc["Markowitz Sharpe (3 médoïdes)"]
        mk = g.loc["Markowitz Sharpe (univers complet)"]
        un = g.loc["1/N (univers complet)"]
        ti = g.loc["Tunindex"]
        print(f"  {univ} : clustering EW {cl.sharpe_OOS:.2f} ; Markowitz sur les mêmes "
              f"médoïdes {mk3.sharpe_OOS:.2f} ; Markowitz complet {mk.sharpe_OOS:.2f} ; 1/N {un.sharpe_OOS:.2f}.")
        print(f"    effet des poids (3 titres) : EW {cl.sharpe_OOS:.2f} vs Markowitz {mk3.sharpe_OOS:.2f} ; "
              f"effet de la sélection : clusters {cl.sharpe_OOS:.2f} vs 1/N {un.sharpe_OOS:.2f} ; "
              f"seuil passif : Tunindex {ti.sharpe_OOS:.2f}.")
    print("\nDégradation IS -> OOS (poids statiques) :")
    for univ in ["75 titres", "57 liquides"]:
        g = df[df.Univers == univ].set_index("Strategie")
        mk = g.loc["Markowitz Sharpe (univers complet)"]
        un = g.loc["1/N (univers complet)"]
        print(f"  {univ} : Markowitz complet {mk.sharpe_IS:.2f} -> {mk.sharpe_OOS:.2f} ; "
              f"1/N {un.sharpe_IS:.2f} -> {un.sharpe_OOS:.2f}.")
    print("Conclusion : l'optimisation Markowitz se dégrade nettement hors échantillon, "
          "mais 1/N et le clustering des 57 liquides s'améliorent. Le test 2026 est un marché "
          "très haussier : ces Sharpe OOS élevés décrivent une période, pas une performance "
          "attendue. Le clustering ne bat ni Markowitz complet ni 1/N.")
    print(f"\nFichiers écrits dans {OUT}")


if __name__ == "__main__":
    main()
