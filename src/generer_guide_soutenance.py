# -*- coding: utf-8 -*-
"""Génère le Guide complet de soutenance BVMT (PDF) aligné sur le rapport,
la présentation 31 diapos et le notebook.

Usage : python src/generer_guide_soutenance.py
Sortie : reports/Guide_Complet_Soutenance_BVMT.pdf
"""
from pathlib import Path

import matplotlib
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    HRFlowable,
    KeepTogether,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "reports" / "Guide_Complet_Soutenance_BVMT.pdf"

# ---------------------------------------------------------------- polices
FONT_DIR = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
pdfmetrics.registerFont(TTFont("DejaVu", FONT_DIR / "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DejaVu-Bold", FONT_DIR / "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("DejaVu-Oblique", FONT_DIR / "DejaVuSans-Oblique.ttf"))
pdfmetrics.registerFont(TTFont("DejaVu-BoldOblique", FONT_DIR / "DejaVuSans-BoldOblique.ttf"))
pdfmetrics.registerFont(TTFont("DejaVu-Mono", FONT_DIR / "DejaVuSansMono.ttf"))
pdfmetrics.registerFontFamily(
    "DejaVu",
    normal="DejaVu",
    bold="DejaVu-Bold",
    italic="DejaVu-Oblique",
    boldItalic="DejaVu-BoldOblique",
)

# ---------------------------------------------------------------- couleurs / dimensions
NAVY = colors.HexColor("#1F3A5F")
ORANGE = colors.HexColor("#E07A1F")
LIGHT = colors.HexColor("#EEF2F7")
GRID = colors.HexColor("#C9D3E0")
ALT = colors.HexColor("#F8FAFD")
BLACK = colors.HexColor("#111111")
DARK = colors.HexColor("#222222")
GRAY = colors.HexColor("#4A5568")
WHITE = colors.white

PAGE_W, PAGE_H = A4
MARGE_G, MARGE_D = 56, 56
CONTENT_W = PAGE_W - MARGE_G - MARGE_D  # 483 pt

# ---------------------------------------------------------------- styles
S = {}
S["body"] = ParagraphStyle(
    "Body", fontName="DejaVu", fontSize=8.9, leading=12.1,
    textColor=BLACK, alignment=TA_JUSTIFY, spaceAfter=3.2,
)
S["bullet"] = ParagraphStyle(
    "Bullet", parent=S["body"], leftIndent=15, bulletIndent=3,
    spaceAfter=2.4,
)
S["bullet2"] = ParagraphStyle(
    "Bullet2", parent=S["body"], leftIndent=30, bulletIndent=16,
    spaceAfter=2.0,
)
S["numbered"] = ParagraphStyle(
    "Numbered", parent=S["body"], leftIndent=21, bulletIndent=1,
    spaceAfter=2.6,
)
S["h1"] = ParagraphStyle(
    "H1", fontName="DejaVu-Bold", fontSize=13.0, leading=16.4,
    textColor=NAVY, spaceBefore=12, spaceAfter=4, keepWithNext=1,
)
S["h2"] = ParagraphStyle(
    "H2", fontName="DejaVu-Bold", fontSize=10.5, leading=13.2,
    textColor=NAVY, spaceBefore=7, spaceAfter=2.4, keepWithNext=1,
)
S["refs"] = ParagraphStyle(
    "Refs", fontName="DejaVu", fontSize=8.3, leading=10.8,
    textColor=DARK, spaceAfter=4.5,
)
S["caption"] = ParagraphStyle(
    "Caption", fontName="DejaVu-Bold", fontSize=8.2, leading=10.4,
    textColor=NAVY, spaceBefore=4, spaceAfter=2.5, keepWithNext=1,
)
S["note"] = ParagraphStyle(
    "Note", fontName="DejaVu", fontSize=6.9, leading=8.5,
    textColor=GRAY, spaceBefore=2, spaceAfter=5,
)
S["cell"] = ParagraphStyle(
    "Cell", fontName="DejaVu", fontSize=7.4, leading=8.9,
    textColor=BLACK,
)
S["cell_b"] = ParagraphStyle(
    "CellB", fontName="DejaVu-Bold", fontSize=7.4, leading=8.9,
    textColor=BLACK,
)
S["head"] = ParagraphStyle(
    "Head", fontName="DejaVu-Bold", fontSize=7.3, leading=8.8,
    textColor=WHITE, alignment=TA_CENTER,
)
S["interp_title"] = ParagraphStyle(
    "InterpTitle", fontName="DejaVu-Bold", fontSize=9.2, leading=11.6,
    textColor=NAVY, spaceAfter=2,
)
S["interp_body"] = ParagraphStyle(
    "InterpBody", parent=S["body"], fontSize=8.7, leading=11.7, spaceAfter=2.2,
)
S["cover_kicker"] = ParagraphStyle(
    "CoverKicker", fontName="DejaVu", fontSize=9.4, leading=12,
    textColor=NAVY, alignment=TA_CENTER,
)
S["cover_title"] = ParagraphStyle(
    "CoverTitle", fontName="DejaVu-Bold", fontSize=21.5, leading=26.5,
    textColor=NAVY, alignment=TA_CENTER,
)
S["cover_sub"] = ParagraphStyle(
    "CoverSub", fontName="DejaVu-Bold", fontSize=11.6, leading=15,
    textColor=NAVY, alignment=TA_CENTER,
)
S["cover_desc"] = ParagraphStyle(
    "CoverDesc", fontName="DejaVu-Oblique", fontSize=8.8, leading=11.4,
    textColor=DARK, alignment=TA_CENTER,
)
S["cover_text"] = ParagraphStyle(
    "CoverText", fontName="DejaVu", fontSize=8.6, leading=11.2,
    textColor=BLACK, alignment=TA_JUSTIFY, spaceAfter=4,
)
S["cover_small"] = ParagraphStyle(
    "CoverSmall", fontName="DejaVu", fontSize=8.0, leading=10.4,
    textColor=DARK, alignment=TA_CENTER,
)
S["toc_title"] = ParagraphStyle(
    "TocTitle", fontName="DejaVu-Bold", fontSize=13.0, leading=16.4,
    textColor=NAVY, spaceAfter=8,
)

# ---------------------------------------------------------------- helpers
def P(text, style="body", bullet=None):
    return Paragraph(text, S[style], bulletText=bullet)


def B(text):
    return P(text, "bullet", bullet="•")


def B2(text):
    return P(text, "bullet2", bullet="–")


def NUM(idx, text):
    return P(text, "numbered", bullet=f"{idx}.")


def H1(text):
    p = P(text, "h1")
    p._toc_level = 0
    return p


def H2(text):
    p = P(text, "h2")
    p._toc_level = 1
    return p


def REFS(text):
    return P(f"<b>Références :</b> {text}", "refs")


def INTERP(title, elements):
    cell = [P(title, "interp_title")] + elements
    tbl = Table([[cell]], colWidths=[CONTENT_W])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT),
        ("BOX", (0, 0), (-1, -1), 0.6, NAVY),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    return [Spacer(1, 2), KeepTogether(tbl), Spacer(1, 5)]


def TABLE_BLOCK(caption, rows, widths, aligns=None, header_rows=1,
                spans=None, group_rows=None, font_size=7.4,
                header_font_size=7.3, note=None, keep=True):
    ncols = len(rows[0])
    if aligns is None:
        aligns = ["L"] * ncols
    total = sum(widths)
    widths = [w * CONTENT_W / total for w in widths]
    cell_styles = {}
    head_styles = {}
    cell_styles[font_size] = ParagraphStyle(
        f"cell_{font_size}", parent=S["cell"], fontSize=font_size, leading=font_size * 1.22,
    )
    head_styles[header_font_size] = ParagraphStyle(
        f"head_{header_font_size}", parent=S["head"], fontSize=header_font_size,
        leading=header_font_size * 1.22,
    )
    data = []
    for r_idx, row in enumerate(rows):
        out = []
        for c_idx, val in enumerate(row):
            if r_idx < header_rows:
                out.append(Paragraph(str(val), head_styles[header_font_size]))
            elif group_rows and r_idx in group_rows:
                out.append(Paragraph(str(val), cell_styles[font_size]))
            else:
                al = {"L": TA_LEFT, "R": TA_RIGHT, "C": TA_CENTER}[aligns[c_idx]]
                st = ParagraphStyle(
                    f"c{r_idx}_{c_idx}", parent=cell_styles[font_size], alignment=al,
                )
                style_val = str(val)
                if style_val.startswith("**") and style_val.endswith("**"):
                    style_val = f"<b>{style_val[2:-2]}</b>"
                out.append(Paragraph(style_val, st))
        data.append(out)
    tbl = Table(data, colWidths=widths, repeatRows=header_rows)
    ts = [
        ("BACKGROUND", (0, 0), (-1, header_rows - 1), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, header_rows - 1), WHITE),
        ("GRID", (0, 0), (-1, -1), 0.4, GRID),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 3.2),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3.2),
        ("TOPPADDING", (0, 0), (-1, -1), 2.6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.6),
    ]
    if header_rows > 1:
        ts.append(("LINEBELOW", (0, 0), (-1, 0), 0.4, GRID))
    for r in range(header_rows, len(rows)):
        if (r - header_rows) % 2 == 1:
            ts.append(("BACKGROUND", (0, r), (-1, r), ALT))
    if spans:
        for sp in spans:
            ts.append(sp)
    if group_rows:
        for r in group_rows:
            ts.append(("BACKGROUND", (0, r), (-1, r), LIGHT))
            ts.append(("SPAN", (0, r), (-1, r)))
            ts.append(("FONTNAME", (0, r), (-1, r), "DejaVu-Bold"))
    tbl.setStyle(TableStyle(ts))
    elements = [P(caption, "caption")]
    body_tbl = tbl
    if keep:
        elements.append(tbl)
        if note:
            elements.append(P(note, "note"))
        return [KeepTogether(elements), Spacer(1, 3)]
    if note:
        elements.append(P(note, "note"))
    return elements


