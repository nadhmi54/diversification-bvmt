# -*- coding: utf-8 -*-
"""Génère la source LaTeX du guide de soutenance à partir du contenu
structuré de ``generer_guide_soutenance.py``, puis compile le PDF avec
pdflatex.

Usage :
    python src/generer_guide_latex.py
    pdflatex -interaction=nonstopmode -halt-on-error reports/Guide_Complet_Soutenance_BVMT.tex
    pdflatex -interaction=nonstopmode -halt-on-error reports/Guide_Complet_Soutenance_BVMT.tex
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "src"))

import generer_guide_soutenance as g  # noqa: E402
from reportlab.platypus import KeepTogether, Paragraph, Table  # noqa: E402

SORTIE = RACINE / "reports" / "Guide_Complet_Soutenance_BVMT.tex"

# ---------------------------------------------------------------- échappement
UNICODE = {
    "µ": r"$\mu$",
    "×": r"$\times$",
    "Δ": r"$\Delta$",
    "Σ": r"$\Sigma$",
    "σ": r"$\sigma$",
    "→": r"$\rightarrow$",
    "∈": r"$\in$",
    "∏": r"$\prod$",
    "−": r"$-$",
    "√": r"$\surd$",
    "≈": r"$\approx$",
    "≥": r"$\geq$",
    "²": r"\textsuperscript{2}",
    "³": r"\textsuperscript{3}",
    "•": r"\textbullet{}",
}


def latex_escape(text: str, *, table_cell: bool = False) -> str:
    """Convertit le mini-balisage reportlab en LaTeX."""
    text = text.replace("&lt;", "@@LT@@").replace("&gt;", "@@GT@@").replace("&amp;", "@@AMP@@")
    text = text.replace("√252", "@@SQRT252@@")
    text = text.replace("\\", r"\textbackslash{}")
    for ch in ("%", "_", "#", "&", "$"):
        text = text.replace(ch, "\\" + ch)
    text = text.replace("@@LT@@", r"$<$").replace("@@GT@@", r"$>$").replace("@@AMP@@", r"\&")
    text = text.replace("@@SQRT252@@", r"$\sqrt{252}$")
    text = text.replace("<br/>", r"\newline{}" if table_cell else r"\\")
    text = re.sub(r"<b>(.*?)</b>", r"\\textbf{\1}", text, flags=re.S)
    text = re.sub(r"<i>(.*?)</i>", r"\\emph{\1}", text, flags=re.S)
    text = re.sub(r"<sub>(.*?)</sub>", r"\\textsubscript{\1}", text, flags=re.S)
    text = re.sub(r"<super>(.*?)</super>", r"\\textsuperscript{\1}", text, flags=re.S)
    text = re.sub(r"\*\*(.*?)\*\*", r"\\textbf{\1}", text, flags=re.S)
    for ch, rep in UNICODE.items():
        text = text.replace(ch, rep)
    return text


def para_text(p: Paragraph) -> str:
    return latex_escape(p.text)


def is_interp_table(tbl: Table) -> bool:
    rows = tbl._cellvalues
    if len(rows) != 1 or len(rows[0]) != 1:
        return False
    cell = rows[0][0]
    return isinstance(cell, list) and bool(cell) and isinstance(cell[0], Paragraph) \
        and cell[0].style.name.lower() == "interptitle"


def cell_text(cell) -> str:
    if isinstance(cell, Paragraph):
        return latex_escape(cell.text, table_cell=True)
    if isinstance(cell, list):
        return r"\newline{}".join(latex_escape(p.text, table_cell=True) for p in cell if isinstance(p, Paragraph))
    return latex_escape(str(cell), table_cell=True)


def cell_alignment(cell) -> str:
    if isinstance(cell, Paragraph):
        al = cell.style.alignment
        if al == 1:
            return "C"
        if al == 2:
            return "R"
    return "L"


def latex_table(rows, col_widths, *, caption=None, note=None, font="footnotesize",
                float_it=True, header=True) -> str:
    ncols = len(rows[0])
    widths = list(col_widths) if col_widths else [1.0] * ncols
    total = sum(widths) or 1.0
    # On garde une marge pour les espaces entre colonnes.
    usable = 0.88 if ncols >= 10 else (0.90 if ncols >= 8 else 0.94)
    aligns = []
    for c in range(ncols):
        sample = rows[1][c] if len(rows) > 1 else rows[0][c]
        aligns.append(cell_alignment(sample))
    specs = []
    for c, w in enumerate(widths):
        frac = usable * w / total
        if aligns[c] == "R":
            specs.append(r">{\raggedleft\arraybackslash}p{%.4f\linewidth}" % frac)
        elif aligns[c] == "C":
            specs.append(r">{\centering\arraybackslash}p{%.4f\linewidth}" % frac)
        else:
            specs.append(r">{\raggedright\arraybackslash}p{%.4f\linewidth}" % frac)
    colspec = "".join(specs)
    out = []
    if float_it:
        out.append(r"\begin{table}[H]")
        out.append(r"\centering")
        if caption:
            out.append(r"\caption*{%s}" % latex_escape(caption))
    out.append(r"\begingroup")
    out.append(r"\setlength{\tabcolsep}{2.2pt}")
    out.append(r"\renewcommand{\arraystretch}{1.06}")
    out.append("\\%s" % font)
    out.append(r"\begin{tabular}{@{}%s@{}}" % colspec)
    out.append(r"\toprule")
    for r_idx, row in enumerate(rows):
        vals = []
        for c_idx, cell in enumerate(row):
            txt = cell_text(cell)
            if r_idx == 0 and header:
                txt = r"\textcolor{white}{\textbf{%s}}" % txt
            vals.append(txt)
        if r_idx == 0 and header:
            out.append(r"\rowcolor{GuideNavy}")
        out.append(" & ".join(vals) + r" \\")
        if r_idx == 0 and header:
            out.append(r"\midrule")
    out.append(r"\bottomrule")
    out.append(r"\end{tabular}")
    out.append(r"\endgroup")
    if note:
        out.append(r"\par\vspace{2pt}{\footnotesize\color{GuideGray}%s\par}" % latex_escape(note))
    if float_it:
        out.append(r"\end{table}")
    return "\n".join(out)


def cover_table() -> str:
    tbl = g.story[13]
    return latex_table(tbl._cellvalues, tbl._colWidths, font="small", float_it=False)


def blocks(items):
    """Aplatit le story en blocs exploitables."""
    for x in items:
        if isinstance(x, (list, tuple)):
            yield from blocks(x)
        elif isinstance(x, KeepTogether):
            content = x._content
            if len(content) >= 2 and isinstance(content[0], Paragraph) and content[0].style.name.lower() == "caption" \
                    and isinstance(content[1], Table):
                note = content[2].text if len(content) > 2 and isinstance(content[2], Paragraph) else None
                yield ("table", content[0].text, content[1], note)
            elif len(content) == 1 and isinstance(content[0], Table) and is_interp_table(content[0]):
                yield ("interp", content[0])
            else:
                yield from blocks(content)
        elif isinstance(x, Paragraph):
            yield ("para", x)
        elif isinstance(x, Table):
            if is_interp_table(x):
                yield ("interp", x)
            else:
                yield ("table", None, x, None)


def render_body() -> str:
    stream = list(blocks(g.story[23:]))
    out: list[str] = []
    i = 0
    while i < len(stream):
        kind = stream[i][0]
        if kind == "para":
            p = stream[i][1]
            style = p.style.name.lower()
            if style == "h1":
                title = re.sub(r"^\d+\s+", "", p.text)
                out.append(r"\section{%s}" % latex_escape(title))
            elif style == "h2":
                title = re.sub(r"^\d+\.\d+\s+", "", p.text)
                out.append(r"\subsection{%s}" % latex_escape(title))
            elif style == "bullet":
                items = []
                while i < len(stream) and stream[i][0] == "para" and stream[i][1].style.name.lower() == "bullet":
                    items.append(para_text(stream[i][1]))
                    i += 1
                out.append(r"\begin{itemize}[leftmargin=1.25em,itemsep=1pt,topsep=2pt,parsep=0pt]")
                out.extend(r"\item " + it for it in items)
                out.append(r"\end{itemize}")
                continue
            elif style == "numbered":
                items = []
                while i < len(stream) and stream[i][0] == "para" and stream[i][1].style.name.lower() == "numbered":
                    items.append(para_text(stream[i][1]))
                    i += 1
                out.append(r"\begin{enumerate}[leftmargin=1.55em,itemsep=1pt,topsep=2pt,parsep=0pt]")
                out.extend(r"\item " + it for it in items)
                out.append(r"\end{enumerate}")
                continue
            elif style == "refs":
                out.append(r"\noindent{\small\color{GuideGray}%s}\par\vspace{1pt}" % para_text(p))
            else:
                out.append(para_text(p) + r"\par")
        elif kind == "table":
            _, caption, tbl, note = stream[i]
            out.append(latex_table(tbl._cellvalues, tbl._colWidths, caption=caption, note=note,
                                   font="scriptsize" if len(tbl._cellvalues[0]) >= 9 else "footnotesize"))
        elif kind == "interp":
            tbl = stream[i][1]
            cell = tbl._cellvalues[0][0]
            title = latex_escape(cell[0].text)
            body = "\n".join(para_text(p) + r"\par" for p in cell[1:])
            out.append(r"\begin{tcolorbox}[enhanced,breakable,colback=GuideLight,colframe=GuideNavy,"
                       r"boxrule=0.5pt,left=6pt,right=6pt,top=4pt,bottom=4pt]")
            out.append(r"{\bfseries\color{GuideNavy}%s}\par\vspace{2pt}" % title)
            out.append(body)
            out.append(r"\end{tcolorbox}")
        i += 1
    return "\n\n".join(out)


PREAMBLE = r"""% =====================================================================
%  Guide complet de soutenance — BVMT (2023–2026)
%  Source LaTeX générée depuis le contenu de generer_guide_soutenance.py
%  Compilation : pdflatex (deux passes)
% =====================================================================
\documentclass[10pt,a4paper]{article}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{lmodern}
\usepackage[french]{babel}
\usepackage[a4paper,margin=1.95cm,headheight=14pt]{geometry}
\usepackage{microtype}
\usepackage{amsmath,amssymb}
\usepackage{booktabs,array,tabularx}
\usepackage[table]{xcolor}
\usepackage{float}
\usepackage{caption}
\usepackage{enumitem}
\usepackage{fancyhdr}
\usepackage{titlesec}
\usepackage[most]{tcolorbox}
\usepackage[hidelinks]{hyperref}

