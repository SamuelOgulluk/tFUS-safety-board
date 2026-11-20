> Revision active du 29 octobre 2026 : [architecture simplifiee](architecture_simplifiee_20261029.md), 356 composants, 43 circuits integres. Une seule memoire ARMED, rearmement au bouton ; les anciennes commandes Reset/ARM et relectures paralleles ne s appliquent plus. Les sections datees ci-dessous sont historiques.

# STM32 et interface J5 du prototype SAR

**Montage superposé ajouté le 20 octobre 2026 :** la Nucleo s'enfiche désormais sur J14/J15, avec trois fixations M2. J5 reste un accès de service DNP. Voir [montage_nucleo_superpose.md](montage_nucleo_superpose.md) pour la mécanique, l'alimentation et le brochage actuel ; les instructions historiques de faisceau ci-dessous ne décrivent plus le montage retenu.

**Brochage live mis à jour le 16 octobre :** voir [commande_stm32_tomco.md](commande_stm32_tomco.md). Les réserves ADC/SPI/timers sont maintenant partiellement utilisées, uCTest devient CONFIG_VALID et Reset devient ARM sur front positif. Les affectations historiques ci-dessous ne doivent pas être utilisées seules pour construire le faisceau.

Date : 14 octobre 2026. Choix retenu pour le prototype, à appliquer au schéma avant routage. Aucun achat effectué et aucun schéma KiCad modifié par cette note.

## Carte retenue

Acheter une **STMicroelectronics NUCLEO-F401RE** complète, avec son programmateur ST-LINK intégré. Le STM32F401RE possède un ADC 12 bits, des timers et des interfaces série. Deux entrées ADC permettent de lire les tensions RMS des ADL5511 ; les GPIO assurent WD, Out, Reset et uCTest. Le choix convient à cette interface SAR, sous réserve de définir cadence, filtrage et firmware. Il ne remplace pas automatiquement le candidat STM32G4 de l'architecture SAFETY2 plus large.

Prix observé chez DigiKey : **19,07 USD à l'unité**, 2 061 unités affichées en stock. Référence distributeur **497-14360-ND**. Taxes, transport et éventuels droits exclus ; stock et prix à revérifier au moment de commander.

La NUCLEO-G431RB a aussi été examinée : 20,13 USD, mais zéro stock chez DigiKey et rupture à la boutique ST lors de la consultation. Le F401RE est retenu pour sa disponibilité vérifiée et son adéquation aux signaux présents.

## Ce qu'il faut mettre dans KiCad pour J5

- Symbole : **`Connector_Generic:Conn_02x16_Odd_Even`**.
- Valeur : **`STM32_Interface_NUCLEO_F401RE`**.
- Empreinte : **`Connector_PinHeader_2.54mm:PinHeader_2x16_P2.54mm_Vertical`**.
- Composant physique : barrette mâle droite traversante, 2 rangées de 16 contacts, pas et écartement des rangées 2,54 mm. Acheter une barrette dont le dessin mécanique correspond à l'empreinte.
- Liaison : faisceau femelle côté J5 vers les contacts identifiés de la Nucleo ; montage de la Nucleo séparé, sur entretoises. Repérer le contact 1 et fixer le faisceau mécaniquement. Les fils de prototypage servent au banc ; prévoir une connexion retenue mécaniquement pour le boîtier.

Le symbole et l'empreinte existent dans la bibliothèque KiCad 10 installée. Cette empreinte est celle du connecteur de notre PCB, pas celle de la carte Nucleo. Il faut remplacer le J5 à 50 contacts et recâbler les nets suivant cette nouvelle affectation : affecter simplement une empreinte à l'ancien symbole ne suffit pas.

## Affectation proposée des 32 contacts

### Migration depuis le J5 du schéma SAR original

Les anciens numéros identifient les contacts d'un autre module. On conserve la fonction électrique, pas le numéro. Supprimer les trois parties de l'ancien symbole J5 et placer un seul Conn_02x16_Odd_Even ; refaire ses connexions comme suit :

- Ancien 11, WD -> nouveau 5.
- Ancien 12, Out -> nouveau 6.
- Ancien 13, Reset -> nouveau 7.
- Ancien 18, uCTest -> nouveau 8.
- Ancien 23, Analog2 -> nouveau 4, après conditionnement pour l'ADC.
- Ancien 24, Analog1 -> nouveau 2, après conditionnement pour l'ADC.
- Ancien 42, +5V -> nouveau 11.
- Ancien 44, TX -> nouveau 9.
- Ancien 45, RX -> nouveau 10.
- Anciens 20, 22 et 41, GND -> net commun GND ; nouveaux 1, 3, 12, 14, 16 et 32 sur ce même net.

