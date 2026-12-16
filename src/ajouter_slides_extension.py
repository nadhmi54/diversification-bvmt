"""Ajoute les slides des sections 18 à 21 du rapport (Markowitz classique,
clustering k=2, combinaison et Extension A), la synthèse IS/OOS et la robustesse.

Le script part de la version v3 archivée (reports/archives/Presentation_BVMT_v3.pptx),
clone le style des slides
existantes, insère dix slides avant la conclusion (Markowitz 500 tirages et optimum exact,
clustering k=2, combinaison, Extension A et Prompts 3-5), retire les deux slides
« Markowitz avec un nombre limité de titres » et écrit
reports/Presentation_BVMT_v5.pptx.
"""
from __future__ import annotations

import copy
from pathlib import Path

import pandas as pd
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_THEME_COLOR
from pptx.enum.shapes import MSO_SHAPE, MSO_SHAPE_TYPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

RACINE = Path(__file__).resolve().parent.parent
ENTREE = RACINE / "reports" / "archives" / "Presentation_BVMT_v3.pptx"
SORTIE = RACINE / "reports" / "Presentation_BVMT_v5.pptx"

NAVY = RGBColor(0x1F, 0x3A, 0x5F)
ORANGE = RGBColor(0xE0, 0x7A, 0x1F)
DARK = RGBColor(0x1B, 0x24, 0x30)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GREY = RGBColor(0x5A, 0x6B, 0x7F)
# Libellé des pastilles inactives : plus clair que le gris moyen de la v3,
# pour rester lisible sur le bleu nuit du bandeau.
INK_INACTIVE = RGBColor(0xC9, 0xD3, 0xE0)

# Plan en sept étapes, avec la plage de diapositives de chacune. Le titre (1),
# la diapositive d'équipe (2) et la conclusion (31) n'ont pas d'étape active.
ETAPES = [
    "Article",
    "Nos données",
    "Paramètres",
    "Markowitz",
    "Segmentation et anomalies",
    "Portefeuilles",
    "Extension A",
]
SECTIONS = [
    (3, 9, 0),    # ce que fait l'article
    (10, 12, 1),  # notre objectif, nos données, ce que nous écartons
    (13, 13, 2),  # nos paramètres
    (14, 14, 3),  # Markowitz sur nos données
    (15, 20, 4),  # segmentation, anomalies, robustesse
    (21, 23, 5),  # Markowitz de référence et clustering k=2
    (24, 30, 6),  # Extension A et contrôles
]


def clone_slide(prs: Presentation, src):
    """Clone une slide (sans image, pour éviter les relations cassées)."""
    new = prs.slides.add_slide(src.slide_layout)
    for sh in list(new.shapes):
        sh._element.getparent().remove(sh._element)
    for sh in src.shapes:
        if sh.shape_type == MSO_SHAPE_TYPE.PICTURE:
            continue
        new.shapes._spTree.append(copy.deepcopy(sh._element))
    return new


def shape_by_name(slide, name):
    for sh in slide.shapes:
        if sh.name == name:
            return sh
    raise KeyError(f"{name} absent de la slide")


def set_text(shape, texte: str):
    """Remplace le texte en conservant la mise en forme du premier run."""
    p = shape.text_frame.paragraphs[0]
    runs = list(p.runs)
    if runs:
        runs[0].text = texte
        for r in runs[1:]:
            r._r.getparent().remove(r._r)
    else:
        p.add_run().text = texte


