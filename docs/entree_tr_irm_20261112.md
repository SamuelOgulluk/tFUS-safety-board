# Entrée TR de l'IRM (BNC J24) — 12 novembre 2026

**Statut : appliqué.** Sauvegarde avant : `archives/avant_entree_tr_20261112/`. Copie de travail : `hv_copie_20261110/l12/`. Contrôles sur le projet : DRC 0 violation, 0 non relié, 0 écart avec le schéma ; ERC : les 3 avertissements voulus (masses isolées).

## Chaîne
J24 (BNC, TTL 0–5 V, masse `MRI_GND` isolée) → R190 470 Ω → LED de U102 (TLP291), D13 (1N4148WS) en antiparallèle → sortie du phototransistor avec rappel R191 2,2 kΩ à +3,3 V → U103 (74LVC1G14) → `TR_IN` → J15 broche 18 (PB6, TIM4_CH1). Point de test TP34 sur `TR_IN`. Feuille : `support_nucleo.kicad_sch`.

## Carte
Composants dans le coin bas-gauche (J24 au bord gauche, le reste dans une bande libre entre x = 66 et 95 mm). Plans In2 et B.Cu interdits sous le côté IRM (zone de règle `MRI_isolation_keepout`), règle de 1 mm entre les nets IRM (`MRI_SIG`, `MRI_GND`, `TR_LED_A`) et le reste (`board_safety.kicad_dru`). La liaison `TR_IN` vers J15 fait environ 80 mm (F.Cu / In1.Cu). Isolation fonctionnelle, pas une isolation de niveau médical ; le rappel de la masse isolée est assuré par le câble coaxial côté IRM.

## Firmware et PC
Capture de PB6 par TIM4_CH1 (front montant, filtre 3,2 µs, rejet des fronts de moins de 200 µs, file de 16), message spontané 0x83 (`PROTOCOL.md`), `SafetyClient.tr_events()`, ligne « MRI TR » dans la GUI. Information de surveillance seulement. Tests C, Python et intégration passent.

## À mesurer au banc
Retard et gigue du front TR à travers l'optocoupleur (non mesurés), tension d'entrée réelle de la sortie TTL de l'IRM.

## Fabrication
BOM : 102 lignes, 337 pièces CMS, J24 en traversant. Gerber, perçage, netlist IPC, pose, plan d'assemblage, DRC, PDF des couches et du schéma, rendus 3D et zips régénérés. `Layer3_5V_3V3_map.pdf` (carte personnalisée) n'a pas été régénérée.
