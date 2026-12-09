"""Tableaux LaTeX de la section « Extension A ».

Lit reports/extension_a/ (produit par src/extension_a.py) et écrit
annexes/tab_ext_a_perf.tex, tab_ext_a_medoides.tex, tab_ext_a_secteurs.tex
et tab_ext_a_anomalies.tex.

Lancer depuis reports/rapport/ :  python gen_tables_extension.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency

ICI = Path(__file__).resolve().parent
D = ICI.parent / "extension_a"
A = ICI / "annexes"
A.mkdir(exist_ok=True)


def n(x, d=2):
    if pd.isna(x):
        return "--"
    return f"{x:.{d}f}".replace(".", "{,}").replace("-", "$-$")


def p(x, d=1):
    if pd.isna(x):
        return "--"
    return f"{x * 100:.{d}f}".replace(".", "{,}").replace("-", "$-$") + "~\\%"


def perf_table():
    df = pd.read_csv(D / "resultats_extension_a.csv")
    ordre = [
        "Clusters EW (1 titre par cluster)",
        "Clusters Markowitz (mêmes médoïdes)",
        "Clusters variance minimale (mêmes médoïdes)",
        "Markowitz Sharpe complet",
        "1/N",
        "HRP",
        "Top-3 liquidité Markowitz (contrôle)",
    ]
    court = {
        "Clusters EW (1 titre par cluster)": "Clusters EW",
        "Clusters Markowitz (mêmes médoïdes)": "Clusters Markowitz",
        "Clusters variance minimale (mêmes médoïdes)": "Clusters variance min.",
        "Markowitz Sharpe complet": "Markowitz complet",
        "Top-3 liquidité Markowitz (contrôle)": "Top-3 liquidité",
    }
    L = [
        r"\begin{table}[htbp]\centering\scriptsize",
        r"\caption{Extension A : portefeuilles comparés, apprentissage 2023-2025 et test 2026}\label{tab:ext-a-perf}",
        r"{\setlength{\tabcolsep}{2.0pt}\begin{tabular}{lrrrrrrrr}\toprule",
        r"Portefeuille & $N$ & Sharpe IS & Sharpe OOS & Sortino OOS & Rdt OOS & Vol.\ OOS & DD OOS & Turn.\ OOS \\ \midrule",
    ]
    for u in ["75 titres", "57 liquides"]:
        L.append(rf"\multicolumn{{9}}{{l}}{{\textbf{{{u}}}}} \\")
        g = df[df.Univers == u].set_index("Portefeuille")
        for nom in ordre:
            r = g.loc[nom]
            L.append(
                f"{court.get(nom, nom)} & {int(r.N)} & {n(r.sharpe_IS)} & {n(r.sharpe_OOS)} & "
                f"{n(r.sortino_OOS)} & {p(r.rendement_OOS)} & {p(r.volatilite_OOS)} & "
                f"{p(r.drawdown_max_OOS)} & {p(r.turnover_annuel_OOS)} \\\\"
            )
        L.append(r"\midrule")
    r = df[df.Portefeuille == "Tunindex"].iloc[0]
    L.append(
        f"Tunindex & -- & {n(r.sharpe_IS)} & {n(r.sharpe_OOS)} & {n(r.sortino_OOS)} & "
        f"{p(r.rendement_OOS)} & {p(r.volatilite_OOS)} & {p(r.drawdown_max_OOS)} & -- \\\\"
    )
    L[-1] += r" \bottomrule\end{tabular}}"
    L.append(
        r"\par\smallskip{\footnotesize $N$ : nombre de titres de poids non nul. "
        r"Rdt : rendement log annualisé ; Vol. : volatilité annualisée ; DD : drawdown maximal ; "
        r"Turn. : turnover annualisé, hors échantillon. Portefeuilles rééquilibrés chaque jour aux poids cibles, sans frais. "
        r"IS : 03/01/2023-31/12/2025 (750 séances) ; OOS : 02/01/2026-03/11/2026 (209 séances) ; "
        r"$r_f=\ln(1{,}07)$, annualisation sur 252 séances.}"
    )
    L.append(r"\end{table}")
    return "\n".join(L)


def medoides_table():
    m = pd.read_csv(D / "medoides.csv")
    L = [
        r"\begin{table}[htbp]\centering\scriptsize",
        r"\caption{Profils médians des clusters d'apprentissage et médoïdes (5 features, train 2023-2025)}\label{tab:ext-a-medoides}",
        r"{\setlength{\tabcolsep}{3pt}\begin{tabular}{llrlrrrrr}\toprule",
        r"Univers & Cluster & $n$ & Médoïde & Rdt médian & Vol.\ médiane & Skew.\ médian & CVaR 95\,\% & Bêta médian \\ \midrule",
    ]
    for u in ["75 titres", "57 liquides"]:
        g = m[m.Univers == u].sort_values("cluster")
        for i, (_, r) in enumerate(g.iterrows()):
            L.append(
                f"{u if i == 0 else ''} & {int(r.cluster)} & {int(r.taille)} & \\textbf{{{r.medoide}}} & "
                f"{p(r.rendement_annualise_median)} & {p(r.volatilite_annualisee_median)} & "
                f"{n(r.skewness_median)} & {p(r.cvar_95_median)} & {n(r.beta_median)} \\\\"
            )
        L.append(r"\midrule")
    L[-1] = r"\bottomrule\end{tabular}}"
    L.append(
        r"\par\smallskip{\footnotesize Les colonnes sont les médianes des 5 features dans le cluster. "
        r"Le médoïde est le titre le plus proche du centre du cluster (distance euclidienne dans l'espace standardisé). "
        r"Un cluster de taille 1 (PLTU) est un point isolé : le médoïde est le titre lui-même.}"
    )
    L.append(r"\end{table}")
    return "\n".join(L)


def secteurs_table():
    s = pd.read_csv(D / "secteurs_clusters.csv")
    secteurs = ["Financier", "Consommation", "Industries", "Sante", "Technologie et telecoms"]
    entetes = ["Financier", "Consommation", "Industries", "Santé", "Technologie"]
    L = [
        r"\begin{table}[htbp]\centering\scriptsize",
        r"\caption{Composition sectorielle des clusters (classification BVMT, train 2023-2025)}\label{tab:ext-a-secteurs}",
        r"{\setlength{\tabcolsep}{4pt}\begin{tabular}{llr" + "r" * len(secteurs) + r"}\toprule",
        r"Univers & Cluster & $n$ & " + " & ".join(entetes) + r" \\ \midrule",
    ]
    for u in ["75 titres", "57 liquides"]:
        for i, c in enumerate([1, 2, 3]):
            q = s[(s.Univers == u) & (s.cluster == c)]
            total = int(q.n.sum())
            vals = [int(q[q.secteur == x].n.sum()) for x in secteurs]
            L.append(
                f"{u if i == 0 else ''} & {c} & {total} & " + " & ".join(str(v) for v in vals) + r" \\"
            )
        L.append(r"\midrule")
    L[-1] = r"\bottomrule\end{tabular}}"
    notes = []
    for u in ["75 titres", "57 liquides"]:
        q = s[s.Univers == u]
        ct = q.pivot(index="cluster", columns="secteur", values="n").fillna(0).astype(int)
        ct = ct.loc[:, [x for x in secteurs if x in ct.columns]]
        chi2, pval, dof, _ = chi2_contingency(ct.values)
        v = np.sqrt(chi2 / (ct.values.sum() * (min(ct.shape) - 1)))
        notes.append(f"{u} : $V={n(v,2)}$, $p={n(pval,2)}$")
    L.append(
        r"\par\smallskip{\footnotesize Effectifs. "
        + " ; ".join(notes)
        + r" (test d'indépendance cluster $\times$ secteur).}"
    )
    L.append(r"\end{table}")
    return "\n".join(L)


def anomalies_table():
    L = [
        r"\begin{table}[htbp]\centering\scriptsize",
        r"\caption{Les deux anomalies liquides : performance boursière et valorisation}\label{tab:ext-a-anomalies}",
        r"{\setlength{\tabcolsep}{2.3pt}\begin{tabular}{lrrrrrrrr}\toprule",
        r"Titre & 2023 & 2024 & 2025 & 2026 YTD & Cumul 2023-2026 & PER 31/12/2025 & PER 03/11/2026 & P/B 03/11/2026 \\ \midrule",
        r"SOTET & 22,0~\% & 110,3~\% & $-$18,3~\% & 357,8~\% & 860,1~\% & 5,1 & 23,2 & 3,1 \\",
        r"AB & 55,0~\% & 38,2~\% & 47,2~\% & 93,5~\% & 510,0~\% & 6,3 & 12,1 & 1,8 \\",
        r"\bottomrule\end{tabular}}",
        r"\par\smallskip{\footnotesize Rendements simples, prix ajustés des opérations sur titres. "
        r"2026 YTD : 02/01/2026-03/11/2026. PER calculé avec le bénéfice par action 2025 "
        r"(SOTET : 1,004 DT ; AB : 7,584 DT consolidé part du groupe). "
        r"P/B avec les capitaux propres 2025 (SOTET : 7,62 DT par action ; AB : 52,56 DT par action).}",
        r"\end{table}",
    ]
    return "\n".join(L)


if __name__ == "__main__":
    (A / "tab_ext_a_perf.tex").write_text(perf_table(), encoding="utf-8")
    (A / "tab_ext_a_medoides.tex").write_text(medoides_table(), encoding="utf-8")
    (A / "tab_ext_a_secteurs.tex").write_text(secteurs_table(), encoding="utf-8")
    (A / "tab_ext_a_anomalies.tex").write_text(anomalies_table(), encoding="utf-8")
    print("Tableaux Extension A écrits dans", A)
