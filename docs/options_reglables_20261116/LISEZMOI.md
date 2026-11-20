# Composants optionnels ajoutés le 16 novembre 2026

Cinq composants DNP (non montés) pour pouvoir ajuster la carte après les mesures, sans refaire de PCB. Tant qu'ils ne sont pas montés, la carte se comporte comme avant. Rien d'existant n'a été déplacé ni modifié : 5 empreintes, 12 pistes et 2 vias ont été ajoutés (comparaison avant/après vérifiée par script).

| Réf. | Feuille | Fonction | Valeur de départ |
|---|---|---|---|
| C202 | detection_rapide | condensateur shunt vers GND sur RF_CMP (entrée des comparateurs J1) | 10 pF 0603 |
| C203 | detection_rapide | idem sur RF2_CMP (comparateur J2) | 10 pF 0603 |
| R195 | coupure_transducteur | charge minimale SER_VH / SER_SRC (alimentation isolée U87) | 3,3 kΩ 1206 |
| R196 | coupure_transducteur | idem SHT_VH / SHT_SRC (U90) | 3,3 kΩ 1206 |
| R197 | coupure_transducteur | idem DUM_VH / DUM_SRC (U100) | 3,3 kΩ 1206 |

Les valeurs sont des points de départ, à choisir après mesure :
- C202/C203 : à monter seulement si le bruit mesuré sur RF_CMP le justifie. Un filtre ralentit la détection : refaire la mesure du délai de coupure après montage.
- R195 à R197 : 3,3 kΩ sous 15 V dissipe environ 70 mW (1206 : 250 mW). À ajuster selon la tension mesurée à faible charge et la charge minimale de la fiche RECOM.

Captures avant/après (schéma et PCB) : `1_C202.png` à `5_R197.png` dans ce dossier. Les éléments ajoutés sont encadrés en rouge (schéma) et en bleu (PCB).

Fichiers modifiés : `detection_rapide.kicad_sch`, `coupure_transducteur.kicad_sch`, `board_safety.kicad_pcb` (plans 3 et 4 recalculés). Sauvegarde avant modification : `docs/archives/avant_options_reglables_20261116/`. Scripts : `tools/add_options_reglables_20261116.py` (schéma), `tools/pcb_options_reglables_20261116.py` (PCB).

Non traité (nécessite une décision de conception, pas un réglage) : les 3 lacunes de la logique de coupure, la tenue HT du transducteur, le shunt de mesure de courant (couperait une piste existante).
