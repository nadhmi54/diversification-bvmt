"""Construit le classeur Excel des portefeuilles Markowitz 2023-2026.

Le fichier d'origine ne contenait que trois portefeuilles (Sharpe maximal, variance
minimale, 1/N), avec des poids estimés sur toute la période 2023-2026 — donc avec
l'information de la période de test. Ce script corrige ce point et ajoute les
portefeuilles construits dans le projet :

  - Markowitz Sharpe et variance minimale, univers complet ;
  - Markowitz Sharpe et variance minimale, top-N retenu par validation 2025 ;
  - clusters k = 3 (médoïdes équipondérés) ;
  - Markowitz Sharpe et variance minimale sur les 3 médoïdes ;
  - HRP et 1/N.

Tous les poids sont estimés sur 2023-2025 uniquement, puis évalués sur 2026.
Deux conventions de performance sont reportées : poids statiques (buy-and-hold)
et rééquilibrage quotidien aux poids cibles.

Sortie : reports/Markowitz_2023_2026_portefeuilles_complets.xlsx

Lancer depuis la racine du projet :  python src/excel_portefeuilles.py
"""
from __future__ import annotations

from datetime import date
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "src"))

import comparaison_finale as cf  # noqa: E402
import extension_a as ea  # noqa: E402
import markowitz_selection as ms  # noqa: E402

SORTIE = RACINE / "reports" / "Markowitz_2023_2026_portefeuilles_complets.xlsx"
FIG_MC = RACINE / "reports" / "comparaison_markowitz_clusters" / "simulations_markowitz.png"
CSV_MC = RACINE / "reports" / "comparaison_markowitz_clusters" / "synthese_simulations_markowitz.csv"

NAVY = "1F3A5F"
ORANGE = "E07A1F"
FOND = "EEF2F7"
FOND_ALT = "F7F9FC"
GRIS = "5A6B7F"
BORD = "C9D2DD"
BLANC = "FFFFFF"

# clé dans comparaison_finale, libellé Excel, famille, nombre de candidats
PORTEFEUILLES = [
    ("Markowitz Sharpe (univers complet)", "Markowitz Sharpe — complet", "Markowitz", "univers"),
    ("Markowitz variance min. (univers complet)", "Markowitz variance min. — complet", "Markowitz", "univers"),
    ("Markowitz Sharpe (top-N retenu)", "Markowitz Sharpe — top-N (validation 2025)", "Markowitz", "top_sharpe"),
    ("Markowitz variance min. (top-N retenu)", "Markowitz variance min. — top-N (validation 2025)", "Markowitz", "top_variance"),
    ("Clusters k=3 (médoïdes EW)", "Clusters k = 3 — médoïdes équipondérés", "Clustering", 3),
    ("Markowitz Sharpe (3 médoïdes)", "Markowitz Sharpe — 3 médoïdes", "Clustering", 3),
    ("Markowitz variance min. (3 médoïdes)", "Markowitz variance min. — 3 médoïdes", "Clustering", 3),
    ("HRP (univers complet)", "HRP — complet", "Passif", "univers"),
    ("1/N (univers complet)", "1/N — complet", "Passif", "univers"),
]

EPAIS = Side(style="thin", color=BORD)
BORDURE = Border(left=EPAIS, right=EPAIS, top=EPAIS, bottom=EPAIS)
BORDURE_HAUT = Border(left=EPAIS, right=EPAIS, top=Side(style="medium", color=NAVY), bottom=EPAIS)


# ------------------------------------------------------------------ données
def charger_contexte():
    R, ech, cap, t, univ75, univ57 = ms.charger()
    Rtr, Rte = ms.decouper(R)
    Mtr = t[t.index < ms.DEBUT_TEST]
    univers = pd.read_csv(RACINE / "data" / "processed" / "univers.csv").set_index("ticker")
    secteurs = pd.read_csv(RACINE / "data" / "processed" / "secteurs.csv").set_index("ticker")
    return R, Rtr, Rte, Mtr, ech, cap, t, univ75, univ57, univers, secteurs


def poids_propres(w: pd.Series) -> pd.Series:
    """Supprime les poids négligeables puis renormalise (convention du rapport)."""
    w = w[w > ms.POIDS_MIN_AFFICHE]
    if w.empty:
        raise ValueError("portefeuille vide")
    return w / w.sum()


