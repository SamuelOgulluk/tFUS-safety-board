# Relecture complète de la carte avant fabrication (2026-11-06)

Périmètre : schéma (9 feuilles), PCB `board_safety.kicad_pcb`, lien schéma↔PCB, diagramme fonctionnel. Contrôles automatiques + lecture ciblée. **Ce n'est pas un audit de chaque broche de chaque circuit intégré par rapport à sa fiche technique** ; la revue des fiches a été faite aux revues précédentes (`revue_schemas_20261026.md`, `audit_avant_routage_20261103.md`).

## Contrôles automatiques
| Contrôle | Résultat |
|---|---|
| ERC (toutes feuilles) | 0 erreur, 2 avertissements : broche GNDISO de U86 et U89 non reliée à GND (**voulu**, masse isolée des pilotes) |
| Netlist | 381 composants, 275 nets ; aucun net à un seul nœud ; broches non reliées = uniquement des NC déclarées (Nucleo, ADL5511, portes à sortie inutilisée) |
| Parité schéma ↔ PCB | 0 différence |
| Routage (DRC) | 0 non-routé ; 14 isolations 0,15 mm sur U77/U79 ; 10 `copper_edge_clearance` sur les SMA de bord ; 1 trou 0,2 mm (U17, via thermique) ; avertissements de sérigraphie |
| Distances HV | min ≈ 1,35 mm, rien sous 1,25 mm (cible 2,5 mm non atteinte partout) |
| Plans de masse | GND en cuivre plein sur F.Cu et B.Cu, 70 vias de couture |
| Épaisseur de carte | 1,6 mm (compatible SMA de bord) |

## Lecture de la logique de sécurité (vérifiée sur la netlist)
- Blanking = ARMED ET Out ET WD_OK ET CLEAR_N (U75B) ; U27 force TXgateOut à 0 quand Blanking est bas ; Blanking commande aussi la coupure transducteur (U92, U95, U27, R183, D5).
- CLEAR_N = ET de 8 conditions : PWR5_OK, HW_SUPPLY_OK, WD_OK, GAIN_J1_OK, GAIN_J2_OK, TRX_CUT_OK, OV_OK, CONFIG_OK (U74, 8 entrées, vérifié). Une seule à 0 désarme (U58).
- Boucle E-stop CH1 (J18) : si le câble est coupé, l'entrée de U81 passe à 0 et STOP_N est tiré à 0 (sûr par défaut). CH2 (J19) est en série avec la commande du relais statique, sans logique.
- STOP_N : SW1, U81, supervisions U18, U63, U64, U65 et protections U83/U84/U85.
- Cohérence avec le diagramme : le diagramme précédent annonçait « 7 conditions » alors que U74 en a 8 (TRX_CUT_OK) : corrigé dans la nouvelle version.

## Observations sur le routage (non bloquantes, à décider)
1. **Découplage éloigné** : 10 broches d'alimentation avec condensateur à 6–9,4 mm (U76 à 9,4 mm ; U53 à 9,2 mm ; U78 à 7,2–9,1 mm ; U43 à 7,1–8,1 mm ; U33, U17 à 6,2 mm ; U75 à 6,0 mm). U76 est la porte OU des sorties de comparateurs : c'est la plus sensible. Les plans de masse aident, mais un 100 nF au plus près de U76, U53 et U78 serait prudent.
2. **Pistes d'alimentation fines** : +12 V en 0,3 mm sur 12 mm, +6,5 V en 0,3 mm sur ~30 mm, +5 V en 0,2 mm sur 4 mm (près de U17). Chutes calculées < 15 mV aux courants attendus : acceptable, aucune action nécessaire.
3. **D7 loin de la grille de Q3** (14 mm) : voir `hv_copie_20261106/zeners_grille/LISEZ_MOI.md`.
4. **Distances HV** : 1,35 mm minimum, au-dessus du minimum de géométrie mais sous la cible de 2,5 mm. La tenue réelle dépend de la tension, de l'humidité et de la propreté : à valider avec l'usage.

## Risques déjà documentés qui restent ouverts
MOSFET série en 600 V (pic 428 V), tension max du transducteur à confirmer (270 V à la remise en service), défaut MOSFET série en court-circuit sans relais de secours, absence de contrôle de passage réel de la voie, voir `simulation_coupure_pire_cas_20261106.md` et `anticipation_problemes_20261106.md`.

## Ce qui n'a pas pu être vérifié
Comportement réel des circuits (aucun banc), chaque fiche technique broche par broche, thermique, CEM, mécanique réelle (hauteur sous la Nucleo, accès aux bornes). Voir la checklist de banc : `checklist_banc_20261106.md`.

## Mise a jour (apres les modifications du jour)
Etat actuel : ERC 0 erreur (5 avertissements : 3 « hors grille » C191 a C193, 2 GNDISO voulus) ; DRC avec parite 0 probleme, 0 non-route ; erreurs de fabrication connues inchangees (14 isolations 0,15 mm U77/U79, 10 bords SMA, 1 trou 0,2 mm, serigraphie) ; HV sans paire sous 1,25 mm.
- **Ajouts verifies** : 7 trous de fixation (H4 a H7 cote droit), plan de masse B.Cu seul, 3 condensateurs de decouplage (C191 a C193), zeners de grille D7/D8 (18 V), protection d'entree 12 V (F1 PTC, D9 TVS 15 V, Q6 anti-inversion, R186) et zener D10 (15 V) sur la grille de Q6.
- **Defaut trouve et corrige** : sur une surtension d'entree ecretee a 24 V, la grille de Q6 (Vgs max +-20 V) pouvait voir environ -24 V ; D10 limite Vgs a -15 V.
- **Reste ouvert** : MOSFET serie en 600 V (pic 428 V simule), tension max du transducteur (~270 V a la remise en service), protection ESD des autres connecteurs, segments hors 45 degres, validation sur banc (`checklist_banc_20261106.md`).