# ---------------------------------------------------------------- document
class GuideDoc(BaseDocTemplate):
    def __init__(self, filename):
        super().__init__(
            filename,
            pagesize=A4,
            leftMargin=MARGE_G,
            rightMargin=MARGE_D,
            topMargin=66,
            bottomMargin=50,
            title="Guide complet d'explication et d'interprétation par tâche — BVMT",
            author="ESPRIT · 5INFINI",
            subject="Guide de soutenance du projet de diversification BVMT 2023-2026",
        )
        cover_frame = Frame(MARGE_G, 42, CONTENT_W, PAGE_H - 82, id="cover")
        content_frame = Frame(MARGE_G, 50, CONTENT_W, PAGE_H - 66 - 50, id="content")
        self.addPageTemplates([
            PageTemplate(id="cover", frames=[cover_frame], onPage=self._cover_page),
            PageTemplate(id="content", frames=[content_frame], onPage=self._content_page),
        ])

    def _cover_page(self, canv, doc):
        canv.saveState()
        canv.setFillColor(NAVY)
        canv.rect(0, PAGE_H - 9, PAGE_W, 9, fill=1, stroke=0)
        canv.setFillColor(ORANGE)
        canv.rect(0, PAGE_H - 12.5, PAGE_W, 3.5, fill=1, stroke=0)
        canv.restoreState()

    def _content_page(self, canv, doc):
        canv.saveState()
        canv.setFont("DejaVu", 8.0)
        canv.setFillColor(NAVY)
        canv.drawString(MARGE_G, PAGE_H - 38, "Guide complet & interprétations par tâche — BVMT (2023–2026)")
        canv.drawRightString(PAGE_W - MARGE_D, PAGE_H - 38, "ESPRIT · 5INFINI")
        canv.setStrokeColor(GRID)
        canv.setLineWidth(0.5)
        canv.line(MARGE_G, PAGE_H - 44, PAGE_W - MARGE_D, PAGE_H - 44)
        canv.setFont("DejaVu", 8.4)
        canv.setFillColor(BLACK)
        canv.drawCentredString(PAGE_W / 2, 27, str(canv.getPageNumber() - 1))
        canv.restoreState()

    def afterFlowable(self, flowable):
        level = getattr(flowable, "_toc_level", None)
        if level is not None:
            self.notify("TOCEntry", (level, flowable.getPlainText(), self.page - 1))


# ---------------------------------------------------------------- histoire
story = []

# ---- couverture
story.append(Spacer(1, 6))
story.append(P(
    "École supérieure privée d’ingénierie et de technologie (ESPRIT) · 5INFINI",
    "cover_kicker",
))
story.append(Spacer(1, 16))
story.append(P("Guide complet d’explication et<br/>d’interprétation par tâche", "cover_title"))
story.append(Spacer(1, 8))
story.append(P("Diversification par apprentissage non supervisé<br/>sur la BVMT (2023–2026)", "cover_sub"))
story.append(Spacer(1, 6))
story.append(P(
    "Synthèse croisée du rapport final (rapport.pdf), de la présentation "
    "(Presentation_BVMT_v5.pptx, 31 diapos) et des résultats expérimentaux",
    "cover_desc",
))
story.append(Spacer(1, 5))
story.append(HRFlowable(width="100%", thickness=0.8, color=NAVY, spaceBefore=2, spaceAfter=6))

story.append(P(
    "<b>Question centrale du projet :</b> L’apprentissage non supervisé (k-means, ACP, Isolation Forest) "
    "permet-il de mieux diversifier un portefeuille d’actions cotées à la Bourse de Tunis (BVMT) que les "
    "méthodes classiques (Markowitz, 1/N, HRP) ?",
    "cover_text",
))
story.append(P(
    "<b>Réponse établie par le projet :</b> Non. La règle « un titre par cluster » sous-performe hors "
    "échantillon (Sharpe OOS −0,66 sur 75 titres ; 3,28 sur 57 liquides contre 3,83 / 3,77 pour Markowitz "
    "complet et 3,82 / 3,54 pour 1/N). De plus, la combinaison Markowitz + clustering k=2 ne rétablit pas "
    "l’avantage de Markowitz (4,74 contre 4,93 en échantillon sur 74 titres). Les groupes reflètent la "
    "liquidité et le bêta, pas les secteurs, et la plupart des anomalies détectées sont des artefacts "
    "d’illiquidité.",
    "cover_text",
))
story.append(Spacer(1, 4))

cover_rows = [
    ["Étape", "Contenu", "Où dans les livrables"],
    ["Tâche 1 (S1)", "Critique de Rebai et al. (2021)", "Rapport §2–8 · Diapos 3–9"],
    ["Tâche 2 (S2)", "Collecte, nettoyage, 228 OST, filtres", "Rapport §9–11 · Diapos 10–12"],
    ["Tâche 3 (S3)", "7 features &amp; Markowitz exact", "Rapport §12–13 · Diapos 13–14"],
    ["Tâche 4 (S4)", "Segmentation (k-means) &amp; Isolation Forest", "Rapport §14–16 · Diapos 15–17"],
    ["Tâche 5 (S4b)", "Robustesse à 5 features sans redondance", "Rapport §17 · Diapos 18–20"],
    ["Tâche 6", "Markowitz (500 tirages), clustering k=2, combinaison", "Rapport §18–20 · Diapos 21–23"],
    ["Tâche 7 (Ext. A)", "Médoïdes k=3, HRP, statique &amp; robustesse", "Rapport §21 · Diapos 24–30"],
    ["Synthèse", "Conclusion et réponse à la question centrale", "Conclusion · Diapo 31"],
]
# construit directement le tableau pour la couverture (sans légende)
def build_cover_table():
    widths = [78, 205, 200]
    total = sum(widths)
    widths = [w * CONTENT_W / total for w in widths]
    head_style = ParagraphStyle("covhead", parent=S["head"], fontSize=7.6, leading=9.2)
    cell_style = ParagraphStyle("covcell", parent=S["cell"], fontSize=7.7, leading=9.5)
    data = []
    for r_i, row in enumerate(cover_rows):
        out = []
        for c_i, val in enumerate(row):
            if r_i == 0:
                out.append(Paragraph(val, head_style))
            else:
                st = ParagraphStyle(f"covcell_{r_i}_{c_i}", parent=cell_style,
                                    alignment=TA_LEFT,
                                    fontName="DejaVu-Bold" if c_i == 0 else "DejaVu")
                out.append(Paragraph(val, st))
        data.append(out)
    t = Table(data, colWidths=widths, repeatRows=1)
    ts = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("GRID", (0, 0), (-1, -1), 0.4, GRID),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3.2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.2),
    ]
    for r in range(1, len(cover_rows)):
        if r % 2 == 0:
            ts.append(("BACKGROUND", (0, r), (-1, r), ALT))
    t.setStyle(TableStyle(ts))
    return t

story.append(build_cover_table())
story.append(Spacer(1, 10))
story.append(P(
    "<b>Équipe :</b> Nadhmi Rouissi · Mohamed Youssef Mellouli · Safwen Haboubi · Chahine Saadellaoui · "
    "Haroun Chebaane · Ghassen Hamdi",
    "cover_small",
))
story.append(Spacer(1, 2))
story.append(P(
    "<b>Encadrants :</b> Ben Lasmar Mohamed Anis · Chebbi Mohsen · A.U. 2026–2027",
    "cover_small",
))

# ---- table des matières
story.append(NextPageTemplate("content"))
story.append(PageBreak())
story.append(P("Table des matières", "toc_title"))
toc = TableOfContents()
toc.levelStyles = [
    ParagraphStyle(
        "TOC0", fontName="DejaVu-Bold", fontSize=9.2, leading=13.2,
        textColor=NAVY, spaceBefore=4,
    ),
    ParagraphStyle(
        "TOC1", fontName="DejaVu", fontSize=8.6, leading=11.4,
        leftIndent=16, textColor=BLACK,
    ),
]
toc.dotsMinLevel = 0
story.append(toc)
story.append(PageBreak())

# =====================================================================
# 1 — Vue d'ensemble
# =====================================================================
story.append(H1("1  Vue d’ensemble : logique du projet et articulation des tâches"))
story.append(P("Le projet répond au cahier des charges en suivant une progression rigoureuse :"))
story.append(NUM(1, "Critiquer sur le fond l’article fondateur de Rebai, Boukhris, Ncib et Ben Lasmar (2021), qui "
                 "affirme que le clustering et la détection d’anomalies allègent et améliorent la diversification "
                 "à la BVMT, mais sans jamais construire ni tester de portefeuille."))
story.append(NUM(2, "Reconstruire une base officielle propre (2023–2026) corrigée des opérations sur titres et "
                 "contrôler explicitement l’effet de l’illiquidité."))
story.append(NUM(3, "Reproduire les méthodes de l’article proprement (Markowitz analytique exact, k-means dans "
                 "plusieurs espaces, vote multicritères pour k, Isolation Forest), puis vérifier la robustesse au "
                 "retrait des features redondantes (7F → 5F)."))