def construire_lignes_poids(Rtr, Mtr, ech, cap, univ, tickers, univers, secteurs):
    poids, familles, info = cf.poids_strategies(Rtr, Mtr, ech, cap, univ, tickers)
    clusters = pd.read_csv(
        RACINE / "reports" / "comparaison_markowitz_clusters"
        / ("clusters_train_75.csv" if univ == "75 titres" else "clusters_train_57.csv")
    ).set_index("ticker")

    n_univ = len(tickers)
    candidats = {
        "univers": n_univ,
        "top_sharpe": info["N_top_sharpe"],
        "top_variance": info["N_top_variance"],
        3: 3,
    }

    lignes = []
    for cle, libelle, famille, cand in PORTEFEUILLES:
        w = poids_propres(poids[cle])
        assert abs(w.sum() - 1.0) < 1e-9
        n_cand = candidats[cand]
        for rang, (ticker, p) in enumerate(w.sort_values(ascending=False).items(), start=1):
            lignes.append({
                "Univers": univ,
                "Portefeuille": libelle,
                "Famille": famille,
                "Candidats": n_cand,
                "Rang": rang,
                "Ticker": ticker,
                "Société": univers.loc[ticker, "nom"] if ticker in univers.index else ticker,
                "ISIN": univers.loc[ticker, "isin"] if ticker in univers.index else "",
                "Secteur ICB": secteurs.loc[ticker, "secteur_icb"] if ticker in secteurs.index else "",
                "Poids": float(p),
                "Cluster": int(clusters.loc[ticker, "cluster"]) if ticker in clusters.index else "",
                "Médoïde": "Oui" if ticker in clusters.index and bool(clusters.loc[ticker, "medoide"]) else "",
            })
    return lignes, poids, info


def construire_synthese(Rtr, Rte, t, poids_par_univ):
    lignes = []
    for univ, poids, info in poids_par_univ:
        n_univ = len(next(iter(poids.values())))
        for cle, libelle, famille, cand in PORTEFEUILLES:
            w = poids_propres(poids[cle])
            p_is_s = cf.performance_statique(Rtr, w)
            p_oos_s = cf.performance_statique(Rte, w)
            p_is_d = ms.performance(Rtr, w)
            p_oos_d = ms.performance(Rte, w)
            n_cand = {"univers": n_univ, "top_sharpe": info["N_top_sharpe"],
                      "top_variance": info["N_top_variance"], 3: 3}[cand]
            lignes.append({
                "Univers": univ, "Portefeuille": libelle, "Famille": famille,
                "Candidats": n_cand, "N": int(len(w)),
                "Sharpe IS (statique)": p_is_s["sharpe"],
                "Sharpe OOS (statique)": p_oos_s["sharpe"],
                "Sharpe IS (rééquilibré)": p_is_d["sharpe"],
                "Sharpe OOS (rééquilibré)": p_oos_d["sharpe"],
                "Δ Sharpe OOS−IS": p_oos_s["sharpe"] - p_is_s["sharpe"],
                "Rdt OOS": p_oos_s["rendement"],
                "Vol. OOS": p_oos_s["volatilite"],
                "DD OOS": p_oos_s["drawdown_max"],
                "Sortino OOS": p_oos_s["sortino"],
            })

    # Tunindex : même indice dans les deux univers
    ti = t[t.index >= ms.DEBUT_TEST]
    ti_tr = t[t.index < ms.DEBUT_TEST]
    p_is = ea.performance_indice(ti_tr)
    p_oos = ea.performance_indice(ti)
    for univ in ["75 titres", "57 liquides"]:
        lignes.append({
            "Univers": univ, "Portefeuille": "Tunindex", "Famille": "Indice",
            "Candidats": 1, "N": 1,
            "Sharpe IS (statique)": p_is["sharpe"],
            "Sharpe OOS (statique)": p_oos["sharpe"],
            "Sharpe IS (rééquilibré)": p_is["sharpe"],
            "Sharpe OOS (rééquilibré)": p_oos["sharpe"],
            "Δ Sharpe OOS−IS": p_oos["sharpe"] - p_is["sharpe"],
            "Rdt OOS": p_oos["rendement"],
            "Vol. OOS": p_oos["volatilite"],
            "DD OOS": p_oos["drawdown_max"],
            "Sortino OOS": p_oos["sortino"],
        })
    return lignes


