# Firmware et hardware — état du 2 novembre 2026

Le firmware STM32F401RE, ses trois images compilées et la procédure sont dans [le dossier STM32](../firmware/stm32f401/README.md). Aucun flash ni émission RF n’a été effectué.

## Corrections appliquées

Seule la feuille `interverrouillage.kicad_sch` a changé : trois symboles d’alimentation raccordent VDD de U63/U64/U65 et C134/C135/C136 au +3,3 V. Cette tension est dans les plages recommandées du [TPS3702](https://www.ti.com/lit/ds/symlink/tps3702.pdf) et du [TPS3700](https://www.ti.com/lit/ds/symlink/tps3700.pdf). Tous les éléments graphiques préexistants, les autres feuilles et le PCB ont été comparés à la sauvegarde et sont identiques. La comparaison des partitions électriques confirme uniquement les trois raccordements attendus. ERC courant : zéro violation avec les règles configurées du projet ; les catégories ignorées restent listées dans le rapport ERC.

Deux défauts de concurrence ont été corrigés dans le firmware : lecture trop ancienne du temps avant récupération du bloc ADC, et effacement possible d’une capture nouvellement arrivée. TIM4 lit désormais seulement les captures en attente, contrôle le dépassement après lecture et laisse les nouveaux drapeaux en attente. Une perte de capture inhibe et impose une reconstitution d’historique. SPI2 est explicitement désactivé pendant les changements de mode. Le comportement des drapeaux et de SPI suit le [manuel ST RM0368, sections 13 et 20](https://www.st.com/resource/en/reference_manual/rm0368-stm32f401xbc-and-stm32f401xde-advanced-armbased-32bit-mcus-stmicroelectronics.pdf).

## Voies analogiques

U28 est un MCP3208, ADC externe 12 bits à huit voies, référencé à 3 V par U30 :

- CH0 : RMS incidente J1 (`RMS_J1_BUFFER`, R40).
- CH1 : RMS réfléchie J2 (`RMS_J2_BUFFER`, R41).
- CH2 et CH3 : seuils haut et bas J1 (`V_OV_HI`, `V_OV_LO`, R42/R43).
- CH4 et CH5 : seuils haut et bas J2 (`V_OV2_HI`, `V_OV2_LO`, R44/R45).
- CH6 : +5 V divisé par deux, buffer U29C, R46.
- CH7 : +3,3 V divisé par deux, buffer U29D, R47.

Le firmware lit une voie MCP3208 par milliseconde, soit un scan nominal de 8 ms. Les voies RMS sont transmises au PC comme codes de diagnostic ; les quatre seuils et les deux rails sont aussi contrôlés dans la logique d’autorisation. Les codes sont identifiés par nom dans `adc_monitor_counts` côté PC. Une lecture ADC ne représente pas une mesure de courant, de température ou de pression acoustique.

ADC1 interne au STM32 reçoit en parallèle les mêmes buffers RMS sur PA0/ADC1_IN0 via R136 et PA1/ADC1_IN1 via R137, aux contacts J5/2 et J5/4. Il acquiert nominalement 200 000 paires par seconde avec DMA ; les conversions sont successives. C’est cette acquisition continue qui alimente le calcul de puissance et des moyennes. Aucun ADC ne suit ici directement la porteuse RF : la chaîne analogique rapide et ses comparateurs assurent la coupure instantanée.

## Compatibilité contrôlée

Les 24 liaisons J5 de `pinmap.csv`, les huit chemins MCP3208, les deux chemins ADC internes, les diviseurs des rails, la référence ADC et la référence interne DAC ont été vérifiés contre un nouvel export des fichiers KiCad actuels. Aucun conflit de broche ni manque de mémoire/périphérique n’a été identifié. Les trois images occupent environ 22 ko de flash et 42 ko de RAM statique, avec 8 ko réservés pour la pile. Les vecteurs d’exception et d’interruption sont raccordés dans les images ARM.

La source d’horloge exigée reste le MCO 8 MHz du ST-LINK de la Nucleo, cœur à 80 MHz. Vérifier la révision, les ponts et le câblage de la NUCLEO-F401RE selon le README. La feuille support_nucleo historique n’est pas dans la hiérarchie active : J5 et le faisceau réel font foi.

Les onze tests Python passent. Le cœur C et les pilotes SPI simulés avaient passé leurs tests avant cette révision et leurs quatre fichiers sources sont inchangés (empreintes comparées). Les nouveaux tests C PC et les sept scénarios Python-vers-C restent bloqués par Windows 4551. Les correctifs de `board.c`/`main.c` sont compilés, mais pas exécutés sur STM32. Les résultats historiques ne valent pas test des interruptions physiques.

## Conditions restantes

La production refuse le profil synthétique fourni. Il faut les mesures de calibration électrique et acoustique, l’incertitude, le domaine valide du transducteur/coupleur et le délai maximal de coupure. Les moyennes électriques et la conversion MI/ISppa/ISpta dépendent de ces données ; le firmware ne mesure ni champ acoustique ni température ni fréquence réelle de l’AWG.

Les temps d’acquisition/traitement, les GATE de 50 µs, les arrêts, le watchdog, les pertes de liaison, les alimentations partielles et les pannes de la chaîne analogique restent à qualifier sur banc selon [ACCEPTATION_BANC.md](../firmware/stm32f401/ACCEPTATION_BANC.md). Zéro ERC et une compilation réussie ne garantissent pas le fonctionnement physique ni l’absence d’une future correction matérielle.

Les preuves et empreintes sont dans `output/firmware_20261102/verification.json`. La sauvegarde matérielle est dans `archives/before_firmware_corrections_20261102`.