def set_body(shape, blocs):
    """blocs = [(texte, gras, taille, couleur), ...] ; vide = saut de ligne."""
    tf = shape.text_frame
    tf.clear()
    tf.word_wrap = True
    for i, (texte, gras, taille, couleur) in enumerate(blocs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(5)
        p.line_spacing = 1.0
        r = p.add_run()
        r.text = texte
        r.font.bold = gras
        r.font.size = Pt(taille)
        r.font.color.rgb = couleur


def add_table(slide, donnees, left, top, width, height, largeurs, col_orange=(), font_body=12):
    nlig, ncol = len(donnees), len(donnees[0])
    shape = slide.shapes.add_table(nlig, ncol, Inches(left), Inches(top), Inches(width), Inches(height))
    table = shape.table
    table.first_row = True
    table.horz_banding = False
    for i, w in enumerate(largeurs):
        table.columns[i].width = Inches(w)
    for r, ligne in enumerate(donnees):
        table.rows[r].height = Inches(height / nlig)
        for c, valeur in enumerate(ligne):
            cell = table.cell(r, c)
            cell.margin_left = Inches(0.06)
            cell.margin_right = Inches(0.06)
            cell.margin_top = Inches(0.02)
            cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = NAVY if r == 0 else WHITE
            tf = cell.text_frame
            tf.clear()
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if c == 0 else PP_ALIGN.CENTER
            run = p.add_run()
            run.text = str(valeur)
            run.font.size = Pt(max(10, font_body - 1) if r == 0 else font_body)
            run.font.bold = r == 0 or c in col_orange
            run.font.color.rgb = WHITE if r == 0 else (ORANGE if c in col_orange else DARK)
    return shape


def nouvelle_slide(prs, modele, titre, sous_titre, note):
    s = clone_slide(prs, modele)
    for sh in list(s.shapes):
        if sh.has_table:
            sh._element.getparent().remove(sh._element)
    set_text(shape_by_name(s, "Text 0"), titre)
    set_text(shape_by_name(s, "TextBox 25"), sous_titre)
    set_text(shape_by_name(s, "TextBox 860"), note)
    set_text(shape_by_name(s, "Text_etape6"), "Extension A")
    return s


def _fmt_fr(x: float, dec: int = 2) -> str:
    return f"{x:.{dec}f}".replace(".", ",").replace("-", "−")


def main():
    prs = Presentation(ENTREE)
    # Les slides 21 et 22 de la v3 (« Markowitz : combien de titres garder ? »
    # et « Markowitz : résultats hors échantillon ») sont retirées : elles
    # correspondent à la section « nombre limité de titres » supprimée du rapport.
    base = [s for i, s in enumerate(prs.slides) if i not in (20, 21)]
    modele_texte = prs.slides[21]  # slide 22 : titre + texte + tableau
    modele_image = prs.slides[20]  # slide 21 : titre + texte + image
    nouvelles = []

    # ---------------------------------------------------------------- 1. protocole
    s1 = nouvelle_slide(
        prs, modele_texte,
        "Extension A : un titre par cluster, vraiment ?",
        "Apprentissage 2023-2025 · test 2026 · tous les choix sont faits sur l'apprentissage",
        "Un médoïde n'est pas le meilleur titre : c'est le plus central. Le portefeuille de clusters est une contrainte, pas une optimisation.",
    )
    body = shape_by_name(s1, "TextBox 27")
    body.left, body.top, body.width, body.height = Inches(0.6), Inches(2.02), Inches(6.3), Inches(3.05)
    set_body(body, [
        ("Le protocole", True, 13, NAVY),
        ("5 features recalculées sur 2023-2025", False, 11.5, DARK),
        ("Standardisation puis k-means, k = 3", False, 11.5, DARK),
        ("Un médoïde par cluster = titre le plus proche du centre", False, 11.5, DARK),
        ("Trois portefeuilles sur les mêmes médoïdes", False, 11.5, DARK),
        ("", False, 5, DARK),
        ("La comparaison équitable", True, 13, NAVY),
        ("Mêmes titres, poids différents : EW, Markowitz, variance minimale.", False, 11.5, DARK),
        ("Références : Markowitz complet, 1/N, HRP, Top-3 liquidité.", False, 11.5, DARK),
    ])
    droite = s1.shapes.add_textbox(Inches(7.2), Inches(2.02), Inches(5.5), Inches(3.05))
    set_body(droite, [
        ("75 titres — 44 / 30 / 1", True, 13, NAVY),
        ("UMED · SIPHA · PLTU", True, 12.5, ORANGE),
        ("PLTU : 98 % de rendements nuls, 4 % de séances échangées.", False, 11.5, DARK),
        ("", False, 5, DARK),
        ("57 liquides — 24 / 22 / 11", True, 13, NAVY),
        ("ICF · SOTUV · MNP", True, 12.5, ORANGE),
        ("Aucun singleton : le portefeuille reste diversifié.", False, 11.5, DARK),
        ("", False, 5, DARK),
        ("HRP", True, 13, NAVY),
        ("Alternative hiérarchique, sans rendement espéré ni inversion de matrice.", False, 11.5, DARK),
    ])
    nouvelles.append(s1)

    # ---------------------------------------------------------------- 2. résultats
    s2 = nouvelle_slide(
        prs, modele_texte,
        "Extension A : le portefeuille de clusters sous-performe",
        "Sharpe et Sortino hors échantillon (2026) · poids fixés sur 2023-2025",
        "Le problème vient du nombre de titres et du choix des médoïdes, pas de Markowitz. Sur 57 liquides, Markowitz sur 3 titres se concentre sur SOTUV et fait moins bien que l'équipondération.",
    )
    body = shape_by_name(s2, "TextBox 27")
    body.left, body.top, body.width, body.height = Inches(7.85), Inches(2.02), Inches(4.85), Inches(3.0)
    set_body(body, [
        ("75 titres", True, 13, NAVY),
        ("PLTU singleton → EW −0,66 ; Markowitz sur 3 médoïdes = 100 % UMED → −0,52.", False, 11.5, DARK),
        ("", False, 5, DARK),
        ("57 liquides", True, 13, NAVY),
        ("EW 3,28 ; Markowitz sur 3 médoïdes = 100 % SOTUV → 1,82 ; l'univers complet fait 3,77 et 1/N 3,54.", False, 11.5, DARK),
        ("", False, 5, DARK),
        ("Comparaison équitable", True, 13, NAVY),
        ("À titres identiques, Markowitz dégrade (3,28 → 1,82) ; à méthode identique, les 3 médoïdes coûtent 0,49 point (3,28 vs 3,77).", False, 11.5, DARK),
    ])
    add_table(
        s2,
        [
            ["Portefeuille", "Sharpe 75", "Sharpe 57", "Sortino 75", "Sortino 57"],
            ["Clusters EW", "−0,66", "3,28", "−0,92", "5,79"],
            ["Clusters Markowitz", "−0,52", "1,82", "−0,70", "3,32"],
            ["Markowitz complet", "3,83", "3,77", "6,49", "6,18"],
            ["1/N", "3,82", "3,54", "6,17", "5,61"],
            ["HRP", "3,46", "3,56", "5,64", "5,72"],
            ["Tunindex", "2,64", "2,64", "4,14", "4,14"],
        ],
        left=0.6, top=2.02, width=7.0, height=2.95,
        largeurs=[2.35, 1.15, 1.15, 1.18, 1.17],
        col_orange=(4,),
    )
    nouvelles.append(s2)

    # ---------------------------------------------------------------- 3. secteurs
    s3 = nouvelle_slide(
        prs, modele_image,
        "Les clusters ne sont pas des secteurs",
        "Classification BVMT (ICB) · train 2023-2025 · 75 titres et 57 liquides",
        "Les clusters séparent la liquidité et le bêta, pas les secteurs. Pour une diversification sectorielle, contraindre le clustering par secteur.",
    )
    note = shape_by_name(s3, "note_box2")
    note.top = Inches(4.78)
    txt_note = shape_by_name(s3, "TextBox 860")
    txt_note.top = Inches(4.85)
    txt_note.width = Inches(11.88)
    s3.shapes.add_picture(str(RACINE / "reports" / "extension_a" / "secteurs_clusters.png"),
                          Inches(0.6), Inches(1.98), width=Inches(7.1))
    body = shape_by_name(s3, "TextBox 27")
    body.left, body.top, body.width, body.height = Inches(8.0), Inches(2.0), Inches(4.7), Inches(2.7)
    set_body(body, [
        ("75 titres", True, 12.5, NAVY),
        ("Cluster 1 : 50 % financier, 23 % consommation, 20 % industries.", False, 10.5, DARK),
        ("Cluster 2 : 37 % consommation, 33 % industries, 20 % financier.", False, 10.5, DARK),
        ("Cluster 3 : PLTU seul.", False, 10.5, DARK),
        ("", False, 4, DARK),
        ("57 liquides", True, 12.5, NAVY),
        ("Cluster 1 : 46 % financier. Cluster 2 : consommation et finance (36 % chacun). Cluster 3 : consommation et industries (36 % chacun).", False, 10.5, DARK),
        ("", False, 4, DARK),
        ("Indépendance cluster × secteur", True, 12.5, NAVY),
        ("V de Cramér = 0,24 ; p = 0,40 (75) et p = 0,60 (57).", False, 10.5, DARK),
    ])
    nouvelles.append(s3)

    # ---------------------------------------------------------------- 4. anomalies
    s4 = nouvelle_slide(
        prs, modele_texte,
        "SOTET et AB : deux anomalies liquides",
        "Comptes 2025 et performance 2026 · prix ajustés · sources CMF et sociétés",
        "Les deux titres entrent dans Markowitz complet (AB 9,4 %, SOTET 1,6 % sur 75) : sélection faite sans information 2026.",
    )
    body = shape_by_name(s4, "TextBox 27")
    body.left, body.top, body.width, body.height = Inches(7.25), Inches(2.02), Inches(5.45), Inches(3.0)
    set_body(body, [
        ("SOTETEL", True, 13, NAVY),
        ("CA 2025 76,3 MD (+7,8 %) ; RN 4,66 MD (+13,4 %). T1 2026 : EBITDA +118,7 %. Mais cours +358 % et PER 5,1 → 23,2 : revalorisation + momentum.", False, 10.8, DARK),
        ("", False, 4, DARK),
        ("Amen Bank", True, 13, NAVY),
        ("RN consolidé 2025 264,8 MD (+8,7 %) ; BPA 7,584 DT. Cours +93,5 %, PER 6,3 → 12,1, P/B 1,75. 2e titre le plus liquide.", False, 10.8, DARK),
        ("", False, 4, DARK),
        ("Lecture", True, 13, NAVY),
        ("Fondamentaux réels, mais une seule trajectoire 2026 ne fait pas une règle.", False, 10.8, DARK),
    ])
    add_table(
        s4,
        [
            ["Titre", "2024", "2025", "2026 YTD", "PER 2026", "P/B 2026"],
            ["SOTET", "+110,3 %", "−18,3 %", "+357,8 %", "23,2", "3,1"],
            ["AB", "+38,2 %", "+47,2 %", "+93,5 %", "12,1", "1,8"],
        ],
        left=0.6, top=2.05, width=6.35, height=1.75,
        largeurs=[0.95, 1.15, 1.05, 1.25, 0.95, 1.0],
        col_orange=(3, 4),
    )
    cumul = s4.shapes.add_textbox(Inches(0.6), Inches(4.0), Inches(6.35), Inches(0.7))
    set_body(cumul, [
        ("Cumul 2023-2026 : SOTET +860 %, AB +510 %", True, 12, ORANGE),
        ("2023 : +22,0 % / +55,0 %", False, 11, DARK),
    ])
    nouvelles.append(s4)

    # ---------------------------------------------------------------- 5. synthèse IS/OOS (poids statiques)
    synth = pd.read_csv(RACINE / "reports" / "comparaison_markowitz_clusters" / "synthese_IS_OOS.csv")
    g75 = synth[synth.Univers == "75 titres"].set_index("Strategie")
    g57 = synth[synth.Univers == "57 liquides"].set_index("Strategie")
    strategies = [
        ("Markowitz Sharpe (univers complet)", "Markowitz Sharpe (complet)"),
        ("Markowitz Sharpe (3 médoïdes)", "Markowitz (3 médoïdes)"),
        ("Clusters k=3 (médoïdes EW)", "Clusters k=3 (médoïdes EW)"),
        ("1/N (univers complet)", "1/N (univers complet)"),
        ("HRP (univers complet)", "HRP (univers complet)"),
        ("Tunindex", "Tunindex"),
    ]
    lignes_s5 = [["Stratégie", "IS 75", "OOS 75", "IS 57", "OOS 57"]]
    for cle, lib in strategies:
        r75, r57 = g75.loc[cle], g57.loc[cle]
        lignes_s5.append([
            lib,
            _fmt_fr(r75.sharpe_IS), _fmt_fr(r75.sharpe_OOS),
            _fmt_fr(r57.sharpe_IS), _fmt_fr(r57.sharpe_OOS),
        ])

    s5 = nouvelle_slide(
        prs, modele_texte,
        "Synthèse IS/OOS : poids statiques (sans rééquilibrage)",
        "Sharpe IS (2023-2025) et OOS (2026) · portefeuilles buy-and-hold (turnover nul par construction)",
        "Sur 75 titres, 1/N (4,04 OOS) devance Markowitz complet (3,89) ; sur 209 séances très haussières (Tunindex +39,6 %), les écarts restent faibles.",
    )
    add_table(
        s5, lignes_s5,
        left=0.6, top=2.02, width=7.1, height=2.98,
        largeurs=[3.1, 1.0, 1.0, 1.0, 1.0],
        col_orange=(2, 4),
        font_body=10.5,
    )
    body = shape_by_name(s5, "TextBox 27")
    body.left, body.top, body.width, body.height = Inches(7.95), Inches(2.02), Inches(4.75), Inches(3.0)
    set_body(body, [
        ("Deux conventions cohérentes", True, 12.5, NAVY),
        ("Poids statiques (ici) et rééquilibrage quotidien (slide des trajectoires) donnent exactement le même classement.", False, 10.8, DARK),
        ("", False, 4, DARK),
        ("Dégradation IS → OOS", True, 12.5, NAVY),
        (f"Markowitz complet recule ({_fmt_fr(g75.loc['Markowitz Sharpe (univers complet)', 'sharpe_IS'])} → {_fmt_fr(g75.loc['Markowitz Sharpe (univers complet)', 'sharpe_OOS'])} sur 75) ; 1/N ({_fmt_fr(g75.loc['1/N (univers complet)', 'sharpe_IS'])} → {_fmt_fr(g75.loc['1/N (univers complet)', 'sharpe_OOS'])}) et Clusters 57 ({_fmt_fr(g57.loc['Clusters k=3 (médoïdes EW)', 'sharpe_IS'])} → {_fmt_fr(g57.loc['Clusters k=3 (médoïdes EW)', 'sharpe_OOS'])}) montent.", False, 10.8, DARK),
        ("", False, 4, DARK),
        ("Verdict", True, 12.5, NAVY),
        ("Le clustering ne bat ni Markowitz complet ni 1/N.", False, 10.8, DARK),
    ])
    nouvelles.append(s5)

    # ---------------------------------------------------------------- 6. trajectoires OOS (poids statiques)
    s6 = nouvelle_slide(
        prs, modele_image,
        "Trajectoires hors échantillon (2026, poids statiques)",
        "Valeur cumulée d'un dinar investi le 02/01/2026 · apprentissage 2023-2025 · aucun rééquilibrage",
        "Sur 57 liquides, l'équipondération des 3 médoïdes (3,09) bat Markowitz (1,82) : 100 % SOTUV coûte −24,5 % de drawdown.",
    )
    note6 = shape_by_name(s6, "note_box2")
    note6.top = Inches(4.92)
    note6.height = Inches(0.58)
    txt6_note = shape_by_name(s6, "TextBox 860")
    txt6_note.top = Inches(5.00)
    txt6_note.width = Inches(11.88)
    s6.shapes.add_picture(str(RACINE / "reports" / "comparaison_markowitz_clusters" / "valeur_OOS_2026.png"),
                          Inches(0.6), Inches(1.98), width=Inches(7.8))
    body = shape_by_name(s6, "TextBox 27")
    body.left, body.top, body.width, body.height = Inches(8.6), Inches(1.98), Inches(4.1), Inches(2.85)
    set_body(body, [
        ("75 titres", True, 12.5, NAVY),
        ("Markowitz (+49,8 % ann.) devance le Tunindex (+39,6 %) ; 1/N (+37,3 %) finit juste derrière en rendement mais garde le meilleur Sharpe (4,04) ; Clusters EW (−3,3 %, DD −17,6 %) décroche à cause de PLTU.", False, 10.5, DARK),
        ("", False, 4, DARK),
        ("57 liquides", True, 12.5, NAVY),
        ("Clusters EW (+70,9 %, DD −12,3 %) profite de SOTUV, mais avec une volatilité double de 1/N (20,8 % vs 9,1 %).", False, 10.5, DARK),
        ("", False, 4, DARK),
        ("Drawdowns max", True, 12.5, NAVY),
        ("1/N (−10,7 % / −11,2 %) et HRP (−7,4 % / −10,9 %) restent les plus stables.", False, 10.5, DARK),
    ])
    nouvelles.append(s6)

    # ---------------------------------------------------------------- 7. contrôles anti-look-ahead et robustesse
    s7 = nouvelle_slide(
        prs, modele_texte,
        "Contrôles anti-look-ahead et robustesse",
        "7 vérifications sur 2023-2025 / 2026 · source : controles_robustesse.csv",
        "Aucune alerte ne remet en cause la conclusion : un portefeuille de trois médoïdes ne remplace ni Markowitz ni 1/N.",
    )
    body = shape_by_name(s7, "TextBox 27")
    body.left, body.top, body.width, body.height = Inches(0.6), Inches(2.02), Inches(5.95), Inches(3.05)
    set_body(body, [
        ("Contrôles validés (OK)", True, 13, NAVY),
        ("Anti-look-ahead : 2026 remplacé par du bruit → clusters, médoïdes, N et poids inchangés.", False, 11.2, DARK),
        ("", False, 4, DARK),
        ("Univers liquide train-only : 57/57 titres identiques ; médoïdes et Sharpe OOS (3,09) inchangés.", False, 11.2, DARK),
        ("", False, 4, DARK),
        ("Sensibilité à PLTU : sans PLTU, Clusters EW remonte à 0,90 (vs 3,89 Markowitz et 4,05 1/N).", False, 11.2, DARK),
        ("", False, 4, DARK),
        ("Variante 1/3 par cluster : réparti sur tous les membres → 3,53 (75 et 57) : la règle « 1 titre/cluster » est le point faible.", False, 11.2, DARK),
    ])
    droite7 = s7.shapes.add_textbox(Inches(6.8), Inches(2.02), Inches(5.9), Inches(3.05))
    set_body(droite7, [
        ("Alertes et limites", True, 13, ORANGE),
        ("Bootstrap Sharpe OOS (1 000 tirages, 209 séances) : intervalles larges (largeur médiane 4,36) → écarts non significatifs.", False, 11.2, DARK),
        ("", False, 4, DARK),
        ("Biais du survivant : 10 sociétés radiées exclues (75 cotées au 03/11/2026) → rendements probables surestimés.", False, 11.2, DARK),
        ("", False, 4, DARK),
        ("Taux sans risque : le classement OOS change entre r_f = ln(1,07) et r_f = 0.", False, 11.2, DARK),
        ("", False, 4, DARK),
        ("Autres : 1 seul régime haussier (209 séances), frais absents, sélection gloutonne/aléatoire heuristique (optimum = MIQP).", False, 11.2, DARK),
    ])
    nouvelles.append(s7)


    # ---------------------------------------------------------------- 9. Markowitz : référence (section 18)
    s_mc = nouvelle_slide(
        prs, modele_texte,
        "Markowitz : la référence",
        "74 titres · 57 liquides · 500 tirages (test 2026) · optimum exact 2023-2026",
        "La moyenne des 500 Sharpe OOS mesure la performance typique quand le choix des titres varie ; l'optimum exact reste le repère de la combinaison.",
    )
    set_text(shape_by_name(s_mc, "Text_etape6"), "Portefeuilles")
    add_table(
        s_mc,
        [
            ["Univers", "Objectif", "N", "Sharpe OOS moyen", "Portefeuille complet", "Écart-type"],
            ["74 titres", "Sharpe max.", "35", "3,29", "3,83", "0,65"],
            ["", "Variance min.", "66", "3,73", "3,78", "0,27"],
            ["57 liquides", "Sharpe max.", "32", "3,36", "3,77", "0,61"],
            ["", "Variance min.", "54", "3,72", "3,75", "0,15"],
        ],
        left=0.6, top=2.1, width=6.55, height=2.1,
        largeurs=[1.2, 1.15, 0.45, 1.3, 1.45, 0.85],
        col_orange=(3,),
        font_body=10.5,
    )
    callout = s_mc.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(4.35), Inches(6.55), Inches(0.66)
    )
    callout.fill.solid()
    callout.fill.fore_color.rgb = RGBColor(0xF6, 0xF2, 0xEB)
    callout.line.color.rgb = ORANGE
    callout.line.width = Pt(1.25)
    callout.shadow.inherit = False
    tf = callout.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.12)
    tf.margin_right = Inches(0.12)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    r = p.add_run()
    r.text = "Optimum exact (2023-2026) : "
    r.font.bold = True
    r.font.size = Pt(10.5)
    r.font.color.rgb = ORANGE
    r = p.add_run()
    r.text = "74 titres : 4,93 / 1,33 ; 57 liquides : 4,52 / 1,96."
    r.font.size = Pt(10.5)
    r.font.color.rgb = DARK
    body = shape_by_name(s_mc, "TextBox 27")
    body.left, body.top, body.width, body.height = Inches(7.35), Inches(2.02), Inches(5.35), Inches(3.05)
    set_body(body, [
        ("Pourquoi 500 tirages ?", True, 12.5, NAVY),
        ("Le portefeuille exact n'est qu'un seul découpage de l'univers. On répète l'optimisation sur 500 sous-univers de même taille que le portefeuille complet.", False, 10.8, DARK),
        ("", False, 4, DARK),
        ("Lecture", True, 12.5, NAVY),
        ("La moyenne reste sous l'optimum exact pour le Sharpe maximal (3,29 contre 4,93), mais la variance minimale est stable (3,73 contre 3,78 en OOS).", False, 10.8, DARK),
        ("", False, 4, DARK),
        ("Poids moyens", True, 12.5, NAVY),
        ("En moyennant les 500 allocations, le Sharpe remonte à 3,73 / 3,85 / 3,64 / 3,75.", False, 10.8, DARK),
    ])
    nouvelles.append(s_mc)

    # ---------------------------------------------------------------- 10. Clustering k=2 (section 19)
    s_clust = nouvelle_slide(
        prs, modele_texte,
        "Clustering k=2 : deux groupes plutôt que trois",
        "74 titres · 57 liquides · k-means++, 50 départs, graine 42",
        "Le clustering n'est pas un portefeuille : il définit deux sous-univers dans lesquels Markowitz sélectionnera.",
    )
    set_text(shape_by_name(s_clust, "Text_etape6"), "Portefeuilles")
    add_table(
        s_clust,
        [
            ["Univers", "Cluster", "n", "Médoïde", "Rdt méd.", "Vol. méd.", "Bêta", "Séances"],
            ["74 titres", "1", "41", "PGH", "25,7 %", "22,3 %", "0,62", "96 %"],
            ["", "2", "33", "SIPHA", "2,6 %", "29,7 %", "0,14", "69 %"],
            ["57 liquides", "1", "34", "PGH", "26,6 %", "22,3 %", "0,64", "98 %"],
            ["", "2", "23", "SIAME", "3,0 %", "29,7 %", "0,32", "87 %"],
        ],
        left=0.6, top=2.15, width=6.55, height=2.35,
        largeurs=[1.2, 0.7, 0.45, 0.8, 0.9, 0.9, 0.6, 0.85],
        col_orange=(3,),
        font_body=10.5,
    )
    body = shape_by_name(s_clust, "TextBox 27")
    body.left, body.top, body.width, body.height = Inches(7.35), Inches(2.02), Inches(5.35), Inches(3.05)
    set_body(body, [
        ("Pourquoi k=2 ?", True, 12.5, NAVY),
        ("Avec k=3, le troisième cluster ne contient qu'un seul titre, très peu échangé : un portefeuille « un titre par cluster » serait forcé de le détenir.", False, 10.8, DARK),
        ("", False, 4, DARK),
        ("Deux groupes lisibles", True, 12.5, NAVY),
        ("Silhouette 0,36. Groupe 1 : liquide, rentable, lié au marché. Groupe 2 : plus volatil, moins rentable, moins échangé.", False, 10.8, DARK),
        ("", False, 4, DARK),
        ("Rôle", True, 12.5, NAVY),
        ("Le clustering sert à définir deux sous-univers ; Markowitz fera la sélection finale.", False, 10.8, DARK),
    ])
    nouvelles.append(s_clust)

    # ---------------------------------------------------------------- 11. combinaison k=2 : deux tests
    s9 = nouvelle_slide(
        prs, modele_texte,
        "Markowitz + clustering k=2 : deux tests, même conclusion",
        "Top 15 par cluster et 500 tirages équilibrés · 2023-2026, en échantillon",
        "Aucune des deux variantes ne bat Markowitz exact (4,93) : le clustering réduit l'univers et surpondère le petit groupe.",
    )
    set_text(shape_by_name(s9, "Text_etape6"), "Portefeuilles")
    add_table(
        s9,
        [
            ["Top 15 par cluster", "Markowitz", "Top 15", "Écart"],
            ["Sharpe — 74 titres", "4,93", "4,74", "−0,18"],
            ["Sharpe — 57 liquides", "4,52", "4,40", "−0,12"],
            ["Variance min. — 74", "1,33", "0,29", "−1,05"],
            ["Variance min. — 57", "1,96", "1,42", "−0,54"],
        ],
        left=0.6, top=2.2, width=5.35, height=2.15,
        largeurs=[2.2, 1.2, 1.05, 0.9],
        col_orange=(3,),
        font_body=10.5,
    )
    add_table(
        s9,
        [
            ["500 tirages de 30 titres", "Aléatoire", "Équilibré", "p"],
            ["74 titres — Sharpe max.", "3,55", "3,48", "0,004"],
            ["74 titres — variance min.", "1,22", "1,12", "0,005"],
            ["57 liquides — Sharpe max.", "3,69", "3,55", "< 0,001"],
            ["57 liquides — variance min.", "1,86", "1,59", "< 0,001"],
        ],
        left=6.25, top=2.2, width=6.4, height=2.15,
        largeurs=[2.8, 1.25, 1.2, 0.9],
        col_orange=(2,),
        font_body=10.5,
    )
    note_g = s9.shapes.add_textbox(Inches(0.6), Inches(4.45), Inches(5.35), Inches(0.6))
    set_body(note_g, [
        ("Plus de rendement (39,5 % contre 37,0 %),", False, 10.2, DARK),
        ("mais aussi plus de volatilité (6,9 % contre 6,1 %).", False, 10.2, DARK),
    ])
    body = shape_by_name(s9, "TextBox 27")
    body._element.getparent().remove(body._element)
    note_d = s9.shapes.add_textbox(Inches(6.25), Inches(4.45), Inches(6.4), Inches(0.6))
    set_body(note_d, [
        ("Le tirage équilibré perd dans les quatre cas ; p = 0,004 pour le Sharpe sur 74 titres.", False, 10.2, DARK),
    ])
    nouvelles.append(s9)

    # ---------------------------------------------------------------- ordre des slides
    # Ordre voulu : Markowitz classique, clustering k=2, combinaison, puis
    # Extension A (protocole, résultats), secteurs, anomalies, synthèse,
    # trajectoires, robustesse, conclusion.
    ordre = (base[:20]
             + [s_mc, s_clust, s9, s1, s2, s3, s4, s5, s6, s7, base[20]])
    xml_slides = prs.slides._sldIdLst
    elements = list(xml_slides)
    par_id = {el.id: el for el in elements}
    # Lire les identifiants AVANT de vider la liste : slide_id passe par sldIdLst.
    ordre_el = [par_id[slide.slide_id] for slide in ordre]
    for el in elements:
        xml_slides.remove(el)
    for el in ordre_el:
        xml_slides.append(el)

    # ---------------------------------------------------------------- plan en haut
    # La v3 comptait six étapes, la dernière étant « Robustesse 5F ». Le nouveau
    # découpage en compte sept : les cinq premières, puis « Portefeuilles »
    # (sections 18-20) et « Extension A » (section 21). Les diapositives de
    # contenu reçoivent donc une septième pastille, et les largeurs sont
    # recalculées pour que les libellés longs ne débordent plus.
    # Chaque diapositive allume la pastille de sa section (cf. SECTIONS) : le
    # bandeau sert ainsi de repère de progression, et plus seulement sur les
    # diapositives 21-30.
    largeurs = [1.46, 1.54, 1.58, 1.62, 2.50, 1.62, 1.49]
    gauches, x = [], 0.60
    for w in largeurs:
        gauches.append(round(x, 3))
        x += w + 0.04
    noms_texte = ["Text 1", "Text 3", "Text 5", "Text 7", "Text 9", "Text_etape6"]

    for idx, slide in enumerate(prs.slides, 1):
        if idx == 1:
            # Diapositive de titre : sept cartes au lieu de cinq, pour refléter
            # le nouveau plan (les étapes 6 et 7 n'étaient qu'un texte en coin).
            noms_cartes = ["Shape 3", "Shape 5", "Shape 7", "Shape 9", "Shape 11"]
            noms_libelles = ["Text 4", "Text 6", "Text 8", "Text 10", "Text 12"]
            libelles = ["Article", "Nos données", "Paramètres", "Markowitz",
                        "Segmentation et anomalies", "Portefeuilles", "Extension A"]
            largeur_carte, pas = 1.58, 1.64
            for k in range(7):
                gauche = 0.96 + k * pas
                if k < 5:
                    carte = shape_by_name(slide, noms_cartes[k])
                    txt = shape_by_name(slide, noms_libelles[k])
                else:
                    carte = slide.shapes.add_shape(
                        MSO_SHAPE.ROUNDED_RECTANGLE,
                        Inches(gauche), Inches(5.3), Inches(largeur_carte), Inches(0.95),
                    )
                    carte.adjustments[0] = 0.10526
                    carte.shadow.inherit = False
                    carte.fill.solid()
                    carte.fill.fore_color.theme_color = MSO_THEME_COLOR.ACCENT_3
                    carte.line.color.theme_color = MSO_THEME_COLOR.ACCENT_3
                    carte.line.width = Pt(1)
                    txt = slide.shapes.add_textbox(
                        Inches(gauche), Inches(5.3), Inches(largeur_carte), Inches(0.95)
                    )
                    txt.name = f"Text carte {k + 1}"
                carte.left, carte.top = Inches(gauche), Inches(5.3)
                carte.width, carte.height = Inches(largeur_carte), Inches(0.95)
                txt.left, txt.top = Inches(gauche), Inches(5.3)
                txt.width, txt.height = Inches(largeur_carte), Inches(0.95)
                tf = txt.text_frame
                tf.word_wrap = True
                tf.margin_left = tf.margin_right = Inches(0.02)
                tf.margin_top = tf.margin_bottom = Inches(0.02)
                tf.vertical_anchor = MSO_ANCHOR.MIDDLE
                tf.clear()
                p_num = tf.paragraphs[0]
                p_num.alignment = PP_ALIGN.CENTER
                r = p_num.add_run()
                r.text = str(k + 1)
                r.font.size = Pt(18)
                r.font.bold = True
                r.font.color.theme_color = MSO_THEME_COLOR.BACKGROUND_1
                p_lib = tf.add_paragraph()
                p_lib.alignment = PP_ALIGN.CENTER
                r = p_lib.add_run()
                r.text = libelles[k]
                r.font.size = Pt(12)
                r.font.color.theme_color = MSO_THEME_COLOR.BACKGROUND_1
            # Le plan complet est désormais dans les cartes : on retire le
            # libellé résiduel du coin supérieur droit.
            coin = shape_by_name(slide, "Text_etape6")
            coin._element.getparent().remove(coin._element)
            continue
        if idx == len(prs.slides):
            continue  # la conclusion n'a plus de plan

        # Quelques diapositives héritées nomment le libellé de la sixième
        # pastille « Text 11 » (ou autre) au lieu de « Text_etape6 ».
        try:
            shape_by_name(slide, "Text_etape6")
        except KeyError:
            for sh in slide.shapes:
                if (sh.has_text_frame and sh.name not in noms_texte[:5]
                        and 0.15 < sh.top / 914400 < 0.5
                        and sh.text_frame.text.strip().startswith("6.")):
                    sh.name = "Text_etape6"
                    break

        # Étape active : chaque diapositive de contenu allume la pastille de sa
        # section. Le titre, la diapositive d'équipe et la conclusion restent
        # neutres (aucune étape en cours).
        actif = None
        for debut, fin, etape in SECTIONS:
            if debut <= idx <= fin:
                actif = etape
                break

        labels = []
        for k, nom in enumerate(ETAPES):
            if actif is not None and k < actif:
                labels.append("✓ " + nom)  # étape déjà traitée
            else:
                labels.append(nom)

        for k in range(7):
            if k < 6:
                forme = shape_by_name(slide, f"etape{k + 1}")
                try:
                    txt = shape_by_name(slide, noms_texte[k])
                except KeyError:
                    # Quelques diapositives héritées n'ont pas le libellé de la
                    # sixième pastille : on le recrée au même emplacement.
                    txt = slide.shapes.add_textbox(
                        Inches(gauches[k]), Inches(0.25), Inches(largeurs[k]), Inches(0.36)
                    )
                    txt.name = noms_texte[k]
            else:
                forme = slide.shapes.add_shape(
                    MSO_SHAPE.ROUNDED_RECTANGLE,
                    Inches(gauches[k]), Inches(0.25), Inches(largeurs[k]), Inches(0.36),
                )
                forme.adjustments[0] = 0.5
                forme.shadow.inherit = False
                txt = slide.shapes.add_textbox(
                    Inches(gauches[k]), Inches(0.25), Inches(largeurs[k]), Inches(0.36)
                )
                txt.name = "Text_etape7"
            forme.left, forme.top = Inches(gauches[k]), Inches(0.25)
            forme.width, forme.height = Inches(largeurs[k]), Inches(0.36)
            # Pastille active : aplat orange et libellé blanc (le gris sur orange
            # de la v3 devenait illisible) ; les autres restent bleu nuit avec un
            # texte gris clair, plus lisible que le gris moyen d'origine.
            if k == actif:
                fond, encre, gras = ORANGE, WHITE, True
            else:
                fond, encre, gras = NAVY, INK_INACTIVE, False
            forme.fill.solid()
            forme.fill.fore_color.rgb = fond
            forme.line.color.rgb = fond
            forme.line.width = Pt(1)

            txt.left, txt.top = Inches(gauches[k]), Inches(0.25)
            txt.width, txt.height = Inches(largeurs[k]), Inches(0.36)
            tf = txt.text_frame
            tf.word_wrap = True
            tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
            tf.vertical_anchor = MSO_ANCHOR.MIDDLE
            set_text(txt, labels[k])
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER
            for r in p.runs:
                r.font.size = Pt(11)
                r.font.bold = gras
                r.font.color.rgb = encre

    # ---------------------------------------------------------------- équipe
    # Le rapport écrit « Mohamed Youssef Mellouli » : on aligne la diapositive.
    nom_equipe = shape_by_name(prs.slides[1], "Text 18")
    p_nom = nom_equipe.text_frame.paragraphs[0]
    if p_nom.runs:
        p_nom.runs[0].text = "Mohamed Youssef"
        # Le prénom complet est plus long : 15 pt pour garder une marge dans la carte.
        p_nom.runs[0].font.size = Pt(15)

    # ---------------------------------------------------------------- conclusion mise à jour
    derniere = prs.slides[-1]
    # Pas de libellé de navigation en haut à droite : la diapositive de clôture
    # ne doit garder que le titre, les trois messages et le remerciement centré.
    nav = shape_by_name(derniere, "Text_etape6")
    nav._element.getparent().remove(nav._element)
    merci = shape_by_name(derniere, "Text 7")
    merci.left, merci.top = Inches(0.8), Inches(5.85)
    merci.width, merci.height = Inches(11.7), Inches(0.9)
    tf_merci = merci.text_frame
    tf_merci.word_wrap = True
    tf_merci.vertical_anchor = MSO_ANCHOR.MIDDLE
    p_merci = tf_merci.paragraphs[0]
    p_merci.alignment = PP_ALIGN.CENTER
    r_merci = p_merci.runs[0]
    r_merci.text = "Merci pour votre attention"
    # Le modèle d'origine découpe la phrase en deux runs (dont un en italique) :
    # on ne garde que le premier pour un rendu homogène.
    for extra in list(p_merci.runs)[1:]:
        extra._r.getparent().remove(extra._r)
    r_merci.font.size = Pt(30)
    r_merci.font.bold = True
    r_merci.font.italic = False
    r_merci.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    txt6 = shape_by_name(derniere, "Text 6")
    # On ne touche qu'au troisième paragraphe : le style (blanc, 16 pt, aligné
    # à gauche) et le bloc orange restent ceux de la conclusion d'origine.
    ps = txt6.text_frame.paragraphs
    if len(ps) >= 3 and ps[2].runs:
        ps[1].runs[0].text = "Portefeuilles"
        ps[2].runs[0].text = "Le Markowitz exact (4,93) reste devant le clustering k=2 (4,74), mais tombe à 3,29 en moyenne sur 500 sous-univers ; l'Extension A échoue hors échantillon"

    # Corrections de texte héritées de la v3 (slides 1-20), pour rester
    # aligné sur le vocabulaire du rapport.
    corrections = {
        "85 sociétés, moins 10 plus cotées = 75 titres": "85 sociétés, moins 10 radiées = 75 titres",
        "Rendement journalier :  rt = ln(clôturet / référencet)    (log-rendement ajusté des opérations sur titres)":
            "Rendement journalier :  Rt = (Pt − Pt−1) / Pt−1    (rendement simple, équation 6 de l'article)",
    }
    for s in prs.slides:
        for sh in s.shapes:
            if not sh.has_text_frame:
                continue
            for p in sh.text_frame.paragraphs:
                for r in p.runs:
                    for old, new in corrections.items():
                        if old in r.text:
                            r.text = r.text.replace(old, new)

    for i, s in enumerate(prs.slides, 1):
        for sh in s.shapes:
            if sh.name.startswith("Slide Number Placeholder") and sh.has_text_frame:
                # Les slides clonées gardent le numéro statique « 17 » du modèle ;
                # les slides d'origine utilisent un champ qui se met à jour seul.
                if sh.text_frame.text.strip() == "17":
                    tf = sh.text_frame
                    tf.clear()
                    tf.paragraphs[0].add_run().text = str(i)

    # ---------------------------------------------------------------- figures héritées
    # Les slides 19 et 20 de la v3 avaient une image qui ne correspondait plus
    # à leur texte : la 19 (« choix de k avec 5 features ») montrait les scores
    # Isolation Forest et la 20 (« comparaison 7 features vs 5 features »)
    # montrait le choix de k à 5 features. On remet les figures du rapport,
    # ajustées dans la même zone sans déformer les proportions.
    figures_rapport = RACINE / "reports" / "rapport" / "figures"
    images_attendues = {
        "Contrôle de robustesse : résultats (75 titres)": "s4b_choix_k.png",
        "Contrôle de robustesse : résultats (comparaison)": "s4b_clusters_7F_vs_5F.png",
    }
    for s in prs.slides:
        textes = {sh.text_frame.text.strip() for sh in s.shapes if sh.has_text_frame}
        for titre, nom_image in images_attendues.items():
            if titre not in textes:
                continue
            ancienne = next(
                (sh for sh in s.shapes if sh.shape_type == MSO_SHAPE_TYPE.PICTURE), None
            )
            if ancienne is None:
                continue
            gauche, haut = ancienne.left, ancienne.top
            largeur, hauteur = ancienne.width, ancienne.height
            blip = ancienne._element.find(".//" + qn("a:blip"))
            r_id = blip.get(qn("r:embed")) if blip is not None else None
            ancienne._element.getparent().remove(ancienne._element)
            if r_id:
                s.part.drop_rel(r_id)  # retire l'ancienne image du paquet
            chemin_image = figures_rapport / nom_image
            with Image.open(chemin_image) as im:
                px_l, px_h = im.size
            echelle = min(largeur / px_l, hauteur / px_h)
            new_l, new_h = int(px_l * echelle), int(px_h * echelle)
            s.shapes.add_picture(
                str(chemin_image),
                gauche + (largeur - new_l) // 2,
                haut + (hauteur - new_h) // 2,
                new_l,
                new_h,
            )

    # ---------------------------------------------------------------- notes héritées
    # La note de la diapositive de titre datait du plan en six étapes.
    tf_note1 = prs.slides[0].notes_slide.notes_text_frame
    tf_note1.text = tf_note1.text.replace("six étapes", "sept étapes")
    # La note de conclusion promettait encore l'Extension A comme prochaine
    # étape : elle est désormais réalisée et ses chiffres sont dans le rapport.
    prs.slides[-1].notes_slide.notes_text_frame.text = (
        "L'article a une bonne idée mais une preuve incomplète. Sur nos données, "
        "les groupes reflètent la liquidité et la sensibilité au marché, et la plupart "
        "des anomalies sont de l'illiquidité. Hors échantillon, le Markowitz complet "
        "reste devant (3,83 sur 75 titres, 3,77 sur 57 liquides), le 1/N fait presque "
        "aussi bien (3,82 / 3,54), et le portefeuille à un titre par cluster échoue "
        "(Sharpe −0,66 sur 75 titres, 3,28 sur 57 liquides), plombé par le singleton "
        "PLTU et par des médoïdes qui ne sont pas les meilleurs titres. Piste pour "
        "la suite : imposer une taille minimale de cluster ou contraindre le "
        "clustering par secteur."
    )

    prs.save(SORTIE)
    print("Écrit", SORTIE, "avec", len(prs.slides), "slides")


if __name__ == "__main__":
    main()