def construire_in_sample(R, univ75, univ57, univers):
    """Ancienne convention : poids estimés sur 2023-2026 (toute la période)."""
    lignes = []
    for univ, tickers in [("75 titres", univ75), ("57 liquides", univ57)]:
        portefeuilles = [
            ("sharpe", "Markowitz Sharpe — complet (in-sample)"),
            ("variance", "Markowitz variance min. — complet (in-sample)"),
        ]
        for objectif, libelle in portefeuilles:
            w = poids_propres(ms.optimiser(R[tickers], tickers, objectif))
            for rang, (ticker, p) in enumerate(w.sort_values(ascending=False).items(), start=1):
                lignes.append({
                    "Univers": univ, "Portefeuille": libelle, "Rang": rang,
                    "Ticker": ticker,
                    "Société": univers.loc[ticker, "nom"] if ticker in univers.index else ticker,
                    "Poids": float(p),
                })
        w = pd.Series(1.0 / len(tickers), index=tickers)
        for rang, (ticker, p) in enumerate(w.sort_values(ascending=False).items(), start=1):
            lignes.append({
                "Univers": univ, "Portefeuille": "1/N — complet (in-sample)", "Rang": rang,
                "Ticker": ticker,
                "Société": univers.loc[ticker, "nom"] if ticker in univers.index else ticker,
                "Poids": float(p),
            })
    return lignes


# ------------------------------------------------------------------ mise en forme
def titre(ws, texte, sous_titre, largeur_colonnes):
    n = len(largeur_colonnes)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=n)
    c = ws.cell(1, 1, texte)
    c.font = Font(name="Calibri", size=18, bold=True, color=NAVY)
    c.alignment = Alignment(vertical="center")
    ws.row_dimensions[1].height = 30
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=n)
    c = ws.cell(2, 1, sous_titre)
    c.font = Font(name="Calibri", size=10.5, italic=True, color=GRIS)
    c.alignment = Alignment(vertical="center", wrap_text=True)
    ws.row_dimensions[2].height = 28
    for i, largeur in enumerate(largeur_colonnes, start=1):
        ws.column_dimensions[get_column_letter(i)].width = largeur


def entete(ws, ligne, colonnes):
    for j, nom in enumerate(colonnes, start=1):
        c = ws.cell(ligne, j, nom)
        c.font = Font(name="Calibri", size=10, bold=True, color=BLANC)
        c.fill = PatternFill("solid", fgColor=NAVY)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = BORDURE
    ws.row_dimensions[ligne].height = 34


def note(ws, ligne, texte, n_colonnes, hauteur=34):
    ws.merge_cells(start_row=ligne, start_column=1, end_row=ligne, end_column=n_colonnes)
    c = ws.cell(ligne, 1, texte)
    c.font = Font(name="Calibri", size=9, italic=True, color=GRIS)
    c.alignment = Alignment(vertical="top", wrap_text=True)
    ws.row_dimensions[ligne].height = hauteur