story.append(NUM(4, "Trancher hors échantillon (apprentissage 2023–2025, test 2026) : construire la référence "
                 "Markowitz (optimum exact et moyenne de 500 sous-univers), tester le clustering k=2 seul et "
                 "combiné à Markowitz, puis évaluer l’Extension A « un titre par cluster » face à Markowitz "
                 "complet, 1/N et HRP."))

# =====================================================================
# 2 — Tâche 1
# =====================================================================
story.append(H1("2  Tâche 1 (S1) — Analyse critique de l’article de référence"))
story.append(REFS("Rapport §2–8 (p. 7–9) · Présentation Diapos 3–9."))
story.append(H2("2.1  Ce que fait Rebai et al. (2021)"))
story.append(B("Données : environ 85 sociétés cotées à la BVMT (12 secteurs), cours de clôture issus "
               "d’investing.com, sur deux périodes : avant le Covid (310 séances à partir de mars 2019) et "
               "pendant le Covid (mars–décembre 2020)."))
story.append(B("Features : 7 indicateurs calculés sur des rendements simples R<sub>t</sub> = "
               "(P<sub>t</sub> − P<sub>t−1</sub>) / P<sub>t−1</sub> : rendement moyen, volatilité, skewness, "
               "kurtosis, VaR 95 %, CVaR 95 % et bêta."))
story.append(B("Markowitz : frontière simulée par 100 000 portefeuilles aléatoires, donnant des ratios de Sharpe "
               "de 4,01 (avant Covid, rendement 39,9 %) et 4,86 (pendant Covid, rendement 90,1 %)."))
story.append(B("Apprentissage non supervisé : k-means avec k = 7 (plan rendement-volatilité et ACP expliquant "
               "51–55 % de la variance), puis Isolation Forest à 5 % de contamination. Les anomalies trouvées "
               "(STEQ, AMS, UADH, etc.) sont confrontées à la presse (ilboursa)."))
story.append(H2("2.2  Les 6 critiques méthodologiques exigées par le cahier des charges"))
story.append(NUM(1, "Aucune preuve par portefeuille : aucun portefeuille issu des clusters n’est construit ni "
                 "testé hors échantillon. L’hypothèse centrale n’est donc pas testée."))
story.append(NUM(2, "Oubli de la covariance dans le clustering : les 7 features décrivent chaque titre isolément ; "
                 "k-means ignore les co-mouvements (Σ), pourtant au cœur de la diversification."))
story.append(NUM(3, "Argument de complexité infondé (O(n²) vs O(n³)) : pour n = 85, inverser Σ coûte "
                 "≈ 6 × 10<super>5</super> opérations (quelques millisecondes). Le vrai coût de l’article venait de "
                 "ses 100 000 simulations (7 × 10<super>8</super> opérations), évitables par optimisation "
                 "quadratique exacte."))
story.append(NUM(4, "Chiffres irréalistes et r<sub>f</sub> implicite nul : des rendements de 31 à 90 % et des "
                 "Sharpe de 3,2 à 4,9 supposent implicitement r<sub>f</sub> = 0 alors que le TMM tunisien était "
                 "d’environ 7 %, et reflètent du sur-ajustement dans l’échantillon."))
story.append(NUM(5, "CAPM vs Markowitz et périodes hétérogènes : le bêta vient du CAPM (modèle d’équilibre), "
                 "alors que Markowitz est un programme d’optimisation ; les deux périodes (310 séances vs 9 mois) "
                 "sont trop courtes pour estimer kurtosis et VaR."))
story.append(NUM(6, "Choix de k = 7 fragile et données non reproductibles : la silhouette dans l’article est "
                 "maximale à k = 2, la source (investing.com) n’est pas officielle et les opérations sur titres "
                 "ne sont pas documentées."))
story += INTERP("Interprétation après la tâche S1", [
    P("L’intuition de l’article (grouper les actions pour diversifier et détecter les titres atypiques) est "
      "séduisante, mais la démonstration est incomplète. Pour y répondre honnêtement, il faut : (i) des données "
      "officielles corrigées des opérations sur titres, (ii) une optimisation exacte avec taux sans risque "
      "explicite, (iii) un contrôle strict de la liquidité, et (iv) un test hors échantillon comparant un "
      "portefeuille de clusters à 1/N et à Markowitz.", "interp_body"),
])

# =====================================================================
# 3 — Tâche 2
# =====================================================================
story.append(H1("3  Tâche 2 (S2) — Collecte, nettoyage et opérations sur titres"))
story.append(REFS("Rapport §9–11 (p. 9–11), note_qualite_donnees.md · Présentation Diapos 10–12."))
story.append(H2("3.1  Construction du jeu de données officiel"))
story.append(B("Sources et période : uniquement des sources officielles BVMT : archives annuelles 2023–2025 et "
               "209 bulletins officiels quotidiens PDF pour 2026 (02/01/2023 au 03/11/2026, extraction du "
               "04/11/2026). Total : 960 séances (959 rendements journaliers), 0 valeur manquante après suppression "
               "de la séance fictive fériée du 17/12/2025."))
story.append(B("Filtrage de l’univers : 85 sociétés dans les sources → retrait des 10 sociétés radiées depuis "
               "2023 (AMS, ADWYA, Cerealis, Sopat, Servicom, Electrostar, MIP, GIF-Filter, Sitex, STS) → "
               "75 titres cotés au 03/11/2026 (tous présents depuis au moins 2 ans). Avec un seuil de liquidité "
               "≥ 60 % de séances avec transaction : 57 titres liquides et 18 peu liquides (de PLTU à 4 % jusqu’à "
               "ASSMA à 59 %)."))
story.append(B("Correction des 228 opérations sur titres (OST) : les dividendes, attributions gratuites et "
               "divisions provoquent des chutes mécaniques du cours. Grâce au cours de référence officiel, on "
               "calcule le facteur d’ajustement <i>f</i><sub>t</sub> = référence<sub>t</sub> / "
               "clôture<sub>t−1</sub> et le rendement logarithmique neutralisé : "
               "<i>r</i><sub>t</sub> = ln(clôture<sub>t</sub> / référence<sub>t</sub>), "
               "P*<sub>t</sub> = P<sub>t</sub> / ∏<sub>s&gt;t</sub> <i>f</i><sub>s</sub>."))
story.append(B("Exemple emblématique (BIAT, 29/11/2024) : l’attribution gratuite (DA 1/7, f = 0,8750) créait "
               "une fausse chute d’environ 10 % sur le cours brut ; corrigée, la séance affiche une hausse réelle "
               "de +2,4 %."))
story += INTERP("Interprétation après la tâche S2", [
    P("La préparation des données révèle deux biais majeurs sur la BVMT :", "interp_body"),
    P("<b>1. Le piège de l’illiquidité :</b> un titre rarement échangé (ex. PLTU, 4 % des séances, 98 % de "
      "rendements nuls) garde un cours figé ; sa volatilité apparente est artificiellement très faible et ses "
      "corrélations sont écrasées. Toute l’étude doit donc être menée en parallèle sur 75 titres et sur 57 titres "
      "liquides.", "interp_body"),
    P("<b>2. Le biais du survivant et les volumes 2026 :</b> exclure les 10 sociétés radiées surestime "
      "mécaniquement le rendement moyen historique ; de plus, les bulletins PDF 2026 ne publient pas les volumes "
      "du marché principal, ce qui limite la mesure de liquidité 2026 à la présence d’au moins une transaction.",
      "interp_body"),
])

# =====================================================================
# 4 — Tâche 3
# =====================================================================
story.append(H1("4  Tâche 3 (S3) — Les 7 features et l’optimisation de Markowitz"))
story.append(REFS("Rapport §12–13 (p. 12–15) · Présentation Diapos 13–14."))
story.append(H2("4.1  Les 7 features sur rendements logarithmiques"))
story.append(P("Sur les T = 959 rendements logarithmiques, chaque titre est résumé par : rendement annualisé "
               "(252 × moyenne), volatilité annualisée (√252 × écart-type), skewness, kurtosis en excès, VaR 95 % "
               "(quantile 5 % journalier), CVaR 95 % (moyenne sous la VaR) et bêta par rapport au Tunindex."))
story.append(TABLE_BLOCK(
    "Tab. 1 : Statistiques des 7 features (75 titres, 2023–2026)",
    [
        ["", "Rendement", "Volatilité", "Skewness", "Kurtosis", "VaR 95 %", "CVaR 95 %", "Bêta"],
        ["Moyenne", "15,3 %", "26,0 %", "0,47", "6,04", "−2,6 %", "−3,5 %", "0,43"],
        ["Médiane", "17,2 %", "24,3 %", "0,26", "2,83", "−2,4 %", "−3,8 %", "0,40"],
        ["Minimum", "−39,1 %", "4,8 %", "−0,78", "−0,95", "−4,5 %", "−5,1 %", "−0,19"],
        ["Maximum", "59,4 %", "41,2 %", "11,73", "164,31", "0,0 %", "0,0 %", "1,56"],
    ],
    widths=[66, 59, 59, 56, 58, 60, 60, 56],
    aligns=["L", "R", "R", "R", "R", "R", "R", "R"],
    font_size=7.5,
    note="Exemple : SFBT a un rendement annualisé de 8,8 %, une volatilité de 16,8 % et un bêta de 0,82. "
         "Les valeurs extrêmes viennent des titres peu liquides : PLTU a un kurtosis de 164 et une VaR nulle, "
         "car 98 % de ses rendements sont nuls.",
))
story.append(P("Deux paires sont très fortement corrélées : skewness / kurtosis (0,92 en Pearson) et VaR / CVaR "
               "(0,89 en Pearson, 0,95 en Spearman). La volatilité est aussi liée à la VaR (−0,91) et à la CVaR "
               "(−0,85). La section 17 examine l’effet de cette redondance."))
