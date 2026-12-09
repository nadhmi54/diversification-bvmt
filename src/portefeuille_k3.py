"""Prompt 2 : portefeuille k = 3 sur les 5 features, recalculé sur le train.

Le clustering est strictement train-only : les 5 features sont calculées sur les
séances du 03/01/2023 au 31/12/2025, standardisées avec la moyenne et l'écart-type
du train, puis un k-means k = 3 (k-means++, 50 départs, graine 42) est estimé.
Le médoïde d'un cluster est le titre le plus proche du centre en distance
euclidienne dans l'espace standardisé. Le portefeuille met 1/3 sur les 3 médoïdes.

Sorties (reports/comparaison_markowitz_clusters/) :
  - clusters_train_75.csv, clusters_train_57.csv
  - portefeuille_cluster_75.csv, portefeuille_cluster_57.csv
  - metriques_cluster_IS_OOS.csv

Lancer depuis la racine du projet :  python src/portefeuille_k3.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

import extension_a as ea
import markowitz_selection as ms

RACINE = Path(__file__).resolve().parent.parent
OUT = RACINE / "reports" / "comparaison_markowitz_clusters"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    R, ech, cap, t, univ75, univ57 = ms.charger()
    Rtr, Rte = ms.decouper(R)
    Mtr = t[t.index < ea.DEBUT_TEST]

    # Contrôle explicite : aucune séance 2026 dans le clustering.
    assert Rtr.index.max() < ea.DEBUT_TEST, "Fuite : une séance de test est dans le train"
    print(f"Train : {Rtr.index.min():%d/%m/%Y} → {Rtr.index.max():%d/%m/%Y} ({len(Rtr)} séances)")
    print(f"Test  : {Rte.index.min():%d/%m/%Y} → {Rte.index.max():%d/%m/%Y} ({len(Rte)} séances)")
    print("Features, standardisation et k-means estimés sur le train uniquement.\n")

    metriques = []
    for univ, tickers in [("75 titres", univ75), ("57 liquides", univ57)]:
        suffixe = univ.split()[0]
        F = ea.features_5f(Rtr[tickers], Mtr)
        Z, lab = ea.segmenter(F)
        med = ea.medoides(Z, lab)
        med_list = [med[c] for c in sorted(med)]
        poids = pd.Series(1.0 / ea.K, index=med_list)

        # Table des titres : cluster, taille, distance au centre, features, poids.
        lignes = []
        for tk in lab.index:
            cl = int(lab[tk])
            lignes.append({
                "ticker": tk,
                "cluster": cl,
                "taille": int((lab == cl).sum()),
                "distance_au_centre": float(np.linalg.norm(Z.loc[tk].values - Z[lab == cl].mean().values)),
                "medoide": bool(tk == med[cl]),
                **{f: float(F.loc[tk, f]) for f in ea.FEATURES},
                "poids": float(poids.get(tk, 0.0)),
            })
        cl = pd.DataFrame(lignes)
        cl.to_csv(OUT / f"clusters_train_{suffixe}.csv", index=False, float_format="%.6f")

        pf = pd.DataFrame({
            "Univers": univ,
            "ticker": med_list,
            "cluster": sorted(med),
            "poids": [float(poids[x]) for x in med_list],
        })
        pf.to_csv(OUT / f"portefeuille_cluster_{suffixe}.csv", index=False, float_format="%.6f")

        # Performances IS et OOS du portefeuille équipondéré sur les médoïdes.
        ligne = {"Univers": univ, "Methode": "clusters_k3_medoides", "N": len(med_list),
                 "medoides": " ".join(med_list)}
        for periode, RR in [("IS", Rtr[tickers]), ("OOS", Rte[tickers])]:
            p = ea.performance(RR, poids)
            for cle, valeur in p.items():
                ligne[f"{cle}_{periode}"] = valeur
        metriques.append(ligne)

        tailles = ", ".join(
            f"cluster {c} : {int((lab == c).sum())} titres (médoïde {med[c]})" for c in sorted(med)
        )
        print(f"{univ} — k = {ea.K} : {tailles}")
        singleton = [c for c in sorted(med) if (lab == c).sum() == 1]
        if singleton:
            print(f"  ATTENTION : cluster(s) singleton {singleton} ; le portefeuille contient un titre isolé.")
        print(f"  médoïdes retenus : {', '.join(med_list)} ; poids 1/3 chacun\n")

    cols = ["Univers", "Methode", "N", "medoides",
            "rendement_IS", "volatilite_IS", "sharpe_IS", "sortino_IS", "drawdown_max_IS",
            "rendement_OOS", "volatilite_OOS", "sharpe_OOS", "sortino_OOS", "drawdown_max_OOS"]
    m = pd.DataFrame(metriques)[cols]
    m.to_csv(OUT / "metriques_cluster_IS_OOS.csv", index=False, float_format="%.6f")
    print(m.round(3).to_string(index=False))
    print(f"\nFichiers écrits dans {OUT}")


if __name__ == "__main__":
    main()
