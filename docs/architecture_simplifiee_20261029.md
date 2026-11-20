> **Historique : remplacé par [l’architecture active du 30 octobre](architecture_stm32_average_20261030.md). Les moyennes analogiques et le rail négatif décrits ci-dessous ont été retirés.**

# Architecture active — 29 octobre 2026

356 composants, dont 43 circuits integres. Revision precedente : 385 composants et 54 circuits integres. Les schemas KiCad sont la source electrique ; le PCB experimental et le firmware restent hors de cette modification.

La chaine de commande et d armement utilise cinq boitiers logiques U47/U53/U58/U74/U75, au lieu de treize avant simplification en comptant l ancien AND U3. U27 reste le pilote logique 5 V vers l amplificateur. Quatre OR RF individuels sont regroupes dans U76 SN74LVC32ADR.

## Chemin de decision

U75A valide CONFIG_VALID et le repos des commandes de seuils DAC_CS_N, DAC_AVG_CS_N, DAC_LDAC_N. U74 rassemble huit conditions : PWR5_OK, HW_SUPPLY_OK, WD_OK, AVG_A_OK, AVG_B_OK, HW_CAL_OK, OV_OK, CONFIG_OK. U53F inverse sa sortie pour former CLEAR_N.

CLEAR_N efface U58 de maniere asynchrone. U58 ne peut etre arme que par un nouveau front de HW_ACK, issu du bouton SW2, avec HW_MASTER_D haut. Ce dernier exige Out bas, RF_PRESENT bas et la sortie GATE constatee basse. Une seule memoire materielle suffit ; le second verrou U25 et son armement logiciel sont retires.

U75B produit Blanking = ARMED & Out & WD_OK & CLEAR_N. U27 produit la commande GATE 5 V = TXgateIn & Blanking. Le nom historique Blanking est donc une autorisation active a un, pas une demande d arret active a un. Q1 et les contacts SSR restent commandes par ARMED.

## Protections et mesures conservees

- Comparaison instantanee RF de J1 et J2, avec seuils haut/bas bornes.
- Deux chaines completes et distinctes de puissance moyenne J1 : U8/U59/R140-C128/U61/U51/U60 et U67/U70/R162-C151/U71/U68/U69. Chaque filtre garde tau = 1 Mohm x 10 uF = 10 s nominales. La moyenne est exponentielle ; ce n est pas une fenetre rectangulaire sur les dix dernieres secondes.
- Watchdog a fenetre U43, arret SW1, surveillances d alimentation/reference et du rail negatif, interlock calibration J17.
- Detection de presence RF et interdiction d armer pendant une activite RF ou GATE constatee.
- ADC MCP3208 huit voies, les RMS directs vers le STM32 et les retours GATE.
- Pas de temporisateur materiel de duree du tir : cette fonction reste du ressort du futur firmware.

Les detecteurs, diviseurs de seuil, calibrations et filtres de mesure conserves gardent leurs valeurs. Le retrait des branches paralleles de relecture modifie la charge transitoire des seuils ; leur temps d etablissement devra etre mesure avant de fixer la sequence firmware. La fusion des portes RF ne rend pas les chaines de decision independantes de la logique finale commune.

## Changements d interface

J5/7 et J9/5 portent RESERVED_RESET, avec rappel bas R5. Une impulsion sur ces broches ne rearme plus la carte. Le rearmement se fait au bouton SW2 apres stabilisation et validation des seuils, puis au repos apres chaque defaut ou modification de seuil.

J5/13, J5/15, J9/15, J16/3 et J16/4 sont non connectes. Les quatre relectures de seuils redondantes sont remplacees par les mesures deja presentes sur CH2..CH5 du MCP3208. J16/1 reste le chip-select des DAC de moyenne ; J16/5 garde OV2_TRIP_MON. Les GPIO du faisceau devront etre adaptes lors du developpement firmware ; aucun firmware n est modifie ici.

## Guide de lecture et mise en page

Les six feuilles actives disposent maintenant d un [guide illustre consultable](../archives/nettoyage_20261103/output/guide_carte/index.html), avec 62 groupes et une recherche par repere. Le [guide PDF](../archives/nettoyage_20261103/output/guide_carte/guide_illustre_carte.pdf) contient les memes explications et images encadrees. Les 356 composants physiques et les 386 unites de symbole sont tous couverts.

La remise en page conserve exactement le graphe de connexions, les valeurs, les references de bibliotheque et les empreintes. La commande Q1 et ses composants locaux sont regroupes avec les relais sur la feuille interface ampli. Les feuilles RMS, acquisition, securite et interface sont compactees ; les liaisons entre etages logiques voisins sont rendues explicites. Voir la [verification de cette mise en page](../archives/nettoyage_20261103/output/guide_carte/verification.json).

## Documents et preuves

- [Schemas PDF compactes](../archives/nettoyage_20261103/output/guide_carte/schemas_compacts.pdf).
- [Nomenclature active](../archives/nettoyage_20261103/output/simplification_20261029/nomenclature.csv).
- [Rapport et resultats](../archives/nettoyage_20261103/output/simplification_20261029/RAPPORT.md).
- [Verifications de connexions et de logique](../archives/nettoyage_20261103/output/simplification_20261029/verification.json).

La sauvegarde native precedente est dans archives/before_simplification_20261029. Les scripts historiques de generation ou de mise en page ne doivent pas etre relances sur cette revision. Cette revision n est pas une qualification medicale ; les defauts communs et le comportement lors d alimentations partielles restent a traiter lors de la validation materielle.
