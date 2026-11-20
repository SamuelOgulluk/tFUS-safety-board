# Protection rapide J2 — ajout du 23 octobre 2026

**État actif après clarification du 23/10/2026 :** limites de durée et budgets de temps ON retirés. Protection instantanée J1/J2 conservée ; moyenne analogique de puissance ~10 s sur J1 seule (U59/U51, seuil U60 sur J16/1). Watchdog et verrouillages conservés. 298 composants. Voir [la description actuelle](puissance_moyenne_10s_20261023.md). Les mentions de temporisateurs/budgets ci-dessous décrivent l’état antérieur.

**État actif après simplification :** J1/J2 utilisent les quatre sorties U17,
avec réseaux de seuil physiquement bornés. U36 et son CS sont supprimés ;
J16/1 est NC et les relectures sont isolées. CH4/5 du MCP3208 suivent J2.
Voir [le schéma simplifié](simplification_hardware_20261023.md) ; les mentions
de deux DAC ci-dessous décrivent la version antérieure.

**Présentation corrigée le 23 octobre :** les fonctions J1, J2 et les deux DAC
sont réunies dans la feuille existante **DETECTION RAPIDE RF**, au format A3.
Les condensateurs de découplage sont raccordés près des broches d'alimentation,
les filtres près des comparateurs et des accès ADC, et les résistances de rappel
près des entrées DAC. Les anciennes feuilles séparées sont conservées dans
`tmp/before_merge_fast_20261023/` et retirées du projet actif.

La feuille active `board_safety/detection_rapide.kicad_sch` ajoute un seuil
d'amplitude absolue au prélèvement réfléchi. Elle est référencée par la page
principale du projet live. J1 doit recevoir le prélèvement incident et J2 le
réfléchi, avec identification des câbles et étalonnage des deux voies.

## Chemin rapide et arrêt

J2/RF_J2 est prélevé avant le détecteur RMS U9, sans modification de sa voie.
C81 (100 nF), R60/R61 (2,2 kΩ, 0,1 %) assurent le couplage AC, l'atténuation
nominale par deux et la polarisation autour de VBIAS_RF = 1,25 V existante.
U32 OPA810 est un suiveur ; R62 = 47 Ω isole sa charge capacitive.
Les deux comparateurs U33 TLV3502 produisent :

- OV2_POS si RF2_CMP > V_OV2_HI ;
- OV2_NEG si RF2_CMP < V_OV2_LO.

U34 réalise leur OU vers OV2_TRIP. L'ancien défaut de J1, issu de U15,
est renommé OV1_TRIP ; U35 réalise OV_TRIP = OV1_TRIP OU OV2_TRIP.
OV_TRIP conserve sa liaison à U21 puis CLEAR_N de U25 : arrêt matériel
asynchrone, GATE inhibée et autorisation SHUTDOWN retirée par la logique
existante. La disparition du défaut ne réarme pas ; un nouveau front ARM est
requis. Le temps réel jusqu'à extinction RF du Tomco reste à mesurer.

La présence RF reste détectée sur J1 uniquement. Le nouveau seuil n'est pas
un calcul de puissance réfléchie/incidente, une mesure de tension totale au
transducteur, ni une mesure acoustique. Les délais de propagation et la largeur
minimale d'impulsion reconnue par toute la chaîne restent à qualifier.

## Réglage des deux tensions

U36 DAC8552IDGKR fournit deux sorties 16 bits : A/broche 4 pour le seuil haut,
B/broche 3 pour le seuil bas. Il utilise la référence externe VREF_2V5 fournie
par U17, et non une seconde référence interne. La charge supplémentaire est
d'environ 40 µA nominalement (entrée de référence 62 kΩ typique) ; vérifier la
référence commune, son découplage et son démarrage avec cette charge.
Dans le symbole embarqué U36, VREF est typée entrée analogique, car la broche
REF de U17 est bidirectionnelle et configurée en source interne.

Les sorties passent par R63/R64 = 100 Ω et C91/C92 = 1 nF C0G 5 %.
R66/R67 = 1 kΩ et C93/C94 = 1 nF C0G 5 % donnent deux accès ADC distincts.
Ces filtres sont couplés : ne pas attribuer au réseau complet la seule constante
de 100 ns du filtre de sortie DAC. Conserver une attente initiale de 2 ms après
la dernière écriture, puis vérifier au banc l'établissement et la précision.

La plage nominale des sorties est 0..2,5 V, avec Vsortie = Vref × code / 65536.
Pour une fenêtre symétrique : V_OV2_HI = VBIAS_RF + A et
V_OV2_LO = VBIAS_RF − A. A est l'amplitude maximale du signal conditionné,
à choisir après étalonnage ; aucune limite en watts n'est fixée par cet ajout.
Vérifier 0 < V_OV2_LO < VBIAS_RF < V_OV2_HI < 2,5 V avec marges d'erreur,
ainsi que la plage commune exploitable des comparateurs et du buffer.