\definecolor{GuideNavy}{HTML}{1F3A5F}
\definecolor{GuideOrange}{HTML}{E07A1F}
\definecolor{GuideLight}{HTML}{EEF2F7}
\definecolor{GuideGray}{HTML}{4A5568}

\captionsetup{font=small,labelfont=bf,justification=raggedright,singlelinecheck=false}
\setlength{\parindent}{0pt}
\setlength{\parskip}{3pt}
\setlength{\fboxsep}{5pt}
\titleformat{\section}{\large\bfseries\color{GuideNavy}}{\thesection}{0.7em}{}
\titleformat{\subsection}{\normalsize\bfseries\color{GuideNavy}}{\thesubsection}{0.6em}{}
\titlespacing*{\section}{0pt}{10pt}{4pt}
\titlespacing*{\subsection}{0pt}{7pt}{2pt}

\pagestyle{fancy}
\fancyhf{}
\fancyhead[L]{\small\color{GuideNavy}Guide complet \& interprétations par tâche --- BVMT (2023--2026)}
\fancyhead[R]{\small\color{GuideNavy}ESPRIT · 5INFINI}
\fancyfoot[C]{\small\thepage}
\renewcommand{\headrulewidth}{0.4pt}

\begin{document}

% ---------------------------------------------------------------- couverture
\thispagestyle{empty}
\begin{center}
{\small\color{GuideNavy}École supérieure privée d’ingénierie et de technologie (ESPRIT) · 5INFINI\par}
\vspace{18pt}
{\Huge\bfseries\color{GuideNavy}Guide complet d’explication et\\[3pt]
d’interprétation par tâche\par}
\vspace{10pt}
{\Large\bfseries\color{GuideNavy}Diversification par apprentissage non supervisé\\[2pt]
sur la BVMT (2023–2026)\par}
\vspace{6pt}
{\small\itshape Synthèse croisée du rapport final (rapport.pdf), de la présentation
(Presentation\_BVMT\_v5.pptx, 31 diapos) et des résultats expérimentaux\par}
\vspace{6pt}
{\color{GuideOrange}\rule{0.92\linewidth}{1.1pt}\par}
\vspace{6pt}
\begin{minipage}{0.94\linewidth}
\small
\textbf{Question centrale du projet :} L’apprentissage non supervisé (k-means, ACP,
Isolation Forest) permet-il de mieux diversifier un portefeuille d’actions cotées à la
Bourse de Tunis (BVMT) que les méthodes classiques (Markowitz, 1/N, HRP) ?

