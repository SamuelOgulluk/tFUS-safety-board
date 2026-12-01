# Outils du projet

Pour le guide actuel :

- `python hardware/tools/update_guide.py` : exporte les schémas, reconstruit les images et le guide, puis vérifie les liens et la couverture.
- `build_illustrated_guide.py` et `guide_carte_content_current.py` : générateur et descriptions des groupes, sans dépendance aux anciennes versions du contenu.
- `verify_guide.py` : vérifie les empreintes des sources, la couverture des composants, les liens, le texte PDF et les chemins de signaux documentés.

Pour le firmware : voir `firmware/stm32f401/README.md`. Pour la nomenclature : `build_bom_achat_20261102.py` utilise les données conservées dans `output/review_fixes_20261102/`.

Les scripts datés de corrections restent des traces de conception. Ne pas les relancer sur le projet courant sans lire leur contexte : certains réappliquent une ancienne architecture. Les anciens rapports sont archivés ; leurs générateurs peuvent viser leurs anciens chemins.