Les autres contacts de l'ancien J5 sont sans connexion dans le schéma de référence : ils ne se reportent pas automatiquement sur le nouveau connecteur. Les contacts 13 à 32 du nouveau J5 ont les fonctions d'extension ci-dessous ; leurs numéros n'ont aucun rapport avec les anciens contacts de mêmes numéros.

Pour câbler dans KiCad, tirer un court fil depuis chaque broche de J5 et y poser une étiquette de net correspondant à la destination. Une étiquette de même nom sur les deux extrémités d'une même feuille établit la connexion sans long fil traversant le schéma. Utiliser des étiquettes globales si les connexions traversent plusieurs feuilles. Ne pas confondre texte libre et étiquette électrique.

Pour les mesures, nommer les sorties de conditionnement `Analog1_ADC` et `Analog2_ADC`, puis utiliser ces noms sur J5/2 et J5/4. Les nets `Analog1` et `Analog2` d'origine arrivent en amont de ce conditionnement. Les broches des ADL5511 ne doivent donc pas être simplement reliées à l'ADC par une étiquette commune avant vérification des niveaux.

### Câblage du nouveau connecteur vers la Nucleo

Les numéros ci-dessous sont ceux du **nouveau J5**, pas ceux de l'ancien module. Les affectations de fonctions sont notre choix de conception ; les positions Nucleo viennent d'UM1724, tables 16 et 29. La version 32 contacts remplace les propositions précédentes de 12 et 20 contacts, pour répondre à la demande de capteurs futurs.

1. GND -> CN6/6.
2. Analog1, sortie RMS U8 conditionnée -> A0, PA0, CN8/1.
3. GND -> CN6/7.
4. Analog2, sortie RMS U9 conditionnée -> A1, PA1, CN8/2.
5. WD, sortie MCU -> D6, PB10, CN9/7.
6. Out, sortie MCU -> D4, PB5, CN9/5.
7. Reset, sortie MCU vers logique 555 -> D5, PB4, CN9/6.
8. uCTest, sortie MCU -> D9, PC7, CN5/2.
9. TX, sortie MCU -> D8, PA9, CN5/1 ; USART1_TX, AF7.
10. RX, entrée MCU -> D2, PA10, CN9/3 ; USART1_RX, AF7.
11. +5V de la carte SAR -> E5V, CN7/6.
12. GND -> CN7/20.
13. ADC_EXT1 -> PA4, CN7/32 ; ADC1_IN4.
14. GND -> CN7/22.
15. ADC_EXT2 -> PB0, CN7/34 ; ADC1_IN8.
16. GND -> CN10/9.
17. ADC_EXT3 -> PC1, CN7/36 ; ADC1_IN11, routage PC1 par défaut à vérifier.
18. ADC_EXT4 -> PC0, CN7/38 ; ADC1_IN10, routage PC0 par défaut à vérifier.
19. I2C1_SDA -> PB9, CN10/5 ; AF4.
20. I2C1_SCL -> PB8, CN10/3 ; AF4.
21. SPI2_SCK -> PB13, CN10/30 ; AF5.
22. SPI2_MISO -> PB14, CN10/28 ; AF5.
23. SPI2_MOSI -> PB15, CN10/26 ; AF5.
24. SPI2_CS -> PB12, CN10/16 ; commande par GPIO.
25. TIMER_EXT1 -> PA8, CN10/23 ; TIM1_CH1, AF1.
26. TIMER_EXT2 -> PC6, CN10/4 ; TIM3_CH1, AF2.
27. TIMER_EXT3 -> PC8, CN10/2 ; TIM3_CH3, AF2.
28. TIMER_EXT4 -> PC9, CN10/1 ; TIM3_CH4, AF2.
29. GPIO_EXT1 -> PC2, CN7/35 ; utilisable aussi en ADC1_IN12.
30. GPIO_EXT2 -> PC3, CN7/37 ; utilisable aussi en ADC1_IN13.
31. 3V3_NUCLEO -> CN7/16 ; sortie vers petits capteurs, avec budget de courant à vérifier.
32. GND -> CN7/8.

Les contacts d'extension doivent réellement être câblés à la Nucleo et accessibles via une petite carte de distribution ou des points de connexion sur le PCB. Un grand connecteur avec des contacts laissés en l'air ne rendrait pas l'ajout de capteurs possible. Ne pas mettre la sortie 3V3_NUCLEO en parallèle avec le régulateur 3,3 V SAR.

## Capteurs futurs et temporisation

Cette réserve prévoit quatre voies analogiques supplémentaires, deux GPIO également compatibles ADC, un bus I2C, un bus SPI et quatre signaux de timers. L'I2C peut desservir plusieurs capteurs à adresses distinctes : le nombre de contacts n'est pas le nombre maximal de capteurs. Prévoir des résistances de rappel à 3,3 V pour l'I2C, en tenant compte de celles déjà présentes sur les modules.