story.append(H2("4.2  Markowitz analytique exact (r<sub>f</sub> = ln(1,07) = 6,77 %)"))
story.append(P("La matrice de covariance Σ est symétrique définie positive (conditionnement 98)."))
story.append(B("Variance minimale : forme fermée <i>w</i><sub>GMV</sub> = Σ<super>−1</super>1 / "
               "(1<super>T</super>Σ<super>−1</super>1) et version réaliste sans vente à découvert (w ≥ 0)."))
story.append(B("Sharpe maximal (w ≥ 0) : problème convexe exact via le changement de variable de "
               "Cornuéjols–Tütüncü (min<sub>y≥0</sub> y<super>T</super>Σy sous (µ − r<sub>f</sub>1)<super>T</super>y = 1, "
               "w = y / 1<super>T</super>y)."))
story.append(B("Frontière efficiente : 40 rendements cibles régulièrement espacés plus le portefeuille de Sharpe "
               "maximal, soit 41 portefeuilles."))
story.append(TABLE_BLOCK(
    "Tab. 2 : Résultats Markowitz dans l’échantillon (2023–2026)",
    [
        ["Univers", "Portefeuille", "Rendement", "Volatilité", "Sharpe", "Premier poids"],
        ["75 titres", "Variance min. (forme fermée)", "8,9 %", "2,9 %", "0,74", "PLTU (37 %)"],
        ["", "Variance min. (w ≥ 0)", "9,0 %", "2,9 %", "0,77", "PLTU (37 %)"],
        ["", "Sharpe maximal (w ≥ 0)", "36,9 %", "6,1 %", "**4,93**", "AB (10 %)"],
        ["", "1/N", "15,3 %", "4,7 %", "1,80", "—"],
        ["57 liquides", "Variance min. (forme fermée)", "15,7 %", "4,8 %", "1,88", "WIFAK (7 %)"],
        ["", "Variance min. (w ≥ 0)", "16,2 %", "4,8 %", "1,96", "WIFAK (7 %)"],
        ["", "Sharpe maximal (w ≥ 0)", "38,3 %", "7,0 %", "4,52", "AB (13 %)"],
        ["", "1/N", "18,3 %", "5,6 %", "2,08", "—"],
    ],
    widths=[60, 158, 58, 55, 50, 86],
    aligns=["L", "L", "R", "R", "R", "L"],
    font_size=7.3,
    note="Le meilleur de 20 000 portefeuilles tirés au hasard n’atteint que 3,22 (contre 4,93 par optimisation "
         "exacte). Rendements logarithmiques annualisés (× 252) ; r<sub>f</sub> = ln(1,07).",
))
story += INTERP("Interprétation après la tâche S3", [
    P("L’optimisation exacte reproduit les excès de l’article tout en révélant deux illusions :", "interp_body"),
    P("<b>• La variance minimale est piégée par l’illiquidité :</b> elle alloue 37 % à PLTU et 14 % à SIMPA "
      "parce que leurs prix figés donnent une variance artificiellement basse. Retirer les illiquides (57 titres) "
      "fait passer la volatilité minimale de 2,9 % à 4,8 %.", "interp_body"),
    P("<b>• Un Sharpe de 4,93 n’est pas réalisable :</b> il est gonflé par (1) un marché très haussier "
      "(Tunindex +7,8 %, +12,9 %, +30,1 %, +32,8 % en log de 2023 à 2026), (2) l’évaluation in-sample sur les "
      "données d’estimation, et (3) une autocorrélation journalière (0,29 sur le Tunindex) qui sous-estime la "
      "volatilité (en hebdomadaire, le Sharpe optimal retombe de 4,93 à 3,70).", "interp_body"),
])

# =====================================================================
# 5 — Tâche 4
# =====================================================================
story.append(H1("5  Tâche 4 (S4) — Segmentation (k-means) et anomalies (Isolation Forest)"))
story.append(REFS("Rapport §14–16 (p. 15–19) · Présentation Diapos 15–17."))
story.append(H2("5.1  Standardisation, espaces et choix de k"))
story.append(P("Après standardisation z = (x − moyenne) / écart-type (indispensable pour éviter que le kurtosis de "
               "PLTU à 164 n’écrase les distances), k-means++ (50 départs, graine 42) est exécuté dans trois "
               "espaces : RV (2D), 7F (7D) et ACP (3 composantes = 89 % de la variance : PC1 « risque » 54,5 %, "
               "PC2 « bêta / rendement vs queues » 23,9 %, PC3 « rendement » 10,5 %). Quatre critères votent pour "
               "k ∈ [3, 8] : coude, silhouette, Calinski-Harabasz, Davies-Bouldin."))
story.append(TABLE_BLOCK(
    "Tab. 3 : Votes, k retenu et profils dans l’espace 7F (75 titres)",
    [
        ["Espace", "Votes (k)", "k retenu", "Silhouette", "Tailles des groupes", "ARI (75 vs 57)"],
        ["RV", "5 / 8 / 8 / 8", "8 (bord)", "0,441", "22 / 13 / 11 / 9 / 8 / 7 / 3 / 2", "0,93"],
        ["7F", "5 / 3 / 3 / 3", "**3**", "0,406", "48 / 26 / 1 (PLTU)", "0,34"],
        ["ACP", "5 / 3 / 8 / 3", "**3**", "0,469", "47 / 27 / 1 (PLTU)", "0,26"],
    ],
    widths=[46, 76, 54, 56, 170, 60],
    aligns=["L", "C", "C", "C", "L", "C"],
    font_size=7.4,
    note="Dans l’espace 7F, k = 3 est un vrai optimum (k = 2 : silhouette 0,38 ; k = 9 à 12 : 0,26 à 0,29) et "
         "trois critères sur quatre votent pour 3. Sur 57 titres liquides, le vote retient k = 8 (RV, 0,47), "
         "k = 3 (7F, 23 / 23 / 11, 0,31) et k = 5 (ACP, 0,39).",
))
story.append(P("Dans l’espace 7F (75 titres), le groupe 1 (48 titres) rassemble les actions liquides liées au marché "
               "(rendement médian +24,6 %, volatilité 22,6 %, bêta 0,58, 95 % de séances échangées, capitaux médians "
               "13 956 TND, toutes les banques sauf BTE). Le groupe 2 (26 titres) regroupe des valeurs volatiles "
               "(34,0 %), à rendement quasi nul (−1,6 %) et faible bêta (0,13), avec des capitaux 120 fois plus "
               "faibles (115 TND). Le groupe 3 isole PLTU seule. Sur les 57 titres liquides, la partition change "
               "beaucoup : l’ARI avec les 75 titres tombe à 0,34 en 7F (0,26 après ACP)."))
story.append(H2("5.2  Détection d’anomalies (Isolation Forest)"))
story.append(P("Avec 500 arbres et 4 seuils de contamination (3, 5, 8, 10 %) sur les 3 espaces (12 tests), une "
               "anomalie stable est signalée ≥ 8/12 fois :"))
story.append(B("Sur 75 titres : PLTU (12/12), SIMPA (11/12) et SOTET (10/12) sont stables (suivies de BHASS 7/12, "
               "AB 6/12, ALKIM 6/12, SMD 5/12). PLTU, SIMPA et BHASS sont classées artefacts d’illiquidité "
               "(échangées 4 à 12 % des séances, plus de 90 % de rendements nuls)."))
story.append(B("Sur 57 titres liquides : les anomalies stables sont AB (9/12), SOTET (8/12) et WIFAK (8/12). "
               "WIFAK, échangée 69 % des séances, a encore 61 % de rendements nuls : elle relève aussi de "
               "l’illiquidité."))
story += INTERP("Interprétation après la tâche S4", [
    P("<b>1. Structure faible et dictée par la liquidité :</b> toutes les silhouettes sont inférieures à 0,5 "
      "(le plan RV forme même un nuage continu où k bute sur la borne 8). Une fois les 18 titres illiquides "
      "retirés, l’accord ARI en 7F chute à 0,34, preuve que la liquidité dictait le découpage.", "interp_body"),
    P("<b>2. Les anomalies sont majoritairement des artefacts de cotation :</b> l’algorithme isole surtout des "
      "prix immobiles (PLTU, SIMPA, BHASS). Seuls SOTET (59,4 %) et AB (47,5 %) apparaissent comme de véritables "
      "extrêmes liquides à vérifier par des sources externes.", "interp_body"),
])

# =====================================================================
# 6 — Tâche 5
# =====================================================================
story.append(H1("6  Tâche 5 (S4b) — Contrôle de robustesse à 5 features"))
story.append(REFS("Rapport §17 (p. 20–21) · Présentation Diapos 18–20."))
story.append(P("Pour éviter de compter deux fois la même information dans les distances euclidiennes, on retire "
               "dans chaque paire redondante la variable la plus redondante et la moins informative :"))
story.append(B("Kurtosis retiré (corrélation 0,92 avec le skewness, dominé par PLTU à 164 ; le skewness conserve "
               "le signe de l’asymétrie)."))
story.append(B("VaR 95 % retirée (corrélation 0,89 avec la CVaR ; la CVaR est une mesure cohérente de risque au "
               "sens d’Artzner et al., 1999)."))
