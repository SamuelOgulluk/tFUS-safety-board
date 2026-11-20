# Audit avant routage — 3 novembre 2026

Fichiers lus seulement (PCB non modifié). Sorties : `output/audit_20261103/` (erc.json, net.xml, drc.json).

## Résultats mesurés
- ERC configuré : 0 violation. 308 composants, 0 référence en double, 0 composant sans empreinte, 0 réseau à un seul nœud.
- Parité schéma/PCB : 6 conflits, tous sur C158 (+5V/GND), C159 et C160 (+3.3V/GND). Le schéma a été modifié à 11:30 (les 3 condensateurs sont inversés) et le PCB ne l'a pas suivi. Sans effet électrique (condensateurs non polarisés), à résoudre par « Mettre à jour le PCB depuis le schéma ».
- Erreur de numérotation KiCad : 14 symboles d'alimentation (#PWR…) portent la même référence sur deux feuilles (interverrouillage/monitoring_adc : 9 ; board_safety/monitoring_adc : 5). Outils > Annoter les symboles les corrige. Sans effet sur la netlist.
- DRC (PCB non routé, placement en cours) : 499 liaisons non routées, 60 recouvrements de courtyards, 40 « shorting_items », 46 clearance : tous liés au placement incomplet.
- Points DRC à traiter au placement : J3 et J8 (DE9) se chevauchent (hole_to_hole x7) ; trou de H2 trop près du pad 5 de U14 ; vias thermiques 0,2 mm de U17 (DAC80504) sous le minimum 0,3 mm de la règle du projet (à aligner sur la capacité du fabricant).

