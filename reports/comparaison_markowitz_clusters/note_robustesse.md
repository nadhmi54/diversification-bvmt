# Note de robustesse

Contrôles exécutés par `src/controles_robustesse.py` ; résultats détaillés dans `reports/comparaison_markowitz_clusters/controles_robustesse.csv`.

## Contrôles réussis

- **Anti-look-ahead** : les features, la standardisation, le k-means, les médoïdes, le choix de N et les poids Markowitz sont calculés sur 2023-2025. Remplacer les rendements 2026 par du bruit ne change ni les clusters, ni les médoïdes, ni les poids.
- **Univers liquide** : 57/57 titres sont identiques lorsque la liquidité est calculée sur le train seulement ; les médoïdes et le Sharpe OOS des clusters sont inchangés.
- **Bootstrap** : les intervalles de confiance du Sharpe OOS sont fournis. Ils sont larges (largeur médiane 4.36), ce qui confirme qu'un test de 209 séances ne permet pas de conclure finement.
- **PLTU** : sans PLTU, le portefeuille de clusters des 75 titres remonte de -0.73 à 0.90, mais reste très loin de Markowitz complet (3.89) et de 1/N (4.05). Le singleton aggrave le résultat sans créer à lui seul l'écart.
- **Variante clustering** : répartir 1/3 par cluster sur tous les membres du cluster donne 3.53 sur 75 titres, contre -0.73 pour les médoïdes seuls : la règle « un seul titre par cluster » est le point faible, pas le clustering en lui-même.

## Alertes et limites

- **Biais du survivant** : l'univers est celui des 75 sociétés encore cotées au 03/11/2026 ; 10 sociétés non cotées et 18 titres illiquides sont exclus. Les sociétés radiées depuis 2023 sont absentes ; le rendement moyen est donc vraisemblablement surestimé.
- **Test court** : 209 séances, un seul régime de marché (très haussier en 2026). Les Sharpe annualisés sont instables et ne doivent pas être lus comme une prévision.
- **Taux sans risque** : le classement OOS change lorsque rf passe de ln(1,07) à 0 (classement identique = False). Les écarts entre portefeuilles proches ne sont donc pas robustes au choix du taux sans risque.
- **Turnover** : la synthèse Prompt 3/4 applique les poids sans rééquilibrage (turnover nul). La section Extension A du rapport utilise, elle, un rééquilibrage quotidien ; les deux conventions donnent des conclusions proches mais pas identiques.
- **Frais de transaction absents** : les performances sont brutes.

Ces limites doivent figurer dans la section « Limites » du rapport ; aucune ne remet en cause la conclusion principale : le portefeuille « un titre par cluster » ne bat ni Markowitz complet ni 1/N, et le clustering ne remplace pas la diversification.