story.append(P("Il reste 5 features : rendement, volatilité, skewness, CVaR 95 % et bêta."))
story.append(B("Sur 75 titres : k = 3 reste retenu par 3 critères sur 4 (silhouette 0,365 vs 0,406 en 7F). Les "
               "groupes (46 / 28 / PLTU) ont un ARI de 0,80 avec 7F : seuls 4 titres sur 75 changent de groupe "
               "(AST, ICF, WIFAK → groupe 2 ; TINV → groupe 1). Les 4 anomalies à 5 % sont identiques "
               "(AB, BHASS, PLTU, SIMPA)."))
story.append(B("Sur 57 liquides : k = 3 est retenu (tailles 24 / 18 / 15), mais la silhouette tombe à 0,29 "
               "(k = 2 ferait 0,36). Les anomalies stables sont AB (skewness +3,0σ), CELL (rendement −2,2σ) et "
               "SOTET (rendement +2,2σ)."))
story += INTERP("Interprétation après la tâche S4b", [
    P("Retirer les deux features redondantes ne modifie aucune conclusion qualitative : on retrouve la même "
      "partition à 4 titres près, les mêmes anomalies et la même fragilité structurelle parmi les titres "
      "liquides (silhouette 0,29). L’espace à 5 features sert donc de socle propre pour l’Extension A.",
      "interp_body"),
])

# =====================================================================
# 7 — Tâche 6 (nouveau : 500 tirages, k=2, combinaison)
# =====================================================================
story.append(H1("7  Tâche 6 — Markowitz classique (500 tirages), clustering k=2 et combinaison"))
story.append(REFS("Rapport §18–20 (p. 22–26) · Présentation Diapos 21–23."))
story.append(H2("7.1  Markowitz classique : 500 tirages et moyenne"))
story.append(P("L’univers de comparaison est celui de <b>74 titres</b> (les 75 titres moins PLTU, dont 57 titres "
               "liquides), le même que pour le clustering k = 2. Pour ne pas dépendre d’un seul découpage de "
               "l’univers, la référence Markowitz n’est pas une optimisation unique mais la <b>moyenne de 500 "
               "tirages</b> : chaque tirage forme un sous-univers aléatoire (graine 42) de même taille que le "
               "nombre de titres actifs du portefeuille complet — N = 35 (74 titres) ou 32 (57 liquides) pour le "
               "Sharpe maximal, N = 66 ou 54 pour la variance minimale —, optimisé sur 2023–2025 (IS, 750 séances) "
               "puis évalué sur 2026 (OOS, 209 séances), avec rééquilibrage quotidien aux poids cibles et "
               "r<sub>f</sub> = ln(1,07)."))
story.append(TABLE_BLOCK(
    "Tab. 4 : Markowitz classique — 500 sous-univers tirés au hasard (74 titres, 57 liquides)",
    [
        ["Univers", "Objectif", "N", "Sharpe IS moyen", "Sharpe OOS moyen", "Écart-type", "p<sub>5</sub>–p<sub>95</sub>",
         "Part &gt; 1/N", "Portef. complet"],
        ["74 titres", "Sharpe max.", "35", "4,24", "3,29", "0,65", "2,20–4,27", "22 %", "3,83"],
        ["74 titres", "Variance min.", "66", "2,06", "3,73", "0,27", "3,26–4,20", "33 %", "3,78"],
        ["57 liquides", "Sharpe max.", "32", "4,22", "3,36", "0,61", "2,34–4,32", "39 %", "3,77"],
        ["57 liquides", "Variance min.", "54", "2,92", "3,72", "0,15", "3,45–3,92", "89 %", "3,75"],
    ],
    widths=[57, 61, 24, 61, 62, 47, 58, 47, 58],
    aligns=["L", "L", "C", "R", "R", "R", "C", "R", "R"],
    font_size=7.2, header_font_size=7.0,
    note="Chaque ligne résume 500 simulations ; portefeuilles rééquilibrés chaque jour aux poids cibles. "
         "Le portefeuille des poids moyens (moyenne des 500 allocations) obtient 3,73 / 3,85 / 3,64 / 3,75. "
         "L’optimum exact 2023–2026, utilisé comme point de comparaison de la combinaison, donne 4,93 (Sharpe "
         "max.) et 1,33 (variance min.) sur 74 titres, 4,52 et 1,96 sur 57 liquides.",
))
story += INTERP("Interprétation après la tâche S5 / Markowitz classique", [
    P("<b>1. Markowitz sélectionne déjà ses titres :</b> la contrainte w ≥ 0 met naturellement un poids non nul "
      "sur environ 32 à 35 titres ; le portefeuille exact n’est qu’un seul découpage de l’univers.", "interp_body"),
    P("<b>2. La moyenne des 500 tirages reste sous l’optimum pour le Sharpe maximal</b> (3,29 contre 3,83 sur "
      "74 titres ; 3,36 contre 3,77 sur 57 liquides), mais la variance minimale est stable (3,73 contre 3,78 ; "
      "3,72 contre 3,75). L’écart-type OOS est bien plus fort pour le Sharpe maximal (0,65 / 0,61) que pour la "
      "variance minimale (0,27 / 0,15) : choisir les titres pèse surtout sur une stratégie de Sharpe.",
      "interp_body"),
    P("<b>3. La moyenne reste au-dessus du Tunindex (2,64) dans les quatre cas.</b> Elle ne bat pas 1/N sur le "
      "Sharpe maximal (3,29 contre 3,83 sur 74 titres ; 3,36 contre 3,54 sur 57 liquides), ni pour la variance "
      "minimale sur 74 titres (3,73 contre 3,83), mais elle la dépasse sur 57 liquides (3,72 contre 3,54). Le "
      "portefeuille des poids moyens retrouve un Sharpe proche du portefeuille complet (3,73 ; 3,85 ; 3,64 ; "
      "3,75).", "interp_body"),
])

story.append(H2("7.2  Clustering k=2 : deux groupes plutôt que trois"))
story.append(P("La section 17 retient k = 3, mais le troisième cluster est le singleton PLTU, très peu échangé : "
               "la règle « un titre par cluster » serait forcée de le détenir. Pour tester la combinaison dans de "
               "bonnes conditions, on travaille sur l’univers de comparaison de 74 titres (57 liquides) et on "
               "refait le k-means avec k = 2. Les deux groupes ont des tailles 41 / 33 sur 74 titres et 34 / 23 "
               "sur 57 liquides ; la silhouette vaut 0,36 dans les deux cas, légèrement inférieure à celle de "
               "k = 3 mais suffisante pour former deux groupes lisibles. Les médoïdes sont PGH et SIPHA sur "
               "74 titres, PGH et SIAME sur 57 liquides."))
story.append(TABLE_BLOCK(
    "Tab. 5 : Clustering k = 2 — profils médians des groupes (période 2023–2026 complète)",
    [
        ["Univers", "Cluster", "n", "Médoïde", "Sil.", "Rdt méd.", "Vol. méd.", "Skew. méd.",
         "CVaR 95 %", "Bêta méd.", "Séances"],
        ["74 titres", "1", "41", "PGH", "0,36", "25,7 %", "22,3 %", "0,54", "−3,0 %", "0,62", "96,0 %"],
        ["74 titres", "2", "33", "SIPHA", "0,36", "2,6 %", "29,7 %", "−0,03", "−4,4 %", "0,14", "69,4 %"],
        ["57 liquides", "1", "34", "PGH", "0,36", "26,6 %", "22,3 %", "0,56", "−3,0 %", "0,64", "98,2 %"],
        ["57 liquides", "2", "23", "SIAME", "0,36", "3,0 %", "29,7 %", "0,04", "−4,3 %", "0,32", "87,4 %"],
    ],
    widths=[55, 37, 21, 43, 30, 44, 44, 43, 42, 39, 40],
    aligns=["C", "C", "C", "C", "C", "R", "R", "R", "R", "R", "R"],
    font_size=7.1, header_font_size=6.9,
    note="Sil. : silhouette moyenne du partitionnement ; Séances : part des séances où le titre est échangé "
         "(médiane du cluster). Le clustering n’est pas un portefeuille : il définit deux sous-univers dans "
         "lesquels Markowitz sélectionnera les titres.",
))

story.append(H2("7.3  Markowitz combiné au clustering k=2 : deux tests, même conclusion"))
story.append(P("Deux variantes sont testées, toutes deux calculées sur la période complète 2023–2026 (donc "
               "<b>en échantillon</b>) : (a) présélection des 15 meilleurs titres de chaque cluster (30 titres), "
               "puis optimisation Markowitz sur ces 30 titres ; (b) 500 tirages de 30 titres, libres ou équilibrés "
               "entre les deux clusters (15 titres de chaque côté)."))
story.append(P("<b>(a) Sélectionner les 15 meilleurs titres de chaque cluster.</b> Dans chaque cluster, on "
               "conserve les 15 titres au meilleur Sharpe individuel (objectif Sharpe maximal) ou à la volatilité "
               "la plus faible (objectif variance minimale), puis on optimise Markowitz sur les 30 titres retenus."))
