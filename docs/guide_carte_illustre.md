# Guide illustré actuel — 3 novembre 2026

- [Guide HTML avec recherche](../output/guide_actuel/index.html).
- [Guide PDF, 71 pages](../output/guide_actuel/guide_illustre_carte.pdf).
- [Schémas PDF, sept feuilles](../output/guide_actuel/schemas_compacts.pdf).
- [Index des 313 repères et 343 unités de symbole](../output/guide_actuel/index_composants.csv).
- [Couverture et vérifications](../output/guide_actuel/guide_verification.json).

Les 58 groupes sont encadrés sur de nouvelles vues des fichiers KiCad actuels. Les textes couvrent les gammes RF, les seuils, les deux RMS, le pré-régulateur 6,5 V, l’arrêt d’urgence à deux contacts et le support Nucleo. Une section explique le firmware et les huit voies du MCP3208 ainsi que les deux voies internes STM32. L’index PDF a été condensé ; la liste des valeurs reste dans les pages de groupe, l’index CSV et la nomenclature d’achat.

Le compte de 39 circuits intégrés est calculé depuis la netlist, plutôt que repris d’un ancien texte. Les doublons de repères cachés d’alimentation signalés à l’export sont listés dans le rapport ; l’ERC configuré ne rapporte aucune violation. La génération de ce guide ne modifie ni schéma ni PCB. Les coefficients de calibration doivent correspondre au pont RMS actuel à 0,80032 ; les profils synthétiques ne qualifient pas cette révision.

Les anciennes sorties sont regroupées dans [les archives du nettoyage](../archives/nettoyage_20261103/README.md). Les sources de simulation, le compilateur et les images STM32 ont été conservés. Les caches et objets de compilation régénérables sont supprimés.

Pour reconstruire le guide depuis les sources actuelles : `python tools/update_guide.py`, depuis la racine du projet. Les exports, le générateur et le vérificateur sont conservés dans `tools/`.

Réglage ajouté sur F07 : [RV1 et complément de nomenclature](achats/ajustement_F07_20261103.md). La nomenclature d’achat du 2 novembre doit être complétée avec ces changements.
Mise à jour 3 nov. soir : U82 (relecture de la ligne de gamme), zeners D61/D62, TPS3808 en WSON, voir [audit](audit_avant_routage_20261103.md).