## Raccordement au STM32

Le projet live utilise actuellement J5 comme interface STM32 et ne référence
pas la feuille `support_nucleo.kicad_sch` présente sur disque. Cet ajout conserve
cette organisation : un **faisceau supplémentaire J16** est nécessaire.

- J16/1 : DAC2_CS_N → PB2, CN10/22 ; initialiser à 1 avant activation en sortie.
- J16/2 et J16/6 : GND commune.
- J16/3 : V_OV2_HI_ADC → PC4, CN10/34, ADC1_IN14.
- J16/4 : V_OV2_LO_ADC → PC5, CN10/6, ADC1_IN15.
- J16/5 : OV2_TRIP → PB1, CN10/24, entrée de diagnostic.

Ces GPIO n'étaient pas affectés dans l'interface live. Le MCP3208 conserve
ses huit voies ; les deux nouvelles tensions se relisent sur l'ADC interne du
STM32. Choisir un temps d'acquisition adapté à l'impédance du réseau et à la
précision requise. TP27/28 donnent accès aux seuils, TP29 au signal rapide
conditionné et TP30 à OV2_TRIP.

## Intégration logicielle à réaliser avant usage

U36 partage SPI2_SCK et SPI2_MOSI avec U17 et U28. Il n'a pas de MISO ni de
LDAC externe. Il exige des trames de 24 bits, MSB d'abord, données prises sur
les fronts descendants ; commencer en mode SPI 1 à fréquence conservatrice,
par exemple ≤1 MHz. Vérifier le format du byte de contrôle dans la fiche TI :
ne pas réutiliser les commandes DAC80504. Les sorties sont à zéro au démarrage.

U37 forme DAC_ALL_CS_N = DAC_CS_N ET DAC2_CS_N, qui remplace DAC_CS_N à
l'entrée de qualification de U23. Sélectionner n'importe lequel des deux DAC
désarme donc matériellement. CONFIG_VALID doit rester bas pendant toute la
préparation ; les trois périphériques SPI doivent utiliser un verrou commun.
Changer les paramètres SPI uniquement avec tous les CS hauts et LDAC haut.
Un seul CS peut être actif à la fois.

Programmer et relire les **six** tensions réelles de seuil avant de remonter
CONFIG_VALID, puis produire un nouveau front ARM. U36 ne fournit pas de
relecture série : ses deux tensions doivent être vérifiées par PC4/PC5. Traiter
toute erreur de lecture, saturation, ordre invalide ou configuration incomplète
comme un refus d'armement. Ne pas modifier les seuils pendant un tir.

Le module existant `mcp3208_monitor` vérifie désormais aussi PB2 haut avant
une acquisition et publie OV2_TRIP/PB1 au bit 7 des états ; le logger CSV expose
`ov2_trip`. Il ne programme pas U36 et ne lit pas PC4/PC5. L'application STM32
complète, le pilote du nouveau DAC et la validation des six seuils restent à
intégrer, compiler et tester dans le projet cible ; aucun firmware n'est flashé.

## Vérifications et limites

Instantané avant modification : `tmp/before_j2_fast_trip_20261023/`.
Les 206 composants existants et leurs valeurs/empreintes sont conservés ;
34 composants ajoutés. Deux raccordements existants sont volontairement
modifiés : U15/4 vers OV1_TRIP et U23/3 vers DAC_ALL_CS_N. Tous les autres
groupes de connexions préexistants sont conservés.

`tools/verify_j2_fast_trip.py` contrôle les brochages, les empreintes installées,
la préservation des connexions, 8192 combinaisons de logique depuis la netlist
KiCad et le décodage du nouveau bit de diagnostic.
`tools/verify_hardware_control.py tmp/j2_after.xml` vérifie aussi 1032 scénarios.
ERC : aucune anomalie ajoutée ; les deux erreurs préexistantes RF_FRONT et
RF_BACK (étiquettes isolées sur la page principale) subsistent.

Modification du schéma uniquement : le PCB existant n'est pas synchronisé,
placé ou routé pour ces ajouts. Il faut encore vérifier au banc les niveaux RF,
la directivité du coupleur, les transitoires de début/fin de tir, la stabilité
du buffer et l'effet des deux voies RF sur la polarisation commune,
le bruit et la répétabilité des comparateurs, les alimentations, les erreurs
de seuil, les durées d'impulsions détectables et le délai d'arrêt complet.
Le prélèvement ne doit jamais recevoir directement la RF de puissance.

Sources primaires : [DAC8552, brochage p. 4 et interface p. 13–15](https://www.ti.com/lit/ds/symlink/dac8552.pdf),
[OPA810](https://www.ti.com/lit/ds/symlink/opa810.pdf),
[TLV3502](https://www.ti.com/lit/ds/symlink/tlv3502.pdf),
[UM1724, NUCLEO-F401RE, tableau 29](https://www.st.com/resource/en/user_manual/um1724-stm32-nucleo64-boards-mb1136-stmicroelectronics.pdf).