story.append(TABLE_BLOCK(
    "Tab. 6 : Markowitz classique contre présélection de 15 titres par cluster (2023–2026, en échantillon)",
    [
        ["Univers", "Méthode", "Objectif", "N", "Rdt", "Vol.", "Sharpe", "Δ Sharpe"],
        ["74 titres", "Markowitz", "Sharpe max.", "34", "36,95 %", "6,12 %", "4,93", "—"],
        ["74 titres", "Markowitz", "Variance min.", "62", "11,61 %", "3,63 %", "1,33", "—"],
        ["74 titres", "Clustering top 15", "Sharpe max.", "25", "39,50 %", "6,90 %", "4,74", "−0,18"],
        ["74 titres", "Clustering top 15", "Variance min.", "30", "7,96 %", "4,18 %", "0,29", "−1,05"],
        ["57 liquides", "Markowitz", "Sharpe max.", "29", "38,25 %", "6,96 %", "4,52", "—"],
        ["57 liquides", "Markowitz", "Variance min.", "51", "16,20 %", "4,80 %", "1,96", "—"],
        ["57 liquides", "Clustering top 15", "Sharpe max.", "21", "40,01 %", "7,56 %", "4,40", "−0,12"],
        ["57 liquides", "Clustering top 15", "Variance min.", "30", "14,59 %", "5,50 %", "1,42", "−0,54"],
    ],
    widths=[60, 84, 70, 26, 55, 48, 45, 52],
    aligns=["L", "L", "L", "C", "R", "R", "R", "R"],
    font_size=7.2,
    note="N : nombre de titres de poids non nul. Δ Sharpe = clustering top 15 − Markowitz classique. "
         "Le clustering coûte 0,18 point de Sharpe sur 74 titres et 0,12 sur 57 liquides : le rendement monte "
         "(39,5 % contre 37,0 %), mais la volatilité augmente davantage (6,9 % contre 6,1 %). Pour la variance "
         "minimale, l’écart est plus net (0,29 contre 1,33 ; 1,42 contre 1,96), car elle a besoin de nombreux "
         "titres (62 et 51 actifs sur l’univers complet).",
))
story.append(P("<b>(b) Répéter le tirage en équilibrant les clusters.</b> On compare 500 tirages de 30 titres "
               "libres dans l’univers à 500 tirages de 15 titres dans chaque cluster, chacun optimisé en Sharpe "
               "maximal et en variance minimale."))
story.append(TABLE_BLOCK(
    "Tab. 7 : 500 tirages aléatoires contre 500 tirages équilibrés entre clusters (30 titres, en échantillon)",
    [
        ["Univers", "Objectif", "Sharpe moyen aléatoire", "Sharpe moyen clustering", "Δ", "p (Welch)"],
        ["74 titres", "Sharpe max.", "3,55", "3,48", "−0,07", "0,004"],
        ["74 titres", "Variance min.", "1,22", "1,12", "−0,10", "0,005"],
        ["57 liquides", "Sharpe max.", "3,69", "3,55", "−0,14", "&lt; 0,001"],
        ["57 liquides", "Variance min.", "1,86", "1,59", "−0,27", "&lt; 0,001"],
    ],
    widths=[78, 82, 105, 110, 55, 60],
    aligns=["L", "L", "R", "R", "R", "C"],
    font_size=7.3,
    note="Chaque ligne résume 500 simulations de 30 titres (tirage libre ou 15 titres par cluster) ; p = test de "
         "Welch bilatéral sur les 500 Sharpe. Le tirage équilibré perd dans les quatre cas : les clusters étant "
         "de taille inégale (41/33 et 34/23), imposer 50 % de chaque côté surpondère le petit cluster, plus "
         "volatil et moins liquide.",
))
story += INTERP("Interprétation après la tâche 6 (Markowitz + clustering k=2)", [
    P("<b>Les deux variantes vont dans le même sens : le clustering ne permet pas à Markowitz d’obtenir de "
      "meilleurs résultats.</b> La présélection de 15 titres par cluster coûte du Sharpe (écart de 0,12 à 0,18) "
      "et dégrade fortement la variance minimale (écart de 0,54 à 1,05) ; les 500 tirages équilibrés font aussi "
      "moins bien que les tirages libres, en Sharpe moyen comme en variance minimale. La raison est mécanique : "
      "le clustering réduit l’univers à 30 candidats et, à 15 titres par cluster, surpondère le petit groupe.",
      "interp_body"),
    P("Ces résultats sont en échantillon : le clustering choisit ses titres en connaissant toute la période, ce "
      "qui joue en sa faveur ; il perd néanmoins. C’est pourquoi l’Extension A (section 8) fait le test hors "
      "échantillon strict (train 2023–2025, test 2026) de la règle « un titre par cluster ».", "interp_body"),
])

# =====================================================================
# 8 — Tâche 7 (Extension A)
# =====================================================================
story.append(H1("8  Tâche 7 (Extension A) — Portefeuilles de clusters, HRP, poids statiques et robustesse"))
story.append(REFS("Rapport §21 (p. 27–35) ; §19 (p. 24) pour le clustering k = 2 ; note_robustesse.md · "
                  "Présentation Diapos 24–30."))
story.append(H2("8.1  Protocole de l’Extension A et choix des médoïdes"))
story.append(P("Sur le seul train 2023–2025 (750 séances), les 5 features sont recalculées, standardisées puis "
               "segmentées par k-means (k-means++, 50 départs, graine 42) avec k = 3, le k retenu par le vote de "
               "la section 17. Dans chaque cluster, le <b>médoïde</b> est le titre le plus proche du centre "
               "géométrique (distance euclidienne dans l’espace standardisé) : c’est le représentant le plus "
               "central, pas le titre au meilleur rendement passé. Les poids sont estimés sur l’apprentissage, "
               "puis figés et appliqués au test 2026 (209 séances)."))
story.append(P("Trois portefeuilles sont construits sur ces mêmes médoïdes : équipondération (<b>Clusters EW</b>, "
               "1/3 chacun), <b>Clusters Markowitz</b> (Sharpe maximal) et <b>Clusters variance minimale</b>. Les "
               "deux derniers utilisent exactement les mêmes titres que le premier : ils isolent donc l’effet du "
               "choix des titres par clustering, indépendamment de l’optimisation des poids. Références : "
               "<b>Markowitz complet</b>, <b>1/N</b>, <b>HRP</b> (López de Prado, 2016), <b>Top-3 liquidité</b> "
               "et <b>Tunindex</b>."))
story.append(TABLE_BLOCK(
    "Tab. 8 : Profils médians des clusters d’apprentissage et médoïdes (5 features, train 2023–2025)",
    [
        ["Univers", "Cl.", "n", "Médoïde", "Rdt méd.", "Vol. méd.", "Skew. méd.", "CVaR 95 %", "Bêta méd."],
        ["75 titres", "1", "44", "**UMED**", "21,0 %", "20,0 %", "0,51", "−2,8 %", "0,40"],
        ["75 titres", "2", "30", "**SIPHA**", "−2,9 %", "30,6 %", "−0,06", "−4,4 %", "0,20"],
        ["75 titres", "3", "1", "**PLTU**", "5,9 %", "5,4 %", "10,39", "−0,0 %", "−0,00"],
        ["57 liquides", "1", "24", "**ICF**", "15,3 %", "24,1 %", "0,22", "−3,5 %", "0,39"],
        ["57 liquides", "2", "22", "**SOTUV**", "24,5 %", "18,8 %", "0,82", "−2,4 %", "0,65"],
        ["57 liquides", "3", "11", "**MNP**", "2,5 %", "38,7 %", "−0,09", "−4,5 %", "0,32"],
    ],
    widths=[60, 24, 20, 50, 50, 50, 50, 50, 50],
    aligns=["L", "C", "C", "C", "R", "R", "R", "R", "R"],
    font_size=7.2, header_font_size=7.0,
    note="Les colonnes sont les médianes des 5 features dans le cluster. Sur 75 titres, le cluster 3 est le "
         "singleton PLTU (98,2 % de rendements nuls, 4 % de séances échangées) : le médoïde est le titre lui-même.",
))
story.append(H2("8.2  Résultats hors échantillon : rééquilibrage quotidien et poids statiques"))
story.append(P("Deux conventions de gestion sont rapportées. Dans le tableau 9 (convention du rapport "
               "<i>tab_ext_a_perf.tex</i>), tous les portefeuilles sont <b>rééquilibrés chaque jour aux poids "
               "cibles</b> ; dans la synthèse statique (<i>tab_synthese.tex</i>, non reproduite ici), les poids "
               "sont appliqués <b>sans rééquilibrage</b> (buy-and-hold, turnover nul par construction). Les deux "
               "conventions donnent le même classement des stratégies."))
story.append(B("Sur <b>75 titres</b>, le portefeuille « un titre par cluster » est très mauvais : Sharpe OOS de "
               "<b>−0,66</b> en équipondération, −0,52 avec Markowitz sur les médoïdes et −3,45 en variance "
               "minimale. Il est loin derrière Markowitz complet (3,83), 1/N (3,82) et même le Tunindex (2,64). "
               "La cause est le singleton PLTU, forcé dans le portefeuille : la variance minimale sur les "
               "médoïdes lui donne 90,1 % du poids, car sa volatilité quasi nulle est un artefact de non-cotation."))
story.append(B("Sur <b>57 titres liquides</b>, l’équipondération des médoïdes monte à <b>3,28</b>, mais reste "
               "derrière Markowitz complet (3,77), HRP (3,56) et 1/N (3,54). Markowitz sur les trois mêmes "
               "médoïdes se concentre à 100 % sur SOTUV et tombe à 1,82 : à titres identiques, l’optimisation "
               "dégrade même le Sharpe de 1,46 point par rapport à l’équipondération."))
