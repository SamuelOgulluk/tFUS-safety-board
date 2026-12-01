# Carte de sécurité RF

- [Guide actuel : fonctions, images et recherche de composants](output/guide_actuel/index.html).
- [Guide PDF](output/guide_actuel/guide_illustre_carte.pdf) et [schémas PDF](output/guide_actuel/schemas_compacts.pdf).
- [Projet KiCad](hardware/board_safety/board_safety.kicad_pro).
- [Firmware STM32F401RE](firmware/stm32f401/README.md).
- [Nomenclature d’achat](fabrication/achats/BOM_achat_safety_20261102.xlsx).

Le guide du 3 novembre 2026 couvre les sept feuilles, les 57 groupes et les 309 repères de la révision actuelle. Le firmware est développé et compilé ; les calibrations et la qualification sur carte restent à faire.

`hardware/board_safety/` contient les sources KiCad ; `firmware/` le logiciel actif ; `hardware/simulation/` les modèles et essais ; `documentation/` les notes ; `output/` les sorties utiles. Les versions précédentes sont conservées dans `archives/`. Les anciens rapports restent historiques : leurs valeurs et architectures peuvent différer du schéma actuel.

Les caches de compilation peuvent être recréés. Le compilateur portable et les dépendances de tracé utilisées par les scripts de simulation ont été conservés.

Réglage ajouté sur F07 : [RV1 et complément de nomenclature](fabrication/achats/ajustement_F07_20261103.md). La nomenclature d’achat du 2 novembre doit être complétée avec ces changements.


Ajout du 4 novembre 2026 : [coupure transducteur](documentation/coupure_transducteur_20261104.md) (nouvelle feuille KiCad, schéma fonctionnel mis à jour).

Révision du 3 novembre 2026 : [corrections avant routage](documentation/corrections_avant_routage_20261103.md), [alimentation externe et ajouts](fabrication/achats/alimentation_et_ajouts_20261103.md). Guide courant : output/guide_actuel/index.html. Les calculs ne constituent pas une qualification sur banc.
