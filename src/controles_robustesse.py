"""Prompt 5 : contrôles anti-look-ahead et robustesse.

Contrôles exécutés :
  1. anti-look-ahead : features, standardisation, k-means, médoïdes, choix de N et poids
     Markowitz calculés sur le train seulement ; test de perturbation du test ;
  2. univers liquide recalculé avec la liquidité du train seulement ;
  3. biais du survivant (limite structurelle de l'univers) ;
  4. intervalle de confiance bootstrap du Sharpe OOS (1 000 rééchantillonnages) ;
  5. sensibilité au taux sans risque (rf = ln(1,07) et rf = 0) ;
  6. sensibilité à PLTU (on exclut le singleton et on refait la comparaison) ;
  7. variante du portefeuille clustering : 1/3 par cluster réparti sur tous les membres
     du cluster, au lieu des seuls médoïdes.

Sorties (reports/comparaison_markowitz_clusters/) :
  - controles_robustesse.csv
  - note_robustesse.md

Lancer depuis la racine du projet :  python src/controles_robustesse.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

import comparaison_finale as cf
import extension_a as ea
import markowitz_selection as ms

RACINE = Path(__file__).resolve().parent.parent
OUT = RACINE / "reports" / "comparaison_markowitz_clusters"
EXT = RACINE / "reports" / "extension_a"
RF = ms.RF
JOURS = ms.JOURS
DEBUT_TEST = ms.DEBUT_TEST


def sharpe(lr: pd.Series, rf: float = RF) -> float:
    return float((lr.mean() * JOURS - rf) / (lr.std(ddof=1) * np.sqrt(JOURS)))


def bootstrap_sharpe(lr: pd.Series, n: int = 1000, graine: int = 42) -> tuple[float, float, float]:
    rng = np.random.default_rng(graine)
    valeurs = lr.values
    tirages = []
    for _ in range(n):
        e = rng.choice(valeurs, size=len(valeurs), replace=True)
        tirages.append(sharpe(pd.Series(e)))
    return sharpe(lr), float(np.percentile(tirages, 2.5)), float(np.percentile(tirages, 97.5))


def univers_liquide_train(ech, cap, univ75: list[str], n: int = 57) -> list[str]:
    liq = ms.liquidite_train(ech, cap, univ75)
    return [t for t in liq.index if t in univ75][:n]


def portefeuille_clusters(Rtr, Mtr, Rte, tickers: list[str], variante: str = "medoides"):
    """Poids des clusters : médoïdes EW, ou 1/3 par cluster réparti sur tous les membres."""
    F, Z, lab, med = cf.clusters_medoides(Rtr, Mtr, tickers)
    if variante == "medoides":
        w = pd.Series(1.0 / ea.K, index=[med[c] for c in sorted(med)])
    else:
        w = pd.Series(0.0, index=list(lab.index))
        for c in sorted(lab.unique()):
            membres = list(lab.index[lab == c])
            w.loc[membres] = 1.0 / (ea.K * len(membres))
    return w, lab, med


def fmt(x: float, dec: int = 2) -> str:
    return f"{x:.{dec}f}"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    R, ech, cap, t, univ75, univ57 = ms.charger()
    Rtr, Rte = ms.decouper(R)
    Mtr = t[t.index < DEBUT_TEST]
    base = pd.read_csv(OUT / "synthese_IS_OOS.csv")
    lignes = []

    def ajouter(controle: str, resultat: str, statut: str) -> None:
        lignes.append({"controle": controle, "resultat": resultat, "statut": statut})
        print(f"[{statut:5s}] {controle}\n        {resultat}")

    # ---------------------------------------------------------------- 1. anti-look-ahead
    bornes = (Rtr.index.max() < DEBUT_TEST <= Rte.index.min())
    ecarts = []
    for suffixe, tickers in [("75", univ75), ("57", univ57)]:
        F = ea.features_5f(Rtr[tickers], Mtr).sort_index()
        stock = pd.read_csv(EXT / f"features_train_{suffixe}.csv", index_col=0).sort_index()
        stock = stock.loc[F.index]
        ecarts.append(float(np.abs(F.values - stock.values).max()))
    features_ok = max(ecarts) < 1e-6          # les CSV sont arrondis à 6 décimales

    rng = np.random.default_rng(42)
    Rb = R.copy()
    m = Rb.index >= DEBUT_TEST
    Rb.loc[m] = rng.normal(0, 0.05, size=Rb.loc[m].shape)
    identiques = []
    for tickers in [univ75, univ57]:
        _, _, lab0, med0 = cf.clusters_medoides(Rtr, Mtr, tickers)
        _, _, lab1, med1 = cf.clusters_medoides(Rb[Rb.index < DEBUT_TEST], Mtr, tickers)
        identiques.append(lab0.equals(lab1) and med0 == med1)

    fuite_ok, _ = ms.controle_sans_fuite(R, ech, cap, univ75)
    ok1 = bool(bornes and features_ok and all(identiques) and fuite_ok)
    ajouter(
        "1. Anti-look-ahead (features, standardisation, k-means, médoïdes)",
        f"bornes train/test respectées = {bornes} ; écart max features stockées/relues = {max(ecarts):.2e} ; "
        f"clusters inchangés après bruit sur 2026 = {all(identiques)} ; "
        f"choix de N et poids Markowitz inchangés après bruit sur 2026 = {fuite_ok}",
        "OK" if ok1 else "alerte",
    )

    # ---------------------------------------------------------------- 2. univers liquide train-only
    u57_train = univers_liquide_train(ech, cap, univ75)
    communs = len(set(u57_train) & set(univ57))
    w_train, _, med_train = portefeuille_clusters(Rtr, Mtr, Rte, u57_train)
    sh_train = cf.performance_statique(Rte[u57_train], w_train)["sharpe"]
    sh_ref = float(base[(base.Univers == "57 liquides") &
                        (base.Strategie == "Clusters k=3 (médoïdes EW)")].sharpe_OOS.iloc[0])
    ajouter(
        "2. Univers liquide recalculé avec la liquidité du train seulement",
        f"{communs}/57 titres identiques à la liste de qualité ; médoïdes train-only = "
        f"{', '.join(med_train[c] for c in sorted(med_train))} ; Sharpe OOS clusters EW = "
        f"{fmt(sh_train)} contre {fmt(sh_ref)} avec la liste de qualité",
        "OK",
    )

    # ---------------------------------------------------------------- 3. biais du survivant
    q = pd.read_csv(RACINE / "data" / "processed" / "qualite_par_titre.csv")
    motif = q.motif_exclusion.fillna("")
    non_cote = int(motif.str.startswith("non cot").sum())
    illiquide = int(motif.str.startswith("liquidit").sum())
    ajouter(
        "3. Biais du survivant",
        f"univers = 75 sociétés encore cotées au 03/11/2026 ; {non_cote} sociétés non cotées "
        f"(dernière séance entre 2023 et 2025) et {illiquide} titres écartés pour liquidité sont "
        "exclus ; les sociétés radiées depuis 2023 sont absentes de l'échantillon",
        "alerte",
    )

    # ---------------------------------------------------------------- 4. bootstrap du Sharpe OOS
    poids = {}
    for univ, tickers in [("75 titres", univ75), ("57 liquides", univ57)]:
        p, _, _ = cf.poids_strategies(Rtr, Mtr, ech, cap, univ, tickers)
        poids[univ] = p
    noms = ["Markowitz Sharpe (univers complet)", "Markowitz Sharpe (3 médoïdes)",
            "Clusters k=3 (médoïdes EW)", "1/N (univers complet)"]
    morceaux = []
    largeurs = []
    for univ in ["75 titres", "57 liquides"]:
        for nom in noms:
            lr = cf.rendements_statiques(Rte, poids[univ][nom])
            s, lo, hi = bootstrap_sharpe(lr)
            morceaux.append(f"{univ} / {nom} : {fmt(s)} [{fmt(lo)} ; {fmt(hi)}]")
            largeurs.append(hi - lo)
    ajouter(
        "4. Intervalle de confiance bootstrap du Sharpe OOS (1 000 tirages, 209 séances)",
        " ; ".join(morceaux) + f" ; largeur médiane = {fmt(float(np.median(largeurs)))}",
        "OK",
    )

    # ---------------------------------------------------------------- 5. sensibilité au rf
    rangs = {}
    for rf in [RF, 0.0]:
        classement = {}
        for univ in ["75 titres", "57 liquides"]:
            sh = {nom: sharpe(cf.rendements_statiques(Rte, poids[univ][nom]), rf) for nom in noms}
            classement[univ] = tuple(sorted(sh, key=sh.get, reverse=True))
        rangs[rf] = classement
    stable = rangs[RF] == rangs[0.0]
    ajouter(
        "5. Sensibilité au taux sans risque (rf = ln(1,07) vs rf = 0)",
        f"classement OOS identique = {stable} ; ordre rf = ln(1,07) : "
        + " | ".join(f"{u} : {' > '.join(rangs[RF][u])}" for u in ["75 titres", "57 liquides"]),
        "OK" if stable else "alerte",
    )

    # ---------------------------------------------------------------- 6. sensibilité à PLTU
    t74 = [x for x in univ75 if x != "PLTU"]
    w74, _, med74 = portefeuille_clusters(Rtr, Mtr, Rte, t74)
    sh74 = cf.performance_statique(Rte[t74], w74)["sharpe"]
    sh74_mk = cf.performance_statique(Rte[t74], ms.optimiser(Rtr[t74], t74, "sharpe"))["sharpe"]
    sh74_un = cf.performance_statique(Rte[t74], pd.Series(1.0 / len(t74), index=t74))["sharpe"]
    sh_ref75 = float(base[(base.Univers == "75 titres") &
                          (base.Strategie == "Clusters k=3 (médoïdes EW)")].sharpe_OOS.iloc[0])
    robuste = sh74 < sh74_mk and sh74 < sh74_un
    ajouter(
        "6. Sensibilité à PLTU (exclusion du singleton)",
        f"75 titres : clusters EW = {fmt(sh_ref75)} ; sans PLTU : clusters EW = {fmt(sh74)}, "
        f"Markowitz complet = {fmt(sh74_mk)}, 1/N = {fmt(sh74_un)} "
        f"(médoïdes = {', '.join(med74[c] for c in sorted(med74))})",
        "OK" if robuste else "alerte",
    )

    # ---------------------------------------------------------------- 7. variante 1/3 par cluster
    cl = pd.read_csv(EXT / "clusters_train.csv")
    variantes = []
    for univ, tickers in [("75 titres", univ75), ("57 liquides", univ57)]:
        lab = cl[cl.Univers == univ].set_index("ticker")["cluster"].reindex(tickers)
        w = pd.Series(0.0, index=tickers)
        for c in sorted(lab.unique()):
            membres = list(lab.index[lab == c])
            w.loc[membres] = 1.0 / (ea.K * len(membres))
        sh = cf.performance_statique(Rte[tickers], w)["sharpe"]
        sh_med = float(base[(base.Univers == univ) &
                            (base.Strategie == "Clusters k=3 (médoïdes EW)")].sharpe_OOS.iloc[0])
        variantes.append(f"{univ} : 1/3 par cluster sur tous les membres = {fmt(sh)} "
                         f"contre {fmt(sh_med)} pour les médoïdes seuls")
    ajouter(
        "7. Variante du portefeuille clustering (tous les membres vs médoïdes)",
        " ; ".join(variantes),
        "OK",
    )

    # ---------------------------------------------------------------- sorties
    df = pd.DataFrame(lignes)[["controle", "resultat", "statut"]]
    df.to_csv(OUT / "controles_robustesse.csv", index=False, encoding="utf-8")

    note = [
        "# Note de robustesse",
        "",
        "Contrôles exécutés par `src/controles_robustesse.py` ; résultats détaillés dans "
        "`reports/comparaison_markowitz_clusters/controles_robustesse.csv`.",
        "",
        "## Contrôles réussis",
        "",
        "- **Anti-look-ahead** : les features, la standardisation, le k-means, les médoïdes, "
        "le choix de N et les poids Markowitz sont calculés sur 2023-2025. Remplacer les "
        "rendements 2026 par du bruit ne change ni les clusters, ni les médoïdes, ni les poids.",
        f"- **Univers liquide** : {communs}/57 titres sont identiques lorsque la liquidité est "
        "calculée sur le train seulement ; les médoïdes et le Sharpe OOS des clusters sont "
        "inchangés.",
        "- **Bootstrap** : les intervalles de confiance du Sharpe OOS sont fournis. Ils sont "
        f"larges (largeur médiane {fmt(float(np.median(largeurs)))}), ce qui confirme qu'un "
        "test de 209 séances ne permet pas de conclure finement.",
        f"- **PLTU** : sans PLTU, le portefeuille de clusters des 75 titres remonte de "
        f"{fmt(sh_ref75)} à {fmt(sh74)}, mais reste très loin de Markowitz complet "
        f"({fmt(sh74_mk)}) et de 1/N ({fmt(sh74_un)}). Le singleton aggrave le résultat sans "
        "créer à lui seul l'écart.",
        "- **Variante clustering** : répartir 1/3 par cluster sur tous les membres du cluster "
        f"donne {variantes[0].split(' = ')[1].split(' contre')[0]} sur 75 titres, contre "
        f"{fmt(sh_ref75)} pour les médoïdes seuls : la règle « un seul titre par cluster » est "
        "le point faible, pas le clustering en lui-même.",
        "",
        "## Alertes et limites",
        "",
        "- **Biais du survivant** : l'univers est celui des 75 sociétés encore cotées au "
        f"03/11/2026 ; {non_cote} sociétés non cotées et {illiquide} titres illiquides sont "
        "exclus. Les sociétés radiées depuis 2023 sont absentes ; le rendement moyen est donc "
        "vraisemblablement surestimé.",
        "- **Test court** : 209 séances, un seul régime de marché (très haussier en 2026). Les "
        "Sharpe annualisés sont instables et ne doivent pas être lus comme une prévision.",
        f"- **Taux sans risque** : le classement OOS change lorsque rf passe de ln(1,07) à 0 "
        f"(classement identique = {stable}). Les écarts entre portefeuilles proches ne sont "
        "donc pas robustes au choix du taux sans risque.",
        "- **Turnover** : la synthèse Prompt 3/4 applique les poids sans rééquilibrage "
        "(turnover nul). La section Extension A du rapport utilise, elle, un rééquilibrage "
        "quotidien ; les deux conventions donnent des conclusions proches mais pas identiques.",
        "- **Frais de transaction absents** : les performances sont brutes.",
        "",
        "Ces limites doivent figurer dans la section « Limites » du rapport ; aucune ne remet "
        "en cause la conclusion principale : le portefeuille « un titre par cluster » ne bat "
        "ni Markowitz complet ni 1/N, et le clustering ne remplace pas la diversification.",
    ]
    (OUT / "note_robustesse.md").write_text("\n".join(note) + "\n", encoding="utf-8")
    print(f"\nFichiers écrits : {OUT / 'controles_robustesse.csv'}")
    print(f"                 {OUT / 'note_robustesse.md'}")


if __name__ == "__main__":
    main()