story.append(TABLE_BLOCK(
    "Tab. 9 : Extension A — rééquilibrage quotidien et poids statiques",
    [
        ["Univers", "Stratégie", "N", "Quotidien<br/>Sharpe OOS", "Sortino<br/>OOS", "Turn.", "Statique<br/>Sharpe IS",
         "Sharpe<br/>OOS", "DD<br/>OOS"],
        ["75 titres", "Clusters EW (3 médoïdes)", "3", "−0,66", "−0,92", "90,9 %", "−0,03", "−0,73", "−17,6 %"],
        ["75 titres", "Clusters Markowitz (100 % UMED)", "1", "−0,52", "−0,70", "0,0 %", "0,38", "−0,52", "−20,6 %"],
        ["75 titres", "Clusters variance min.", "3", "−3,45", "−4,27", "19,6 %", "−0,08", "−3,42", "−2,2 %"],
        ["75 titres", "Markowitz Sharpe complet", "35", "3,83", "6,49", "149,1 %", "5,21", "3,89", "−11,4 %"],
        ["75 titres", "1/N", "75", "3,82", "6,17", "161,9 %", "2,55", "4,04", "−10,7 %"],
        ["75 titres", "HRP", "75", "3,46", "5,64", "110,4 %", "2,32", "3,55", "−7,4 %"],
        ["75 titres", "Tunindex", "—", "2,64", "4,14", "—", "1,86", "2,64", "−14,9 %"],
        ["57 liquides", "Clusters EW (3 médoïdes)", "3", "3,28", "5,79", "158,4 %", "0,15", "3,09", "−12,3 %"],
        ["57 liquides", "Clusters Markowitz (100 % SOTUV)", "1", "1,82", "3,32", "0,0 %", "0,63", "1,82", "−24,5 %"],
        ["57 liquides", "Clusters variance min.", "3", "2,89", "5,43", "135,5 %", "0,42", "2,67", "−15,7 %"],
        ["57 liquides", "Markowitz Sharpe complet", "32", "3,77", "6,18", "148,9 %", "4,69", "3,91", "−10,8 %"],
        ["57 liquides", "1/N", "57", "3,54", "5,61", "168,0 %", "2,69", "3,76", "−11,2 %"],
        ["57 liquides", "HRP", "57", "3,56", "5,72", "155,1 %", "3,04", "3,72", "−10,9 %"],
        ["57 liquides", "Tunindex", "—", "2,64", "4,14", "—", "1,86", "2,64", "−14,9 %"],
    ],
    widths=[50, 112, 18, 42, 36, 34, 40, 38, 38],
    aligns=["L", "L", "C", "R", "R", "R", "R", "R", "R"],
    font_size=6.6, header_font_size=6.4,
    note="Quotidien : rééquilibrage chaque jour aux poids cibles (turnover annualisé, hors frais). Statique : "
         "poids achetés au premier jour du test puis laissés dériver (turnover nul). N : nombre de titres de "
         "poids non nul. Le contrôle Top-3 liquidité (N = 2, rééquilibré) obtient 1,17 de Sharpe IS et 1,09 OOS. "
         "r<sub>f</sub> = ln(1,07) ; IS 2023–2025 (750 séances), OOS 2026 (209 séances).",
))
story.append(H2("8.3  Lecture sectorielle et justification externe des anomalies liquides"))
story.append(B("<b>Les clusters ne sont pas des secteurs :</b> classés selon la nomenclature ICB officielle de "
               "la BVMT en cinq grands secteurs (financier, consommation, industries, santé, technologie et "
               "télécoms), les clusters mélangent les secteurs. Sur 75 titres, le cluster 1 (44 titres) "
               "est à 50 % financier, 22,7 % consommation et 20,5 % industries ; le cluster 2 (30 titres) à 36,7 % "
               "consommation, 33,3 % industries et 20 % financier ; le cluster 3 est PLTU. Sur 57 liquides, le "
               "cluster 1 est à 45,8 % financier, le cluster 2 à 36,4 % consommation et 36,4 % financier, le "
               "cluster 3 à 36,4 % consommation et 36,4 % industries. Les tests d’indépendance ne rejettent pas "
               "l’absence de lien : V de Cramér = 0,24, p = 0,40 sur 75 titres et p = 0,60 sur 57 liquides."))
story.append(B("<b>SOTETEL (SOTET) :</b> chiffre d’affaires 2025 de 76,3 MD (+7,8 %), résultat net de 4,66 MD "
               "(+13,4 %), EBITDA T1 2026 +118,7 %, dividende 0,600 DT contre 0,500 en 2025. Mais le cours passe "
               "de 5,09 à 23,29 DT entre le 31/12/2025 et le 03/11/2026 (+357,8 %) et le PER de 5,1 à 23,2 : "
               "l’amélioration fondamentale est réelle mais largement amplifiée par une revalorisation de "
               "multiples et un momentum (RSI &gt; 90 en mai 2026, volatilité 2026 de 43,9 %). Le titre reste "
               "liquide (98,8 % des séances, 22<super>e</super> rang sur 85 par capitaux médians)."))
story.append(B("<b>Amen Bank (AB) :</b> résultat net consolidé 2025 de 264,8 MD (+8,7 %, BPA 7,584 DT) et "
               "résultat individuel de 248,7 MD (+8,13 %). Le cours passe de 47,55 à 92,00 DT en 2026 (+93,5 %), "
               "le PER de 6,3 à 12,1 et le P/B reste à 1,75. AB est le 2<super>e</super> titre le plus liquide de "
               "l’univers (99,3 % des séances échangées, 177 MD de capitaux médians) : hausse accompagnée d’une "
               "amélioration réelle des résultats et d’un mouvement de revalorisation bancaire, sans anomalie "
               "comptable ni problème de liquidité. Les deux titres figuraient dans Markowitz complet estimé sur "
               "2023–2025 (AB 9,4 %, SOTET 1,6 % sur 75 ; AB 11,5 %, SOTET 1,8 % sur 57) : sélection sans "
               "information 2026, qui illustre aussi la difficulté à distinguer en amont une vraie amélioration "
               "d’un effet de mode."))
story.append(H2("8.4  Les 7 contrôles de robustesse"))
story.append(NUM(1, "<b>Anti-look-ahead (OK) :</b> features, standardisation, k-means, médoïdes, choix de N et "
                    "poids Markowitz sont calculés sur le train 2023–2025. Remplacer les rendements et la "
                    "liquidité de 2026 par du bruit laisse clusters, médoïdes et poids rigoureusement inchangés."))
story.append(NUM(2, "<b>Univers liquide recalculé avec la liquidité du train seul (OK) :</b> 57/57 titres "
                    "identiques à la liste de qualité ; médoïdes train-only = ICF, SOTUV, MNP ; Sharpe OOS des "
                    "clusters EW = 3,09, inchangé par rapport à la liste de qualité."))
story.append(NUM(3, "<b>Biais du survivant (Alerte) :</b> l’univers est celui des 75 sociétés encore cotées au "
                    "03/11/2026 ; 10 sociétés non cotées (dernière séance entre 2023 et 2025) et 18 titres "
                    "écartés pour liquidité sont exclus. Les sociétés radiées depuis 2023 sont absentes de "
                    "l’échantillon : le rendement moyen est vraisemblablement surestimé."))
story.append(NUM(4, "<b>Intervalle de confiance bootstrap du Sharpe OOS (OK, intervalles larges) :</b> 1 000 "
                    "tirages des 209 séances ; largeur médiane de l’IC à 95 % = 4,36. Exemples : Markowitz "
                    "Sharpe 75 titres = 3,89 [1,74 ; 6,19] ; 1/N 75 titres = 4,04 [1,72 ; 6,56]. Les écarts entre "
                    "portefeuilles proches (autour de 3,6 à 4,2) ne sont pas statistiquement significatifs."))
story.append(NUM(5, "<b>Sensibilité au taux sans risque (Alerte) :</b> le classement OOS change entre "
                    "r<sub>f</sub> = ln(1,07) et r<sub>f</sub> = 0 (sur 57 liquides, 1/N repasse devant "
                    "Markowitz complet). Les écarts entre portefeuilles proches ne sont donc pas robustes au "
                    "choix du taux sans risque."))
story.append(NUM(6, "<b>Sensibilité à PLTU, exclusion du singleton (OK) :</b> sur 75 titres, Clusters EW = −0,73 ; "
                    "sans PLTU (74 titres), Clusters EW = 0,90, encore très loin de Markowitz complet (3,89) et "
                    "de 1/N (4,05 ; médoïdes = LNDOR, SIPHA, SOTUV). Le singleton aggrave le résultat sans créer "
                    "à lui seul l’écart. À noter : la synthèse statique sur 75 titres donne 1/N = 4,04 ; le "
                    "4,05 de ce contrôle correspond aux 74 titres sans PLTU."))
story.append(NUM(7, "<b>Variante « 1/3 par cluster sur tous les membres » (OK) :</b> 3,53 sur 75 titres contre "
                    "−0,73 pour les médoïdes seuls, et 3,53 sur 57 liquides contre 3,09 : proche de 1/N, ce qui "
                    "confirme que la faiblesse vient de la règle « un seul titre par cluster », pas du "
                    "clustering lui-même."))