def feuille_lecture(wb, synthese):
    ws = wb.active
    ws.title = "Lecture"
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 2
    ws.column_dimensions["B"].width = 26
    ws.column_dimensions["C"].width = 105

    ws.merge_cells("B1:C1")
    c = ws["B1"]
    c.value = "Markowitz 2023-2026 — portefeuilles construits"
    c.font = Font(name="Calibri", size=18, bold=True, color=NAVY)
    ws.row_dimensions[1].height = 32
    ws.merge_cells("B2:C2")
    c = ws["B2"]
    c.value = ("Poids estimés sur l'apprentissage 2023-2025, évalués sur 2026 · "
               "fichier corrigé et complété")
    c.font = Font(name="Calibri", size=11, italic=True, color=ORANGE)
    ws.row_dimensions[2].height = 20
    ws.merge_cells("B3:C3")
    c = ws["B3"]
    c.value = f"Version du {date.today():%d/%m/%Y}"
    c.font = Font(name="Calibri", size=9, color=GRIS)

    blocs = [
        ("Objet", [
            "Ce classeur rassemble les portefeuilles construits dans le projet : Markowitz complet "
            "(Sharpe maximal et variance minimale), top-N retenu par validation 2025, clusters k = 3 "
            "(médoïdes équipondérés), Markowitz sur les 3 médoïdes, HRP et 1/N. Il contient les poids "
            "détaillés et les performances apprentissage / test.",
        ]),
        ("Correction apportée au fichier d'origine", [
            "La version d'origine contenait trois portefeuilles (Sharpe maximal, variance minimale, 1/N) "
            "dont les poids étaient estimés sur toute la période 2023-2026, 2026 incluse. Comme 2026 est "
            "la période de test, ces poids contenaient de l'information future.",
            "Les poids des feuilles « 75 titres » et « 57 liquides » sont désormais estimés sur "
            "2023-2025 uniquement. Conséquence : 35 et 32 titres actifs (au lieu de 34 et 29) pour le "
            "Sharpe maximal, 65 et 54 (au lieu de 64 et 51) pour la variance minimale. La feuille "
            "« In-sample 2023-2026 » conserve les anciens poids, à titre d'audit.",
        ]),
        ("Protocole", [
            "Apprentissage : 03/01/2023 – 31/12/2025 (750 séances). Test : 02/01/2026 – 03/11/2026 "
            "(209 séances). Taux sans risque r_f = ln(1,07). Annualisation : 252 séances. Poids longs, "
            "somme = 1. Les poids inférieurs à 0,01 % sont ignorés puis le portefeuille est renormalisé. "
            "Graine 42. Aucune donnée de 2026 n'entre dans le choix des titres ni dans l'optimisation.",
        ]),
        ("Deux conventions de performance", [
            "Statique (buy-and-hold, turnover nul) : les poids sont achetés au premier jour puis laissés "
            "dériver. Rééquilibré (quotidien) : retour aux poids cibles à chaque séance. Les poids sont "
            "identiques ; seules les performances diffèrent. La feuille « Synthèse » donne les deux "
            "ratios de Sharpe, IS et OOS.",
        ]),
        ("Contenu des feuilles", [
            "Synthèse : une ligne par portefeuille et par univers (N, Sharpe IS/OOS dans les deux "
            "conventions, rendement, volatilité, drawdown, Sortino).",
            "75 titres et 57 liquides : composition détaillée (rang, ticker, société, ISIN, secteur, "
            "poids, cluster, médoïde).",
            "Markowitz répété : résumé des 1 000 sous-univers tirés au hasard (distribution du Sharpe OOS).",
            "In-sample 2023-2026 : anciens poids estimés sur toute la période, conservés pour audit et "
            "à ne pas utiliser pour une évaluation hors échantillon.",
        ]),
        ("Sources", [
            "src/markowitz_selection.py, src/comparaison_finale.py, src/extension_a.py, "
            "src/markowitz_monte_carlo.py, src/excel_portefeuilles.py. Données : data/processed/ "
            "(univers.csv, secteurs.csv, prix_ajustes.csv).",
        ]),
        ("Avertissement", [
            "Une seule fenêtre de test (209 séances), marché très haussier, sans frais de transaction ni "
            "contrainte de liquidité à l'exécution. Les résultats indiquent une tendance, pas une règle "
            "d'investissement.",
        ]),
    ]

    r = 5
    for section, paragraphes in blocs:
        c = ws.cell(r, 2, section)
        c.font = Font(name="Calibri", size=11, bold=True, color=BLANC)
        c.fill = PatternFill("solid", fgColor=NAVY)
        c.alignment = Alignment(vertical="center")
        ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=3)
        ws.row_dimensions[r].height = 20
        r += 1
        for p in paragraphes:
            ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=3)
            c = ws.cell(r, 2, p)
            c.font = Font(name="Calibri", size=10, color="1B2430")
            c.alignment = Alignment(vertical="top", wrap_text=True)
            ws.row_dimensions[r].height = max(16, 14 * (len(p) // 105 + 1))
            r += 1
        r += 1




def feuille_synthese(wb, synthese):
    ws = wb.create_sheet("Synthèse")
    ws.sheet_view.showGridLines = False
    colonnes = [
        "Univers", "Portefeuille", "Famille", "Candidats", "N",
        "Sharpe IS\n(statique)", "Sharpe OOS\n(statique)",
        "Sharpe IS\n(rééquilibré)", "Sharpe OOS\n(rééquilibré)",
        "Δ Sharpe\nOOS−IS", "Rdt OOS", "Vol. OOS", "DD OOS", "Sortino OOS",
    ]
    largeurs = [12, 40, 12, 9, 6, 10, 10, 10, 10, 10, 9, 9, 9, 9]
    titre(ws, "Synthèse des portefeuilles — apprentissage 2023-2025, test 2026",
          "Poids estimés sur 2023-2025. Deux conventions : statique (buy-and-hold) et rééquilibrage "
          "quotidien. r_f = ln(1,07), annualisation 252 séances.", largeurs)
    entete(ws, 4, colonnes)

    r = 5
    for ligne in synthese:
        for j, val in enumerate([
            ligne["Univers"], ligne["Portefeuille"], ligne["Famille"], ligne["Candidats"], ligne["N"],
            ligne["Sharpe IS (statique)"], ligne["Sharpe OOS (statique)"],
            ligne["Sharpe IS (rééquilibré)"], ligne["Sharpe OOS (rééquilibré)"],
            ligne["Δ Sharpe OOS−IS"], ligne["Rdt OOS"], ligne["Vol. OOS"],
            ligne["DD OOS"], ligne["Sortino OOS"],
        ], start=1):
            c = ws.cell(r, j, val)
            c.border = BORDURE
            c.font = Font(name="Calibri", size=10,
                          bold=(j == 2), color="1B2430")
            c.alignment = Alignment(horizontal="left" if j in (1, 2, 3) else "center",
                                    vertical="center")
            if j in (6, 7, 8, 9, 10):
                c.number_format = "0.00"
            elif j == 14:
                c.number_format = "0.00"
            elif j in (11, 12, 13):
                c.number_format = "0.00%"
        if ligne["Famille"] == "Indice":
            for j in range(1, len(colonnes) + 1):
                ws.cell(r, j).fill = PatternFill("solid", fgColor="E8EDF4")
        r += 1

    ws.freeze_panes = "C5"
    ws.auto_filter.ref = f"A4:N{r - 1}"
    ws.conditional_formatting.add(
        f"G5:G{r - 1}",
        ColorScaleRule(start_type="min", start_color="F8CBAD",
                       mid_type="percentile", mid_value=50, mid_color="FFE699",
                       end_type="max", end_color="A9D08E"),
    )
    ws.conditional_formatting.add(
        f"I5:I{r - 1}",
        ColorScaleRule(start_type="min", start_color="F8CBAD",
                       mid_type="percentile", mid_value=50, mid_color="FFE699",
                       end_type="max", end_color="A9D08E"),
    )
    note(ws, r + 1,
         "N : nombre de titres de poids non nul (après suppression des poids < 0,01 %). "
         "Candidats : nombre de titres avant optimisation (univers complet, top-N, 3 médoïdes). "
         "Statique : achat au premier jour puis buy-and-hold ; rééquilibré : retour aux poids cibles "
         "chaque séance. IS : 03/01/2023–31/12/2025 ; OOS : 02/01/2026–03/11/2026.", 14, 42)
    return ws


def feuille_poids(wb, nom_feuille, titre_feuille, sous_titre_feuille, lignes):
    ws = wb.create_sheet(nom_feuille)
    ws.sheet_view.showGridLines = False
    colonnes = ["Portefeuille", "Famille", "Rang", "Ticker", "Société", "ISIN",
                "Secteur ICB", "Poids", "Cluster", "Médoïde"]
    largeurs = [42, 12, 6, 9, 28, 15, 22, 10, 8, 9]
    titre(ws, titre_feuille, sous_titre_feuille, largeurs)
    entete(ws, 4, colonnes)

    r = 5
    precedent = None
    alterne = False
    for ligne in lignes:
        if ligne["Portefeuille"] != precedent:
            if precedent is not None:
                alterne = not alterne
            precedent = ligne["Portefeuille"]
        for j, val in enumerate([
            ligne["Portefeuille"], ligne["Famille"], ligne["Rang"], ligne["Ticker"],
            ligne["Société"], ligne["ISIN"], ligne["Secteur ICB"], ligne["Poids"],
            ligne["Cluster"], ligne["Médoïde"],
        ], start=1):
            c = ws.cell(r, j, val)
            c.border = BORDURE_HAUT if (j == 1 and ligne["Rang"] == 1) else BORDURE
            c.font = Font(name="Calibri", size=10,
                          bold=(j == 1 and ligne["Rang"] == 1), color="1B2430")
            c.alignment = Alignment(horizontal="left" if j in (1, 2, 5, 7) else "center",
                                    vertical="center")
            if j == 8:
                c.number_format = "0.000%"
            if alterne and j >= 1:
                c.fill = PatternFill("solid", fgColor=FOND_ALT)
        r += 1

    ws.freeze_panes = "E5"
    ws.auto_filter.ref = f"A4:J{r - 1}"
    note(ws, r + 1,
         "Chaque portefeuille est renormalisé : la somme de ses poids vaut 100 %. "
         "Les poids sont estimés sur 2023-2025 uniquement. Cluster et Médoïde proviennent du k-means "
         "à k = 3 estimé sur l'apprentissage (5 features standardisées).", 10, 30)
    return ws


def feuille_mc(wb):
    if not CSV_MC.exists():
        return None
    d = pd.read_csv(CSV_MC)
    ws = wb.create_sheet("Markowitz répété")
    ws.sheet_view.showGridLines = False
    colonnes = [
        "Univers", "Objectif", "N\ncandidats", "N effectif\nmoyen",
        "Sharpe IS\nmoyen", "Sharpe OOS\nmoyen", "Médiane\nOOS", "Écart-type\nOOS",
        "p5 OOS", "p95 OOS", "Part\n> 1/N", "Part\n> Tunindex",
        "Portefeuille\ndes poids moyens", "Portefeuille\ncomplet", "1/N", "Tunindex",
    ]
    largeurs = [12, 13, 8, 9, 9, 9, 8, 9, 8, 8, 8, 8, 11, 10, 8, 8]
    titre(ws, "Markowitz répété — 1 000 sous-univers tirés au hasard",
          "Pour chaque univers et chaque objectif, 1 000 sous-univers de même taille que le portefeuille "
          "complet sont optimisés sur 2023-2025 puis évalués sur 2026 (rééquilibrage quotidien, graine 42).",
          largeurs)
    entete(ws, 4, colonnes)

    r = 5
    for _, x in d.iterrows():
        vals = [
            x.Univers, x.Objectif, int(x.N_candidats), x.N_effectif_moyen,
            x.sharpe_IS_moyen, x.sharpe_OOS_moyen, x.sharpe_OOS_median, x.sharpe_OOS_std,
            x.sharpe_OOS_p5, x.sharpe_OOS_p95, x.part_battre_1N, x.part_battre_Tunindex,
            x.sharpe_OOS_portefeuille_moyen, x.sharpe_OOS_complet, x.sharpe_OOS_1N, x.sharpe_OOS_tunindex,
        ]
        for j, val in enumerate(vals, start=1):
            c = ws.cell(r, j, val)
            c.border = BORDURE
            c.font = Font(name="Calibri", size=10, color="1B2430")
            c.alignment = Alignment(horizontal="left" if j <= 2 else "center", vertical="center")
            if j == 3:
                c.number_format = "0"
            elif j == 4:
                c.number_format = "0.0"
            elif j in (11, 12):
                c.number_format = "0.0%"
            elif j >= 5:
                c.number_format = "0.00"
        r += 1

    ws.freeze_panes = "C5"
    ws.conditional_formatting.add(
        f"F5:F{r - 1}",
        ColorScaleRule(start_type="min", start_color="F8CBAD",
                       mid_type="percentile", mid_value=50, mid_color="FFE699",
                       end_type="max", end_color="A9D08E"),
    )
    note(ws, r + 1,
         "Lecture : le portefeuille complet (3,83 sur 75 ; 3,77 sur 57 pour le Sharpe maximal) est "
         "au-dessus de la moyenne des tirages mais seulement au 76e–79e centile ; un tirage sur cinq "
         "fait mieux. La dispersion du Sharpe maximal (écart-type 0,61–0,67) est deux à quatre fois "
         "plus forte que celle de la variance minimale (0,16–0,33). Le meilleur tirage (5,21) n'est "
         "pas un résultat : il n'était pas prévisible sur l'apprentissage.", 16, 58)

    if FIG_MC.exists():
        img = XLImage(str(FIG_MC))
        img.width, img.height = 1000, 576
        ws.add_image(img, f"A{r + 4}")
    return ws


def feuille_in_sample(wb, lignes):
    ws = wb.create_sheet("In-sample 2023-2026")
    ws.sheet_view.showGridLines = False
    colonnes = ["Univers", "Portefeuille", "Rang", "Ticker", "Société", "Poids"]
    largeurs = [12, 44, 6, 9, 28, 10]
    titre(ws, "Ancienne version — poids estimés sur 2023-2026 (in-sample)",
          "ATTENTION : ces poids utilisent les rendements de 2026, qui sert de période de test. "
          "Ils sont conservés uniquement pour audit du fichier d'origine et ne doivent pas servir "
          "à une évaluation hors échantillon.", largeurs)

    ws.merge_cells("A3:F3")
    c = ws["A3"]
    c.value = ("À ne pas utiliser pour le test : les poids ci-dessous contiennent l'information de 2026 "
               "(fuite d'information). Les feuilles « 75 titres » et « 57 liquides » donnent la version "
               "corrigée, estimée sur 2023-2025.")
    c.font = Font(name="Calibri", size=10, bold=True, color="9C3B00")
    c.fill = PatternFill("solid", fgColor="FCE4D6")
    c.alignment = Alignment(vertical="center", wrap_text=True)
    c.border = BORDURE
    ws.row_dimensions[3].height = 32

    entete(ws, 5, colonnes)
    r = 6
    precedent = None
    alterne = False
    for ligne in lignes:
        if ligne["Portefeuille"] != precedent:
            if precedent is not None:
                alterne = not alterne
            precedent = ligne["Portefeuille"]
        for j, val in enumerate([ligne["Univers"], ligne["Portefeuille"], ligne["Rang"],
                                 ligne["Ticker"], ligne["Société"], ligne["Poids"]], start=1):
            c = ws.cell(r, j, val)
            c.border = BORDURE
            c.font = Font(name="Calibri", size=10, bold=(j == 2 and ligne["Rang"] == 1))
            c.alignment = Alignment(horizontal="left" if j in (1, 2, 5) else "center",
                                    vertical="center")
            if j == 6:
                c.number_format = "0.000%"
            if alterne:
                c.fill = PatternFill("solid", fgColor=FOND_ALT)
        r += 1

    ws.freeze_panes = "A6"
    ws.auto_filter.ref = f"A5:F{r - 1}"
    return ws


# ------------------------------------------------------------------ programme
def main():
    (R, Rtr, Rte, Mtr, ech, cap, t, univ75, univ57,
     univers, secteurs) = charger_contexte()

    lignes_par_univ = {}
    poids_par_univ = []
    for univ, tickers in [("75 titres", univ75), ("57 liquides", univ57)]:
        lignes, poids, info = construire_lignes_poids(
            Rtr, Mtr, ech, cap, univ, tickers, univers, secteurs
        )
        lignes_par_univ[univ] = lignes
        poids_par_univ.append((univ, poids, info))
        print(f"{univ} : {len(lignes)} lignes de poids, "
              f"{len({l['Portefeuille'] for l in lignes})} portefeuilles")

    synthese = construire_synthese(Rtr, Rte, t, poids_par_univ)
    in_sample = construire_in_sample(R, univ75, univ57, univers)

    wb = Workbook()
    feuille_lecture(wb, synthese)
    feuille_synthese(wb, synthese)
    feuille_poids(wb, "75 titres", "Portefeuilles — 75 titres",
                  "Poids estimés sur 2023-2025 · classés par poids décroissant · "
                  "somme = 100 % pour chaque portefeuille.", lignes_par_univ["75 titres"])
    feuille_poids(wb, "57 liquides", "Portefeuilles — 57 titres liquides",
                  "Poids estimés sur 2023-2025 · classés par poids décroissant · "
                  "somme = 100 % pour chaque portefeuille.", lignes_par_univ["57 liquides"])
    feuille_mc(wb)
    feuille_in_sample(wb, in_sample)

    wb.properties.creator = "Projet BVMT — ESPRIT 5INFINI"
    wb.properties.title = "Markowitz 2023-2026 — portefeuilles construits"
    wb.properties.description = (
        "Poids estimés sur 2023-2025, évalués sur 2026. Portefeuilles Markowitz, top-N, "
        "clusters, médoïdes, HRP et 1/N. Feuille in-sample conservée pour audit."
    )
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    wb.save(SORTIE)
    print("Écrit", SORTIE, "avec", len(wb.sheetnames), "feuilles")


if __name__ == "__main__":
    main()
