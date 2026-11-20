# Revue matérielle du 23 octobre 2026

> **Périmètre clarifié le 26 octobre :** le PCB est une maquette expérimentale, hors périmètre de la revue électrique. Voir la [revue des schémas du 26 octobre](revue_schemas_20261026.md), qui précise les filtres, l'acquisition ADC, les réponses des seuils et corrige l'interprétation de l'impédance d'entrée du LTC1966. Les remarques historiques de fabrication ci-dessous ne sont pas des motifs de rejet du schéma seul.

**Conclusion : conception non libérée pour fabrication ni pour utilisation médicale.** Les calculs et la logique ont été repris depuis une nouvelle netlist des six feuilles actives, avec relecture des fiches fabricants. Des corrections locales sont appliquées ; plusieurs questions de sûreté restent ouvertes. Cette revue documentaire ne constitue ni un essai matériel, ni une qualification du dispositif.

Le coupleur directionnel n'est pas encore choisi, confirmé par l'utilisateur pendant cette revue. Aucun plafond en watts électriques ou acoustiques n'est donc validé. Les durées restent gérées par le futur firmware, conformément à la demande ; aucune limite matérielle de durée n'a été réintroduite.

## Corrections appliquées, sans nouvelle feuille

- C32/C33/C34 : empreintes SOIC-8 remplacées par des condensateurs 0603, conformément aux références d'achat de 100 nF.
- R56/R57 : 100 Ω → 10 kΩ sur les retours GATE vers le STM32. À 100 Ω, une mauvaise configuration du GPIO pouvait imposer un courant de conflit d'environ 33 mA au buffer U31. Le courant de conflit est maintenant inférieur à 0,394 mA pour un écart de 3,9 V et une résistance à −1 %. Le niveau haut nominal du retour, chargé par 100 kΩ, reste 3,00 V. Le circuit matériel lit U31 **avant R57** : aucune résistance supplémentaire n'est placée sur le chemin de protection. Référence du buffer et capacités de sortie vérifiées dans la [fiche SN74LVC2G17](https://www.ti.com/lit/ds/symlink/sn74lvc2g17.pdf).
- Deux anciennes étiquettes RF_FRONT/RF_BACK sans connexion supprimées de mesures_rms.

Les 298 repères, leurs UUID, leurs positions et toutes les connexions électriques sont conservés. Le relevé d'achat et la nomenclature sont synchronisés. Sauvegarde antérieure complète : `tmp/before_medical_audit_20261023/`. Aucun composant de protection nouveau, aucune modification du PCB ou du firmware.

## Points bloquants pour la sûreté

### 1. La chaîne RF doit être dimensionnée avec le coupleur

Les ADL5511 ont une alimentation spécifiée de 4,75 à 5,25 V et une limite absolue d'entrée de +19 dBm / 5,6 V crête-à-crête. Cette limite absolue n'est pas une plage de mesure garantie. Le gain de 1,9 V/V à 900 MHz ne garantit pas la calibration en tFUS. ENBL et VPOS sont reliés au 5 V ; la montée d'alimentation doit aussi respecter l'exigence fabricant de moins de 20 ms dans cette configuration. [Fiche ADL5511, caractéristiques, limites et brochage](https://www.analog.com/media/en/technical-documentation/data-sheets/adl5511.pdf).

Calcul indépendant, avec adaptation idéale :

`P_échantillon(dBm) = 10 log10(1000 × P_ligne(W)) − couplage(dB) − atténuation(dB)`

- 100 W, couplage de 30 dB, sans atténuateur : **+20,00 dBm**, déjà au-dessus de la limite absolue.
- 120 W, 30 dB : **+20,79 dBm**, dépassement de 1,79 dB.
- 120 W, 40 dB : **+10,79 dBm**, marge de 8,21 dB à la limite absolue, avant erreurs et transitoires.

Pour viser par exemple au plus +10 dBm à 120 W, le **minimum réel** de couplage + atténuation doit être ≥40,79 dB, après tolérances. Il faut également vérifier directivité, bande 200 kHz–2 MHz envisagée, adaptation, puissance admissible, câbles et réflexion maximale sur J2. 120 W est une illustration issue de la limitation approximative du TOMCO, pas une borne garantie en panne. Une atténuation trop forte peut rendre les petits seuils imprécis : le choix final et les résistances des plafonds doivent être faits ensemble.

Une entrée RF débranchée ressemble à une puissance nulle. La carte ne diagnostique pas ce défaut de mesure. Elle ne mesure pas directement la pression acoustique ni l'échauffement du patient.

### 2. Le 5 V peut être déclaré valide sous 4,75 V

Pour chaque TPS3808G01 : `Vdéclenchement = VIT × (1 + Rhaut/Rbas) + ISENSE × Rhaut`. La précision garantie sur VIT est **±2 %**, pas la précision typique de 0,5 % présentée pour d'autres variantes. [TPS3808, tableaux 6.5–6.6](https://www.ti.com/lit/ds/symlink/tps3808.pdf).

Avec résistances ±0,5 % effectifs, courant SENSE ±25 nA et VIT ±2 % :

- U18, R19/R20=109 kΩ/10 kΩ : nominal **4,8195 V**, enveloppe **4,6774 à 4,9639 V**.
- U44, 68,1 kΩ/10 kΩ : nominal **3,1631 V**, enveloppe **3,0712 à 3,2563 V**.
- U45, 49,9 kΩ/10 kΩ : nominal **2,4260 V**, enveloppe **2,3565 à 2,4964 V**.

L'enveloppe résistive est une hypothèse d'ingénierie à justifier par les MPN, température et vieillissement retenus. Même avec des résistances parfaites, U18 peut descendre vers 4,723 V. **La supervision ne garantit donc pas l'inhibition avant que les circuits RF sortent de leur plage spécifiée.** U45 peut également laisser fonctionner une référence hors de l'enveloppe ±1,5 % utilisée dans les anciens calculs de seuils.

Le LM78M05 est spécifié jusqu'aux bornes 4,75–5,25 V sur l'ensemble des conditions du tableau fabricant, sans marge supplémentaire pour la chute des pistes ou l'ondulation. [LM78M05, tableau 7.4](https://www.ti.com/lit/ds/symlink/lm78m.pdf). Il faut coordonner régulation et supervision avec leurs bornes garanties. Remplacer seulement une résistance ne résout pas toutes les marges. Les superviseurs actuels ne détectent pas les surtensions. Leurs délais et filtres SENSE ne sont pas nuls : les brèves chutes doivent être testées.

### 3. La moyenne analogique ne couvre pas encore tous les tirs

LTC1966 : facteur de crête normalement limité à 4 ; au-delà, le fabricant décrit une saturation pouvant donner une sortie trop haute **ou trop basse**. Le démarrage et les transitoires doivent aussi être qualifiés. L'impédance de sortie spécifiée est 75–95 kΩ, typique 85 kΩ ; le condensateur ne suffit pas à garantir un modèle dynamique pour toutes les formes d'onde. [LTC1966, tableaux et sections Crest Factor / Settling](https://www.analog.com/media/en/technical-documentation/data-sheets/1966fb.pdf).

Pour une enveloppe rectangulaire idéale avec niveau OFF nul : `CF=1/√D`. À 10 % de rapport cyclique, CF=3,16 ; à 6,25 %, CF=4 ; à 1 %, CF=10. Ce calcul s'applique ici à l'enveloppe présentée à U59, pas directement à la porteuse RF. Les filtres amont et l'offset modifient sa forme réelle. Le comparateur de plage U51B surveille l'amplitude, **pas le facteur de crête**.

Le modèle idéal provisoire donne `τ_puissance≈85 kΩ×100 µF=8,5 s` ; bornes RC **6,75–10,45 s**, avec C ±10 %, avant effets supplémentaires. À 10 s après un échelon, il donne 69,16 % de la puissance finale et 83,16 % de la tension finale. Ce n'est pas une fenêtre glissante de dix secondes. Depuis zéro, le temps théorique de franchissement d'un seuil vaut `−τ ln(1−Pseuil/Pentrée)` : 5,89 s pour 2× le seuil, 20,38 s pour 1,1×. Ces valeurs illustrent le modèle ; elles ne bornent pas le composant réel.

**La protection moyenne reste non qualifiée pour le domaine de tirs demandé.** Il faut établir les profils autorisés, puis démontrer l'absence de sous-estimation ou revoir cette fonction. Aucun changement de temporisation de tir n'est proposé.

### 4. Le seuil moyen est imprécis en bas de plage

Calcul nominal à partir de R133/R134/R135 :

`AVG_J1_LIMIT = 9,34893 mV + 0,0373957 × VDAC`

Avec MCP4921 en gain 1 et référence 2,5 V, la plage nominale est **9,35–102,82 mV**, code maximal 4095. Le gain 2 demande 5 V de sortie alors que l'alimentation vaut 3,3 V : la saturation près du rail **n'est pas un réglage précis à 3,3 V**. L'ancienne valeur 132,8 mV représentait cette hypothèse de saturation, pas la plage linéaire nominale. [MCP4921, gain et swing de sortie](https://ww1.microchip.com/downloads/en/DeviceDoc/22248a.pdf).

Le MCP6562 spécifie ±10 mV d'offset et jusqu'à 5 mV d'hystérésis aux conditions indiquées : déjà **12,5 mV** de décalage possible d'un point de commutation, avant les autres contributions. La précédente marge indicative de 12 mV était insuffisante pour une garantie complète. Le plus petit réglage de 9,35 mV est inférieur à cet ordre d'erreur. [MCP6562, tableau DC](https://ww1.microchip.com/downloads/aemDocuments/documents/MSLD/ProductDocuments/DataSheets/MCP6561-1R-1U-2-4-1.8V-Low-Power-Push-Pull-Output-Comparator-DS20002139E.pdf).

Atténuation de VRMS_J1_RAW vers U59 : 0,180999 à vide, environ 0,180591 avec 8 MΩ d'entrée typiques. L'enveloppe passive précédente de seuil maximal, 145,50 mV, est reproduite sous ses hypothèses ; elle ne comprend pas toutes les erreurs analogiques ni une référence en panne. Précision du comparateur, plage utile et budget d'erreur doivent être repris avec le plafond réel.

### 5. Arrêt d'urgence et défauts simples

SW1 est un bouton local normalement ouvert qui met STOP_N à la masse. Une rupture de sa liaison ne déclenche pas l'arrêt. Il ne faut pas le présenter comme un arrêt d'urgence à rupture surveillée.

**Solution simple déjà permise par la carte :** câbler un arrêt externe à contact normalement fermé **en série dans la boucle J17**, avec la boucle de calibration. L'ouverture ou la rupture d'un fil fait retomber HW_CAL_OK via R104. Il faut choisir le bouton et le faisceau, documenter les deux broches, puis tester ce câblage. Une boucle simple ne détecte pas tous les courts-circuits ou contacts collés.

Exemples de défauts non diagnostiqués : C128 en court-circuit, sortie RMS bloquée à zéro, perte du prélèvement RF, contact de relais collé. Pour C128 court-circuité, AVG_J1_RMS reste bas et U51A peut continuer à autoriser ; U51B ne prouve pas que la moyenne fonctionne. Deux capteurs RMS sur deux directions ne constituent pas deux mesures redondantes de J1. Il manque un contrôle de validité de la mesure ou un autotest adapté aux défauts retenus.

### 6. La coupure doit être vérifiée jusqu'au TOMCO

Sur BT00100-AlphaS-CW, GATE bas impose le blank. La fiche annonce un délai descendant de **500 ns typiques**, et un délai montant de **1 ms typique**. Ce ne sont pas des maxima garantis. Les protections de la carte ne prouvent pas un délai RF complet de quelques nanosecondes. Le mode de génération des impulsions doit tenir compte du délai montant. [Fiche TOMCO du modèle](https://www.tomco.com.au/assets/standard_cw/DS006697C.pdf).

L'interface TOMCO combine PTT et GATE par un OU : un PTT actif peut maintenir l'émission malgré GATE bas. SHUTDOWN, broche 19, possède un rappel interne de 10 kΩ ; il faut le tirer bas pour inhiber. AUX18 vaut environ 4,7 V. Avec R39=1 kΩ, contact ouvert et câblage intact, le niveau calculé est environ 0,427 V. La rupture du fil SHUTDOWN retire ce rappel externe. [Interface parallèle TOMCO, broches 16/18/19/20/21](https://www.tomcorf.com/pdf/interface.pdf).

U5 renvoie un contact lié à ARMED ; **il ne confirme pas l'arrêt réel de l'ampli**. Les deux relais ne constituent pas deux coupures de puissance indépendantes. Retour d'état réel, détection des défauts de câblage et conditions PTT doivent être définis. Les caractéristiques détaillées de la variante Finder 34.81.7.005.7048 restent à obtenir : courant minimal commuté, résistance, fuite, temps d'ouverture et compatibilité DC. La variante 9024 n'est pas substituée.

## Calculs et vérifications favorables, dans leurs limites

- Seuils RF : `VHI=1,164958+0,0890028×VDAC`, `VLO=0,828101+0,0785040×VDAC`, mêmes réseaux sur J2. VBIAS nominal=1,25 V. Les broches GAIN et REFDIV de U17 sont hautes : **gain 2, référence divisée par 2**, donc pleine échelle initiale 2,5 V. Les anciens calculs 0–5 V exigent une autre configuration de registre. [DAC80504, brochage et gains](https://www.ti.com/lit/ds/symlink/dac80504.pdf?ts=1779515188956).
- Les réseaux résistifs bornent les seuils lorsque leurs composants et HW_REF2V5 sont sains. Un plafond physique n'est pas la garantie de conserver la consigne d'un tir après une panne logicielle. Une référence ou résistance défaillante sort des anciennes hypothèses. L'offset TLV3502 maximal de 6,5 mV et l'hystérésis typique de 6 mV ne permettent pas à eux seuls de fixer une marge garantie complète à toute température. [TLV3502](https://www.ti.com/lit/ds/symlink/tlv3502.pdf).
- Les 1536 coins passifs des quatre seuils sont recalculés séparément dans le JSON, avec hypothèses explicites. Un court-circuit interne de l'ADC sur une entrée de lecture peut aussi modifier un seuil à travers R42–R45 : ce défaut matériel ne fait pas partie de l'enveloppe GPIO/DAC précédente. Il faut le traiter dans l'analyse de défauts retenue.
- Filtres ADL nominaux, avant tolérances des résistances internes et des capacités : FLT1 ≈10,05 µs / 15,84 kHz ; FLT2 ≈1,880 µs / 84,65 kHz ; FLT3 ≈2,050 µs / 77,63 kHz ; FLT4 ≈8,808 µs / 18,07 kHz. Le diviseur RMS présente environ 0,671 µs, et le couplage de la voie rapide une coupure nominale de 361,7 Hz. Ces pôles ne garantissent pas l'exactitude énergétique des rafales courtes.
- Recalcul des trois pôles seuil/ADC/lecture STM32 : constantes lentes de 1,010 ms (HI) et 1,009 ms (LO), avec pôles secondaires de 188 et 178 µs. Une enveloppe de stabilisation à une demi-LSB 12 bits après un échelon est de l'ordre de **9,1 ms**, dans ce modèle linéaire nominal. L'ancien chiffre de 110 µs ne s'applique plus aux réseaux bornés actuels.
- Watchdog : fenêtre garantie entre fronts descendants **2,22–9,35 ms** ; défaut tardif au plus **12,65 ms** après le dernier front valide dans les conditions spécifiées, puis délai de coupure matériel/ampli à ajouter. Maintien de défaut WDO de 8,5–11,5 ms. Un heartbeat maintenu par un timer ou un logiciel défaillant peut rester valide : le watchdog ne prouve pas la bonne exécution du programme. [TPS3430, tables et séquences](https://www.ti.com/lit/ds/symlink/tps3430.pdf).
- Les deux RMS continuent vers les buffers U29, le STM32 et U28 MCP3208, **8 voies, 12 bits**. Avec VREF=3 V, 1 LSB=0,7324 mV ; la version C comporte notamment ±2 LSB d'INL. La limite de 100 kéch/s annoncée à 5 V ne doit pas être reprise comme garantie à 3,3 V. Acquisition, multiplexage et repliement du signal pulsé restent à qualifier. [MCP3208](https://ww1.microchip.com/downloads/en/DeviceDoc/21298e.pdf).
- Reconstruction logique indépendante : 1024 combinaisons de défauts, polarités des bascules, inhibition de réarmement lorsque Out ou RF_PRESENT est actif et inhibition pendant configuration vérifiées. Les bascules ont un effacement asynchrone actif bas. [74LVC1G175](https://assets.nexperia.com/documents/data-sheet/74LVC1G175.pdf). Le modèle booléen ne vérifie ni les aléas de propagation, ni la capture de dépassements extrêmement brefs, ni les séquences analogiques de mise sous tension.

## Fabrication, alimentation et interfaces

**Quatre empreintes manifestement incompatibles restent à figer mécaniquement :** J3/J8 ont une empreinte Tag-Connect six points pour des DE9 ; J4 un WSON pour un bornier ; J5 un SOIC-8 pour une interface 32 points. Les propositions d'achat de connecteurs ne valent pas validation mécanique. Le contrôle automatique des numéros de pastilles a porté sur les 298 repères ; il ne remplace pas une comparaison dimensionnelle complète aux plans fabricants.

Le PCB contient **211 empreintes, zéro piste, zéro via, zéro zone** ; 104 repères du schéma courant y manquent et 17 repères sont anciens ou supplémentaires. Il ne représente pas la carte actuelle. Pas de DRC de routage exploitable à ce stade.

À terminer : bilan de courant maximal et thermique avec Nucleo, tolérance du 12 V, cuivre de dissipation et masse RF, découplage, transitoires/ESD des câbles, risque de retour d'alimentation USB/Nucleo/5 V. À titre d'échelle seulement, le régulateur 12→5 V dissipe 0,70 W pour 100 mA, hors courant propre ; 12→3,3 V dissipe 0,435 W pour 50 mA. Ces valeurs ne sont pas un budget de consommation calculé au pire cas. Les paramètres thermiques dépendent du PCB. [UA78M-Q1](https://www.ti.com/lit/ds/symlink/ua78m-q1.pdf).

Le bilan maximal ne peut être fermé avec les informations actuelles : caractéristiques électriques exactes des relais, charge Nucleo retenue, plage ambiante et dissipation du futur PCB manquent encore. Les courants typiques des fiches ne doivent pas être additionnés puis présentés comme des maxima garantis.

J3 expose RX/TX directement ; aucun transceiver RS-232 n'est présent dans cette liaison. Un DE9 ne définit pas le niveau électrique : préciser TTL/3,3 V et l'adaptateur requis, ou ajouter l'interface appropriée avant branchement à une liaison RS-232.

Le condensateur film C128 reste encombrant et proposé avec un MOQ élevé. La résistance de fuite utilisée dans l'estimation ne garantit pas le comportement à chaud/humide du montage complet. Le routage de cette entrée à haute impédance doit être qualifié.

## Vérifications reproductibles et essais à exécuter

Fichiers de preuve : `audit_medical_20261023_calculs.json`, `tmp/audit_medical_after.xml`, `tmp/audit_medical_after_erc.json`, `tmp/medical_audit_local_changes.json`, et `output/audit_medical/schemas_apres_audit.pdf`. Le script `tools/audit_medical.py` recalcule depuis la netlist, enregistre les empreintes SHA-256 des sources et vérifie que les modifications locales n'ont pas changé la connectivité. **ERC final : zéro violation selon les règles configurées**, qui excluent notamment le filtre de compatibilité d'empreinte ; les quatre incompatibilités ci-dessus restent bloquantes. Les anciens scripts portant sur des instantanés ne qualifient pas la révision courante.

Avant libération, les essais doivent avoir des critères chiffrés issus des plafonds physiques et du domaine de fonctionnement retenus :

1. Charge électrique adaptée, sans patient : balayage fréquence/amplitude sur J1/J2, sinus et rafales, calibration coupleur complet, vérification des entrées au niveau maximal et de la directivité.
2. Moyenne : profils de 0,1/1/6,25/10/50/100 % de rapport cyclique et profils réellement prévus, démarrage à froid, reprises après repos, puissance juste sous/au-dessus du seuil, amplitude maximale. Comparer à une mesure de puissance indépendante ; mesurer la sous-estimation et les temps de franchissement.
3. Coupure réelle : mesurer simultanément RF, comparateur, HW_PERMIT, ARMED, GATE et SHUTDOWN, aux températures et alimentations extrêmes. Tester les deux polarités RF, les dépassements très brefs et tous les niveaux de seuil. Établir un délai maximal mesuré et une marge.
4. Injection de défauts : WDI figé/trop rapide/trop lent/maintenu valide avec logiciel bloqué ; GPIO de mesure configurés en sortie ; écritures DAC interrompues ; alimentation STM32 absente ; rampes lentes, chutes et surtensions maîtrisées. Aucun redémarrage automatique après défaut et ACK maintenu.
5. Boucle NF J17 ouverte/fil rompu ; câbles RF et SHUTDOWN débranchés ; PTT actif ; contact collé ; C128 court-circuité ou ouvert ; sortie RMS bloquée ; référence déplacée. Documenter chaque défaut non couvert et sa mesure compensatoire.
6. Après PCB terminé : contrôle des empreintes et pin 1, DRC, continuité, isolation applicable au système, essais thermiques et CEM, puis vérification de la chaîne acoustique réelle.

Pour l'usage médical annoncé, la gestion des risques et les critères d'acceptation doivent porter sur le système complet, avec revue indépendante compétente et essais documentés. [ISO 14971:2019](https://www.iso.org/standard/72704.html) décrit ce processus. L'applicabilité des normes électriques/acoustiques particulières dépend de l'usage prévu ; les limites du diagnostic ne doivent pas être transposées automatiquement à la neuromodulation thérapeutique. Cette revue n'attribue aucune conformité réglementaire.
