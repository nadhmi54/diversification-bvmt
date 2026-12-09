"""Tableaux LaTeX de la section « Markowitz avec un nombre limité de titres ».

Lit reports/comparaison_markowitz_clusters/ (produit par src/markowitz_selection.py) et écrit
annexes/tab_sel_sharpe.tex, tab_sel_var.tex, tab_n_retenu.tex et tab_compositions.tex.
Lancer depuis reports/rapport/ :  python gen_tables_selection.py
"""
from pathlib import Path
import pandas as pd
ICI = Path(__file__).resolve().parent
D = str(ICI.parent / "comparaison_markowitz_clusters") + "/"
A = ICI / "annexes"
df=pd.read_csv(D+'selection_N.csv'); nr=pd.read_csv(D+'N_retenu_train.csv'); g=pd.read_csv(D+'selection_greedy.csv')
def n(x,d=2): return ('—' if pd.isna(x) else f"{x:.{d}f}".replace('.','{,}').replace('-','$-$'))
def p(x,d=1): return ('—' if pd.isna(x) else f"{x*100:.{d}f}".replace('.','{,}').replace('-','$-$')+"~\\%")
def row(u,m,o,nc=None):
    q=df[(df.Univers==u)&(df.Methode==m)&(df.Objectif==o)]
    if nc is not None: q=q[q.N_candidats==nc]
    return q.iloc[0]
def table_obj(obj, label, titre):
    L=[r"\begin{table}[H]\centering\footnotesize",f"\\caption{{{titre}}}\\label{{{label}}}",
       r"{\setlength{\tabcolsep}{4pt}\begin{tabular}{llrrrrrr}\toprule",
       r"Univers & Portefeuille & $N$ & Sharpe IS & Sharpe OOS & Rdt OOS & Vol.\ OOS & Drawdown \\ \midrule"]
    for u in ["75 titres","57 liquides"]:
        vbest=nr[(nr.Univers==u)&(nr.Objectif==obj)&(nr.Methode.str.contains('validation'))].iloc[0]
        items=[("Univers complet",row(u,"reference_univers_complet",obj)),
               (f"Top-{int(vbest.N_candidats_retenu)} (validation 2025)",row(u,"top_N_liquidite",obj,vbest.N_candidats_retenu)),
               ("Seuil de poids 1\\pc{}",row(u,"seuil_1pct",obj)),("Seuil de poids 5\\pc{}",row(u,"seuil_5pct",obj)),
               ("Greedy, 20 titres",row(u,"greedy",obj,20)),("Greedy, 10 titres",row(u,"greedy",obj,10)),
               ("Meilleur de 1\\,000 tirages",row(u,"aleatoire_1000x10",obj)),
               ("1/N",row(u,"reference_1_sur_N","aucun")),("Tunindex",row(u,"reference_tunindex","aucun"))]
        for i,(lab,r) in enumerate(items):
            NN='—' if pd.isna(r.N) else str(int(r.N))
            L.append(f"{u if i==0 else ''} & {lab} & {NN} & {n(r.sharpe_IS)} & {n(r.sharpe_OOS)} & {p(r.rendement_OOS)} & {p(r.volatilite_OOS)} & {p(r.drawdown_max_OOS)} \\\\")
        L.append(r"\midrule")
    L[-1]=r"\bottomrule\end{tabular}}"
    L.append(r"\par\smallskip{\footnotesize Drawdown : perte maximale depuis un sommet, sur le test. $N$ : nombre de titres de poids non nul. IS : apprentissage 03/01/2023-31/12/2025 (750 séances) ; OOS : test 02/01/2026-03/11/2026 (209 séances). Sharpe avec $r_f = \ln(1{,}07)$.}")
    L.append(r"\end{table}")
    return '\n'.join(L)
t_sh=table_obj("sharpe","tab:sel-sharpe","Portefeuilles de Sharpe maximal avec sélection de titres : apprentissage 2023-2025, test 2026")
t_var=table_obj("variance","tab:sel-var","Portefeuilles de variance minimale avec sélection de titres : apprentissage 2023-2025, test 2026")
# N retenu
L=[r"\begin{table}[H]\centering\small\caption{$N$ retenu sur les seules données d'apprentissage (objectif Sharpe maximal)}\label{tab:n-retenu}",
   r"\begin{tabular}{llrrrr}\toprule",r"Univers & Méthode et critère & $N$ candidats & $N$ effectif & Sharpe IS & Sharpe OOS \\ \midrule"]
lab={"top_N_liquidite":"Top-N liquidité, critère train","top_N_liquidite (N choisi sur validation 2025)":"Top-N liquidité, validation 2025",
     "greedy":"Greedy (10 ou 20), critère train","seuil_1pct":"Seuil 1\\pc{}","seuil_2pct":"Seuil 2\\pc{}","seuil_5pct":"Seuil 5\\pc{}"}
for u in ["75 titres","57 liquides"]:
    q=nr[(nr.Univers==u)&(nr.Objectif=="sharpe")]
    for i,m in enumerate(lab):
        r=q[q.Methode==m].iloc[0]
        L.append(f"{u if i==0 else ''} & {lab[m]} & {int(r.N_candidats_retenu)} & {int(r.N_retenu_train)} & {n(r.sharpe_IS)} & {n(r.sharpe_OOS)} \\\\")
    L.append(r"\midrule")
L[-1]=r"\bottomrule\end{tabular}\end{table}"
t_nr='\n'.join(L)
# compositions annexe
L=[]
for (u,m,o,nc),x in g[g.Objectif=="sharpe"].groupby(['Univers','Methode','Objectif','N_cible'],sort=False):
    nom={"greedy":"Greedy","aleatoire_1000x10":"Meilleur tirage aléatoire"}[m]
    w=', '.join(f"{a} ({p(b,0)})" for a,b in zip(x.ticker,x.poids))
    L.append(f"\\item \\textbf{{{u}, {nom}, {nc} titres}} (Sharpe IS {n(x.sharpe_IS.iloc[0])}, OOS {n(x.sharpe_OOS.iloc[0])}) : {w}.")
t_comp="\\begin{itemize}\n"+'\n'.join(L)+"\n\\end{itemize}"
(A / 'tab_sel_sharpe.tex').write_text(t_sh); (A / 'tab_sel_var.tex').write_text(t_var); (A / 'tab_n_retenu.tex').write_text(t_nr)
(A / 'tab_compositions.tex').write_text(t_comp)
print('tableaux écrits dans', A)