Les timers sont des périphériques internes du STM32. Ils mesurent une durée, comptent des événements ou génèrent des impulsions via les contacts réservés, après configuration du firmware. Les canaux TIM3 partagent leur compteur et leur base de temps ; ce ne sont pas trois timers indépendants. uCTest occupe déjà PC7/TIM3_CH2. Une fonction GPIO et sa fonction alternative ne s'utilisent pas simultanément.

Pour un capteur de tension sur une ligne RF 50 ohms, ajouter un module de prélèvement/atténuation et de détection ou un convertisseur dédié adapté à la bande. Ne jamais relier le coaxial de puissance directement à J5. Une entrée ADC MCU n'est pas une terminaison RF 50 ohms. Sur une charge résistive de 50 ohms, P = Vrms² / 50 ; sur une ligne avec réflexion, une mesure de tension seule ne sépare pas puissances incidente et réfléchie. Préciser le point et la grandeur mesurée avant de choisir le capteur.

Ces voies servent à recevoir des tensions conditionnées ou des données de modules externes. L'ADC interne est partagé entre les canaux, donc les lectures ne sont pas simultanées. La capture directe de RF à 2 MHz ou des mesures V/I simultanées peuvent nécessiter un ADC externe ; le bus SPI réservé ouvre cette possibilité, sous réserve du débit réel. Les fonctions de coupure matérielle rapide doivent avoir leur propre chemin dimensionné et vérifié.

Le signal Reset ici commande le verrouillage externe ; **ne pas le raccorder à NRST** de la Nucleo. Les noms Analog1/Analog2 désignent les tensions de mesure après détection RMS ; J1/J2 restent les entrées RF.

## Alimentation et adaptations à effectuer

Alimentation Nucleo par E5V : 4,75 à 5,25 V ; JP5 sur 2-3, JP1 retiré. Alimenter E5V avant de brancher l'USB de programmation. Ne pas relier les sorties 3,3 V des deux cartes. Le courant Nucleo doit être ajouté au budget du régulateur 5 V SAR et à sa dissipation thermique ; ce budget n'est pas encore vérifié.

Utiliser USART1 pour J3, afin de garder USART2 disponible pour le port virtuel ST-LINK. TX/RX sont des signaux logiques 3,3 V. Si J3 doit recevoir du RS-232, ajouter un transceiver adapté : un DB9 ne fait pas la conversion de niveaux.

Les ADL5511 sont alimentés en 5 V. **Ne pas supposer que VRMS peut être connecté directement à l'ADC 3,3 V** : déterminer sa plage maximale, puis dimensionner atténuation, protection et éventuel buffer pour rester dans la plage ADC, y compris lors des séquences d'alimentation. Les valeurs de ce conditionnement restent à calculer. Vérifier aussi les seuils d'entrée ADM8316, 74LVC1G08 et 555 pour les commandes 3,3 V.

Le firmware doit maintenir Out et Reset dans l'état inhibant au démarrage, ne produire WD qu'après les contrôles nécessaires, étalonner les mesures et tester perte d'alimentation, déconnexion du câble et blocage logiciel. Le schéma d'origine comporte des résistances de rappel ; confirmer leur présence et l'état de coupure réel. Le timing de coupure et le comportement de réarmement doivent être mesurés sur banc. Le choix de carte ne valide pas ces performances.

## Sources consultées

- [DigiKey : NUCLEO-F401RE, prix et stock](https://www.digikey.com/en/products/detail/stmicroelectronics/NUCLEO-F401RE/4695525).
- [ST : STM32F401RE, caractéristiques](https://www.st.com/en/microcontrollers-microprocessors/stm32f401re.html).
- [ST : UM1724, manuel Nucleo MB1136](https://www.st.com/resource/en/user_manual/um1724-stm32-nucleo64-boards-mb1136-stmicroelectronics.pdf), alimentation section 7.5.2, connecteurs tables 16 et 29, USART section 7.10.
- [ST : fiche STM32F401RE, ADC et fonctions alternatives USART1](https://www.st.com/resource/en/datasheet/stm32f401re.pdf).
- [Analog Devices : ADL5511](https://www.analog.com/media/en/technical-documentation/data-sheets/ADL5511.pdf).
- [DigiKey : G431RB, rupture observée](https://www.digikey.com/en/products/detail/stmicroelectronics/NUCLEO-G431RB/10231584) et [boutique ST](https://estore.st.com/en/nucleo-g431rb-cpn.html).
- Schéma SAR d'origine conservé dans `output/pdf/SAR_Power_Monitor_Rev004_annote.pdf` : fonctions de l'ancien J5. Le brochage proposé ici constitue une adaptation, pas une identification du module d'origine.