## Ce qui n'a PAS pu être vérifié
- Brochage broche par broche de chaque circuit intégré contre sa fiche technique : fait pour ADL5511, Nucleo, relais, DAC, comparateurs ; non refait ici pour les 43 CI.
- Stock chez le distributeur approuvé MGH (Mouser/DigiKey bloqués au robot), BAT54HT1G, TPS3808 (rupture jusqu'en 2027).
- Empreintes ↔ pièces réelles : DE9 Würth (2,77 x 2,84 mm, 25 mm), supports Nucleo 2x19, BNC 031-5539 (carte/panneau), atténuateur, Finder 34.81 (polarité 11/14), TSR 0.5-2465.
- Comportement de l'ADL5511 à 0,2–2 MHz (caractérisé seulement ≥ 100 MHz), VSWR < 1,2 du coupleur avec le transducteur, impédance de l'entrée GATE du Tomco.
- Fonctionnement réel : aucun banc, aucune calibration.

## Suite : audit fiches techniques et stocks (3 novembre, après-midi)

Brochage lu sur fiche technique (numéros de broches, tensions, logique), sans erreur bloquante : OPA810, TLV3502, TMUX1136, DAC80504, REF3025/3030, MCP6004, MCP3208, TPS3808, TPS3430, TPS3702, TPS3700, TPS7A2601, UA78M33, TSR 0.5-2465, LTC6993, 74LVC1G175/G07, AHCT1G08/G14, LVC2G17/2G86, LVC32, HC74/32/14/21, CD74HC30, relais statiques Finder 34.81, AO3400A. Non vérifié sur fiche : ADL5511 (analog.com ne répond pas ; brochage contrôlé lors d'une passe précédente), 1N4148WS.

Corrigé dans le schéma (tools/fourth_pass_20261103.py, fifth_pass_20261103.py, + U30) :
- U30 REF3030 alimentée en +5 V (elle exigeait 3,2 V mini en entrée, le rail 3,3 V pouvait descendre à 3,13 V).
- R146 499 -> 464 ohm : seuil UV de U63 4,84 V -> 4,74 V (rail 5 V min ~4,88 V).
- R83 68,1k -> 63,4k : seuil de U44 3,16 V -> 2,97 V (UA78M33 : 3,1 à 3,5 V selon température).
- U1 (UA78M33) alimenté depuis le rail 6,5 V (dissipation 8,7 V -> 3,2 V par ampère).
- Remplacements de valeur : D3 BAT54WS-G3-18, Q1 DMN3404L-7, U58 SN74LVC1G175DCKR, U1 UA78M33CDCYR, U46 LTC6993MPS6-2#TRMPBF.

Reste ouvert :
- TPS3808G01 (U18, U44, U45) : en rupture chez Mouser, Newark, TME, DigiKey. Remplaçant possible : TPS3700DDCR (stock Mouser 16 257), mais circuit à refaire (délai RC, diode MR, buffer) et à simuler.
- REF3025AIDBZR (U38) : stock nul partout. Candidat REF3125AIDBZR (Mouser 1 669), brochage SOT-23 à confirmer sur sa fiche avant de changer le symbole.
- Firmware : WD (TPS3430) à frapper toutes les 2,3 à 9,3 ms ; DAC et MCP3208 partagent SPI2 (modes à vérifier).
- Entrées comparateurs RF_CMP/RF2_CMP : signal 5 V (OPA810) via 560 ohm sur des TLV3502 en 3,3 V, hors maximum absolu en cas de forte surcharge (courant limité à 2,5 mA). Pince à diode recommandée.
- Stocks : relevés via oemstrade.com (Mouser/Newark/TME), à revalider sur le site du distributeur à la commande. Tableur : docs/achats/BOM_achat_safety_20261103.xlsx.
- Guide illustré non régénéré depuis ces changements.

## TPS3808 : résolu (tools/sixth_pass_20261103.py)
U18, U44, U45 passent en boîtier WSON-6 2x2 (TPS3808G01QDRVRQ1, DigiKey 224 en stock ; alternative TPS3808G01DRVT, 60). Même circuit, aucun composant passif modifié. Brochage DRV (fiche SBVS050N fig. 5-2) : 1 VDD, 2 SENSE, 3 CT, 4 MR, 5 GND, 6 RESET, pastille thermique à GND. Nouveau symbole RF_Verified:TPS3808G01DRV (géométrie identique, câblage inchangé), empreinte WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm (déjà utilisée pour U7). ERC 0, netlist contrôlée (RESET->PWR5_OK / HW_SUPPLY_OK, MR->STOP_N / +3.3V). Pastille de 0,9 x 1,6 mm à vérifier sur la fiche TI avant fabrication ; soudure à l'air chaud ou au four.
REF3025 : brochage DBZ vérifié sur la fiche SBVS032K rév. K (1 IN, 2 OUT, 3 GND), conforme au schéma. Stock nul actuellement, réapprovisionnement DigiKey annoncé le 5/11/2026 : pièce conservée.

## Corrections après simulation (3 novembre, soir)

Simulation complète (`simulation/ltspice/chain_20261103/`, 145 cas : 129 PASS, 9 FAIL, 7 INFO avant corrections) : coupure sur dépassement validée sur J1 et J2, deux gammes, 200 kHz / 517 kHz / 2 MHz. Seuil réel 0,88 à 0,94 × le seuil programmé, GATE coupé en 0,16 à 0,69 µs à 2 × la limite (< 0,5 µs après le comparateur avec tous les délais numériques × 3). Modèle LTspice fonctionnel : ADL5511 sans modèle fournisseur (comportement 0,2–2 MHz supposé), extinction de l'amplificateur Tomco non simulée.

Corrigé (tools/seventh_pass_20261103.py, eighth_pass_20261103.py ; sauvegarde `archives/before_fix_20261103/`) :
- Contrôle de gamme : le XOR de U79 comparait la demande à la sortie /Q de la bascule U78, pas à la ligne qui pilote la broche SEL du TMUX1136. Nouveau U82 (SN74LVC2G04DBVT, SOT-23-6, + C166 100 nF) relit GAIN_J1_ACT / GAIN_J2_ACT ; ses sorties GAIN_Jx_ACT_N alimentent U79. Sorties /Q de U78 en no-connect. Résultat : ACT bloqué à 0 en cours de tir = coupure en 0,07 µs (RNG-05/06 PASS) ; ACT bloqué avant armement = la carte ne s'arme pas (ARMED et GATE à 0 V). RNG-08/09 restent étiquetés FAIL par le banc de test, qui attend une coupure alors que la carte ne s'arme jamais : état sûr.
- Surtension : D61 BZT52C3V9-13-F sur +3,3 V, D62 BZT52C7V5-7-F sur +6,5 V (SOD-123). Régulateur en court-circuit : la zener conduit, le rail s'effondre, les superviseurs UV coupent GATE. Rien sur la référence 2,5 V (une zener y fuirait). Non simulé.
- Nouvelles valeurs retenues pour le stock Mouser (3/11/2026) : SN74LVC2G04DBVT 6 609 ; BZT52C3V9-13-F 14 340 ; BZT52C7V5-7-F 812. BOM mise à jour (docs/achats/BOM_achat_safety_20261103.xlsx, 114 lignes ; formules non recalculées ici, Excel les calcule à l'ouverture).
- Firmware (firmware/stm32f401, sauvegarde `archives/before_detector_selftest_20261103/`) : nouveau défaut F_DETECTOR (bit 18), contrôle croisé des deux chemins RF. Armé et calme : ADL5511 au-dessus du plancher (5 ms) ou sortie à la masse (sous la moitié de l'offset calibré) = détecteur bloqué. En tir (GATE plein 1 ms) : le chemin ADC voit ≥ 1 W et ≥ la moitié du plafond programmé alors que RF_PRESENT reste bas (3 ms) = chaîne OPA810/comparateurs aveugle. Un ADL bloqué bas reste déjà couvert pour la dose par la borne temps de GATE. 100 202 assertions C PASS (dont 3 nouvelles), builds production/bench/UART1 OK, audit d'interface matérielle OK (la preuve de provenance 20261102 est marquée « superseded » car les sources ont légitimement changé).
- Non couvert, à valider au banc : test d'injection RF avant chaque tir (la carte n'a pas de source d'injection), seuil d'activité RF_PRESENT réel (le contrôle « aveugle » a été pris conservateur), surtension de la référence 2,5 V.

Actions KiCad pour l'utilisateur : « Mettre à jour le PCB depuis le schéma » (U82, C166, D61, D62, C158-C160), puis Outils > Annoter les symboles.
