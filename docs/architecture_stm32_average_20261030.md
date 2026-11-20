> Mise à jour firmware : 290 composants, 36 boîtiers IC et deux gammes RF. Le [firmware F401RE](../firmware/stm32f401/README.md) est implémenté et compilé ; il reste à calibrer, flasher et qualifier sur banc. Les sections de retrait analogique ci-dessous conservent leur contexte historique.

# Architecture active — 30 octobre 2026

276 composants physiques, dont 33 circuits intégrés. Le retrait enlève 80 composants ; le PCB expérimental et le firmware ne sont pas modifiés.

## Mesure et moyenne

Deux ADL5511 subsistent : U8 pour J1 incident et U9 pour J2 réfléchi. Leurs mesures conditionnées passent par U29 et l’ADC MCP3208 U28 ; les copies Analog1_MCU et Analog2_MCU restent accessibles au STM32 via J5/2 et J5/4. Le MCP3208 conserve huit voies : deux RMS, quatre seuils RF et deux alimentations.

Les chaînes de puissance moyenne analogique A/B, les AD734 U59/U70, les filtres R140/C128 et R162/C151, les DAC U60/U69, les comparateurs U51/U68, les amplificateurs U61/U71 et la mesure redondante U67 sont retirés. U62 et C137/C138/C139 sont également retirés : la carte n’utilise plus le rail NEG12.

Les moyennes de puissance sont désormais à implémenter dans le futur firmware STM32. Celui-ci devra calibrer la mesure RMS, calculer une grandeur proportionnelle à son carré, intégrer cette puissance aux échelles de temps retenues et retirer Out en cas de dépassement. Lisser directement la tension RMS ne suffit pas à calculer une moyenne de puissance lorsque l’amplitude varie. Aucun firmware n’est développé ici : cette protection moyenne n’est donc pas opérationnelle à ce stade.

## Protections matérielles restantes

- Détection instantanée RF J1/J2 par OPA810 et fenêtres TLV3502 ; quatre seuils réglés par U17 DAC80504.
- Watchdog à fenêtre U43.
- Surveillance du 12 V, du 5 V, du 3,3 V et de la référence 2,5 V.
- Bouton SW1 de demande d’arrêt ; son câblage normalement ouvert ne détecte pas un fil coupé.
- Contact de validation J17 ; présence RF et retour GATE interdisant l’armement en activité.
- Verrou U58, réarmement physique SW2 au repos et effacement asynchrone sur défaut.
- Pilote GATE U27 et contacts U4/U5 commandés par l’armement.

Un firmware erroné qui entretient un rythme watchdog valide peut désormais aussi manquer un dépassement de puissance moyenne. La protection instantanée ne remplace pas cette limite moyenne. Les retours GATE sont des observations logiques, pas une preuve d’extinction RF.

## Logique et broches modifiées

CONFIG_OK = CONFIG_VALID & DAC_CS_N & DAC_LDAC_N. U75/4 est reliée au +3,3 V.

OV_OK = NOT OV_TRIP, directement par U53A. U47C/D ne participent plus à la décision ; leurs entrées sont fixées à GND et leurs sorties sont non connectées.

CLEAR_N = PWR5_OK & HW_SUPPLY_OK & WD_OK & HW_CAL_OK & OV_OK & CONFIG_OK. U74/4 et /5 sont reliées au +3,3 V.

Blanking = ARMED & Out & WD_OK & CLEAR_N. Blanking haut autorise le passage du GATE. SW2 est toujours nécessaire pour armer au repos. RESERVED_RESET reste réservé.

J16/1 est maintenant non connecté ; J16/5 conserve OV2_TRIP_MON. Les seuils moyens ne sont plus programmés : seules les quatre limites RF matérielles utilisent un DAC.

## Vérifications et documents

La proposition a été construite dans une copie isolée et comparée à la sauvegarde avant application. Les valeurs/empreintes conservées et toutes les partitions de broches hors retrait et broches explicitement modifiées sont identiques. La logique modifiée passe 1 024 combinaisons. Le contrôle ERC avec une même configuration de comparaison n’introduit aucune nouvelle anomalie ; le contrôle configuré du projet actif conserve 62 anomalies préexistantes. Il ne permet pas de déclarer cette carte prête à fabriquer.

- [Schémas PDF actuels](../archives/nettoyage_20261103/output/standard_resistors_20261030/schemas_compacts.pdf).
- [Guide illustré actualisé, 48 groupes](../archives/nettoyage_20261103/output/standard_resistors_20261030/index.html).
- [Guide PDF](../archives/nettoyage_20261103/output/standard_resistors_20261030/guide_illustre_carte.pdf).
- [Vérifications électriques](../archives/nettoyage_20261103/output/standard_resistors_20261030/verification.json).
- [ERC du projet actif](../archives/nettoyage_20261103/output/standard_resistors_20261030/erc_active.json).

Les simulations LTspice antérieures et le guide du 29 octobre décrivent l’ancienne architecture avec moyennes analogiques : ils ne valident pas cette révision. Les scripts historiques de génération ne doivent pas être relancés sur les schémas actuels. Le script de retrait produit désormais uniquement une proposition isolée ; son application est conditionnée aux contrôles du graphe et de la logique.

## Valeurs normalisées

Les 101 résistances sont désormais normalisées E24/E96. R138/R139 deviennent 30,9 kΩ / 10,2 kΩ (sortie nominale 4,99647 V), R146 devient 499 Ω (UV +5V nominale 4,84777 V), R152 devient 348 kΩ (OV +12V nominale 14,32 V). Les tolérances de 0,1 % et les empreintes sont conservées. Voir [le relevé des valeurs normalisées](resistances_normalisees_20261030.md). Aucun composant n’est ajouté.