\vspace{3pt}
\textbf{Réponse établie par le projet :} Non. La règle « un titre par cluster »
sous-performe hors échantillon (Sharpe OOS $-0,66$ sur 75 titres ; 3,28 sur 57 liquides
contre 3,83 / 3,77 pour Markowitz complet et 3,82 / 3,54 pour 1/N). De plus, la
combinaison Markowitz + clustering $k=2$ ne rétablit pas l’avantage de Markowitz
(4,74 contre 4,93 en échantillon sur 74 titres). Les groupes reflètent la liquidité et
le bêta, pas les secteurs, et la plupart des anomalies détectées sont des artefacts
d’illiquidité.
\end{minipage}
\vspace{8pt}

COVER_TABLE

\vspace{4pt}
{\small\textbf{Équipe :} Nadhmi Rouissi · Mohamed Youssef Mellouli · Safwen Haboubi ·
Chahine Saadellaoui · Haroun Chebaane · Ghassen Hamdi\par}
{\small\textbf{Encadrants :} Ben Lasmar Mohamed Anis · Chebbi Mohsen · A.U. 2026–2027\par}
\end{center}

\newpage
% ---------------------------------------------------------------- sommaire
\thispagestyle{empty}
{\Large\bfseries\color{GuideNavy}Table des matières\par}
\vspace{4pt}
\renewcommand{\contentsname}{}
\tableofcontents
\newpage

BODY

\end{document}
"""


def main() -> None:
    body = render_body()
    tex = PREAMBLE.replace("COVER_TABLE", cover_table()).replace("BODY", body)
    SORTIE.write_text(tex, encoding="utf-8")
    print(f"Source LaTeX générée : {SORTIE}")


if __name__ == "__main__":
    main()