story += INTERP("Interprétation après la tâche 7 (Extension A)", [
    P("<b>• Le verdict sur l’article est tranché :</b> prendre un titre par cluster sous-performe Markowitz "
      "complet et 1/N dans les deux conventions de rééquilibrage. Sur 75 titres, le clustering force le "
      "singleton illiquide PLTU dans le portefeuille (90,1 % du poids en variance min.). Sur 57 liquides, à "
      "titres identiques, Markowitz sur les 3 médoïdes (1,82) fait moins bien que l’équipondération (3,28) car "
      "il se concentre à 100 % sur SOTUV ; à méthode identique, ne garder que 3 titres centraux coûte 0,49 "
      "point de Sharpe par rapport à l’univers complet (3,28 contre 3,77). Le problème est la "
      "sous-diversification à 3 titres et le choix géométrique des médoïdes, pas l’optimisation.", "interp_body"),
    P("<b>• Place du HRP :</b> proche de 1/N en Sharpe (3,46–3,56 rééquilibré ; 3,55–3,72 statique), le HRP "
      "réduit le turnover (110,4 % contre 161,9 % sur 75 ; 155,1 % contre 168,0 % sur 57) et le drawdown "
      "(−6,3 % contre −10,3 % rééquilibré sur 75 ; −7,4 % contre −10,7 % statique) sans estimer µ ni inverser Σ : "
      "c’est un bon compromis si les frais comptent, mais pas un gain de performance sur cette période.",
      "interp_body"),
    P("<b>• Limites à connaître :</b> une seule fenêtre de test (209 séances, 2026 très haussier, Tunindex "
      "+39,6 %), biais du survivant, performances brutes de frais, choix de k et des médoïdes heuristique, "
      "intervalles bootstrap larges. Ces limites ne remettent pas en cause la conclusion principale.",
      "interp_body"),
])

# =====================================================================
# 9 — Questions du jury
# =====================================================================
story.append(H1("9  Guide de soutenance : questions probables du jury"))
story.append(P("<i>Réponses synthétiques aux questions clés (10 min de questions individuelles).</i>"))
story.append(NUM(1, "<b>Pourquoi avoir converti 7 % en ln(1,07) = 6,77 % ?</b> Par cohérence mathématique : tous "
                    "nos rendements sont logarithmiques (r<sub>t</sub> = ln(P<sub>t</sub> / Pr<sub>réf,t</sub>)), "
                    "donc le taux sans risque continu équivalent à un taux annuel composé de 7 % est ln(1,07)."))
story.append(NUM(2, "<b>Pourquoi le Sharpe OOS (2026) de 1/N est-il plus élevé que son Sharpe IS ?</b> Parce que "
                    "2026 (209 séances) est un marché exceptionnellement haussier (Tunindex +39,6 % annualisé) : "
                    "un portefeuille passif diversifié profite de la hausse générale, mais ce chiffre ne constitue "
                    "pas une espérance de rendement futur (largeur médiane de l’IC bootstrap = 4,36)."))
story.append(NUM(3, "<b>Pourquoi Clusters Markowitz n’a-t-il que N = 1 titre ?</b> Sous contrainte w ≥ 0 et "
                    "avec seulement 3 actifs candidats, le médoïde au plus fort ratio rendement/risque sur "
                    "2023–2025 (UMED sur 75 titres, SOTUV sur 57 liquides) absorbe 100 % de l’allocation optimale."))
story.append(NUM(4, "<b>Pourquoi le tableau de synthèse donne 3,89 et le tableau Extension A donne 3,83 pour "
                    "Markowitz complet ?</b> Ce sont deux conventions de gestion : extension_a.py rééquilibre "
                    "chaque jour aux poids cibles (turnover 149,1 %), alors que la synthèse statique applique les "
                    "poids sans rééquilibrage (buy-and-hold, turnover nul). Les deux donnent exactement le même "
                    "classement des stratégies. De même, 1/N vaut 4,04 en statique et 3,82 en rééquilibrage "
                    "quotidien."))
story.append(NUM(5, "<b>Pourquoi 4,04 pour 1/N dans la synthèse et 4,05 dans le contrôle de robustesse 6 ?</b> "
                    "La synthèse statique porte sur les 75 titres (1/N = 4,04). Le contrôle 6 exclut le singleton "
                    "PLTU et recalcule 1/N sur les 74 titres restants : il obtient 4,05. Les deux chiffres sont "
                    "cohérents, seul l’univers change."))
story.append(NUM(6, "<b>Pourquoi l’univers de comparaison de la tâche 6 compte-t-il 74 titres alors que "
                    "l’Extension A en garde 75 ?</b> La tâche 6 retire PLTU (seul titre du cluster 3) pour "
                    "comparer le clustering k = 2 sur 74 titres (et 57 liquides) dans de bonnes conditions. "
                    "L’Extension A conserve au contraire les 75 titres pour tester la règle littérale « un titre "
                    "par cluster » et montrer le piège du singleton illiquide ; le contrôle 6 mesure la "
                    "sensibilité à son exclusion."))
story.append(NUM(7, "<b>Qu’apportent les 500 tirages de Markowitz classique ?</b> Ils mesurent la performance "
                    "typique de Markowitz lorsque le choix des titres varie : Sharpe OOS moyen de 3,29 (74 "
                    "titres) et 3,36 (57 liquides) pour le Sharpe maximal, 3,73 et 3,72 pour la variance minimale, "
                    "contre 3,83 / 3,77 / 3,78 / 3,75 pour le portefeuille complet. La moyenne reste sous "
                    "l’optimum pour le Sharpe maximal mais la variance minimale est stable ; le portefeuille des "
                    "poids moyens obtient 3,73 / 3,85 / 3,64 / 3,75. Choisir les titres pèse surtout sur une "
                    "stratégie de Sharpe (écart-type OOS 0,65 / 0,61 contre 0,27 / 0,15)."))
story.append(NUM(8, "<b>Que montre la combinaison Markowitz + clustering k = 2 ?</b> Qu’elle ne rétablit pas "
                    "l’avantage de Markowitz. En présélectionnant les 15 meilleurs titres de chaque cluster, le "
                    "Sharpe vaut 4,74 contre 4,93 sur 74 titres (−0,18) et 4,40 contre 4,52 sur 57 liquides "
                    "(−0,12) ; la variance minimale chute de 1,33 à 0,29 et de 1,96 à 1,42. Les 500 tirages "
                    "équilibrés (15 titres par cluster) font moins bien que les tirages libres de 30 titres : "
                    "3,48 contre 3,55 (p = 0,004) sur 74 titres et 3,55 contre 3,69 (p &lt; 0,001) sur 57 liquides ; "
                    "en variance minimale, 1,12 contre 1,22 et 1,59 contre 1,86. Réduire l’univers à 30 candidats "
                    "retire les titres qui diversifient, et imposer 50 % par cluster surpondère le petit groupe "
                    "(41/33 et 34/23). Ces résultats sont en échantillon, ce qui joue en faveur du clustering."))
story.append(NUM(9, "<b>Que faudrait-il pour rendre l’approche clustering viable ?</b> Filtrer l’illiquidité ou "
                    "imposer une taille minimale de cluster (éviter PLTU), contraindre la sélection par secteur "
                    "ICB (car V = 0,24), garder plusieurs titres par groupe (comme la variante à 3,53) et valider "
                    "sur des fenêtres glissantes avec frais de transaction."))

# =====================================================================
# 10 — Repères bibliographiques
# =====================================================================
story.append(H1("10  Repères bibliographiques"))
story.append(P("La bibliographie complète (19 références) figure dans le rapport, section « Références » "
               "(p. 37). Les travaux les plus mobilisés dans ce guide sont :"))
story.append(B("Rebai, A., Boukhris, L., Ncib, L. et Ben Lasmar, M. A. (2021). Unsupervised Learning "
               "Diversification Applied on the Tunisian Stock Market Before and During the Covid-19 Crisis. "
               "<i>International Journal of Management Research and Economics</i>, 1(4), 24–47."))
story.append(B("Markowitz, H. (1952). Portfolio Selection. <i>The Journal of Finance</i>, 7(1), 77–91 ; "
               "Sharpe, W. F. (1966). Mutual Fund Performance. <i>The Journal of Business</i>, 39(1), 119–138."))
story.append(B("Cornuéjols, G. et Tütüncü, R. (2007). <i>Optimization Methods in Finance</i>. Cambridge "
               "University Press ; DeMiguel, V., Garlappi, L. et Uppal, R. (2009). Optimal Versus Naive "
               "Diversification: How Inefficient is the 1/N Portfolio Strategy? <i>The Review of Financial "
               "Studies</i>, 22(5), 1915–1953."))
story.append(B("López de Prado, M. (2016). Building Diversified Portfolios that Outperform Out of Sample. "
               "<i>The Journal of Portfolio Management</i>, 42(4), 59–69 ; Liu, F. T., Ting, K. M. et "
               "Zhou, Z.-H. (2008). Isolation Forest. <i>Proceedings of the 8th IEEE International Conference on "
               "Data Mining</i>, 413–422."))
story.append(B("Artzner, P., Delbaen, F., Eber, J.-M. et Heath, D. (1999). Coherent Measures of Risk. "
               "<i>Mathematical Finance</i>, 9(3), 203–228 ; Sortino, F. A. et Price, L. N. (1994). Performance "
               "Measurement in a Downside Risk Framework. <i>Journal of Investing</i>, 3(3), 59–64 ; Rousseeuw, "
               "P. J. (1987). Silhouettes: A Graphical Aid to the Interpretation and Validation of Cluster "
               "Analysis. <i>Journal of Computational and Applied Mathematics</i>, 20, 53–65."))

# =====================================================================
# Construction du PDF
# =====================================================================
def build():
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    flat = []
    for item in story:
        if isinstance(item, (list, tuple)):
            flat.extend(item)
        else:
            flat.append(item)
    doc = GuideDoc(str(SORTIE))
    doc.multiBuild(flat)
    return doc.page


if __name__ == "__main__":
    pages = build()
    print(f"Guide généré : {SORTIE} ({pages} pages)")
