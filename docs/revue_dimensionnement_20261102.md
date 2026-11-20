# Revue de dimensionnement — 2 novembre 2026

Revue en lecture seule de la révision active (schémas exportés le 2/11 avec kicad-cli 10.0, 290 composants). Aucun fichier KiCad ni firmware modifié. Chaîne considérée : Digilent Analog Discovery 3 (AWG) → Tomco BT00100-AlphaS-CW → coupleur Werlatone C10067-13 (−40 dB) → transducteur BrainSonix 80 mm.

## Verdict court

L'architecture est bonne (voie rapide analogique indépendante du MCU, verrou matériel, réarmement physique, moyennes en firmware avec borne conservatrice). Le dimensionnement RF/comparateurs est cohérent pour 0,01–100 W. **La carte n'est pas fabricable en l'état** : quatre empreintes de connecteurs sont fausses, l'arrêt d'urgence n'est pas un arrêt d'urgence, et le régulateur 5 V va probablement surchauffer.

## 1. Bloquant

| # | Problème | Où | Correction proposée |
|---|---|---|---|
| B1 | J4 (bornier 12 V) a l'empreinte `WSON-8-1EP_6x5mm` | board_safety.kicad_sch, PCB | Bornier 5,08 mm, ex. Phoenix MKDS 1,5/2-5,08 (1715721) |
| B2 | J5 (Conn_02x16) a l'empreinte `SOIC-8` dans le schéma ; le PCB a `PinHeader_2x16` : schéma et PCB désynchronisés | board_safety.kicad_sch | `PinHeader_2x16_P2.54mm_Vertical` dans le schéma |
| B3 | J3 et J8 (DE9_Socket, 9 broches) ont l'empreinte Tag-Connect TC2030 (6 pastilles) | interface_tomco.kicad_sch, PCB | DE9 femelle coudé PCB (ex. TE 5747844-6 / Amphenol L717SDE09PA4CH4F) ; ou supprimer J3 si l'UART passe par le ST-LINK |
| B4 | SW1 « STOP » = poussoir tactile CMS TL3342, contact NO, sur la carte. Un fil coupé ou un connecteur débranché n'arrête pas. | interverrouillage | Coup-de-poing IEC 60947-5-5 externe, 2 contacts NC à ouverture forcée (ex. Eaton M22-PV/K02, Schneider XB5AS8442, IDEC XW1E). Canal 1 : boucle NC sur STOP_N (circuit ouvert = arrêt). Canal 2 : en série directe dans la ligne TOMCO_SHUTDOWN_N, indépendant de toute l'électronique |
| B5 | Régulateur U7 TPS7A2601 (WSON 2×2, ≈73 °C/W) en 12→5 V alimente aussi la Nucleo par E5V | board_safety | Voir §4 : buck 12→5 V |

## 2. Voie rapide (comparateurs) — OK, avec deux réserves

Coupleur −40 dB sans atténuateur : amplitude prélevée 0,1·√P V crête (1 V à 100 W).

| Gamme | Gain total | Seuil réglable par le DAC |
|---|---|---|
| Haute (ACT=0) | 0,80 | 0,17 W … 215 W |
| Sensible (ACT=1) | 8,06 | 1,6 mW … 2,1 W |

Le recouvrement des gammes est correct ; 215 W laisse une marge au-dessus des 100 W du Tomco. La latence logique estimée (TLV3502 → LVC32 → HC14 → HC30 → HC14 → CLR U58 → HC21 → AHCT08) est d'environ 100 à 150 ns. S'y ajoutent ≈ 500 ns typiques de chute du GATE Tomco (fiche), plus la décroissance propre du transducteur. Le budget < 1 µs est donc plausible ; il reste à mesurer.

Réserves :
- **Avaler les impulsions courtes** : une crête qui dépasse le seuil de 1 % ne dure que 22 ns à 2 MHz (87 ns à 517 kHz), et 7 ns pour 0,1 %. Les portes HC alimentées en 3,3 V peuvent absorber ces impulsions avant le CLR du verrou. Près du seuil, le déclenchement n'est donc pas déterministe. Correction : mémoriser la sortie des comparateurs dès le premier étage, avec une bascule LVC (74LVC1G74, PRE/CLR asynchrone), avant la logique HC.
- **Atténuateurs HAT-6A+** : `choix_coupleur_20261029.md` les prévoit sur les prélèvements, alors que les calculs double gamme et le firmware supposent −40 dB sans atténuateur. Avec 6 dB, la gamme haute devient 0,66 W … 860 W et la gamme sensible 6,5 mW … 8,5 W. Il faut choisir et l'écrire dans le profil. Recommandation : pas d'atténuateur sur la voie de mesure. Ou alors un HAT-3 seulement si le VNA montre que l'adaptation de J1/J2 dégrade la directivité.

## 3. Mesure RMS (ADL5511 → STM32) — utilisable de ≈1 W à 100 W, faible en dessous

Valeurs nominales (K_RMS = 1,9 illustratif, pont 2/3, charge 57 Ω) :

| P ligne | Analog1 | Codes STM32 (3,3 V) |
|---|---|---|
| 0,01 W | 25 mV (dont ≈15 mV d'offset) | ≈31 |
| 1 W | 111 mV | ≈138 |
| 10 W | 318 mV | ≈395 |
| 100 W | 0,97 V | ≈1 209 |

- **Pleine échelle mal utilisée** : à 100 W, seulement 30 % de l'ADC est utilisé. Le pont R1/R8 (2/3) protège l'entrée du MCP6004 en 3,3 V, mais il coûte un facteur ≈2,3 en résolution. Proposition : remplacer le pont par environ 0,9 (ex. 1 kΩ / 10 kΩ) pour placer 100 W + 1,5 dB vers 2,5–2,8 V, et protéger l'entrée par une résistance série et une diode BAT54S vers 3,3 V. À valider après la mesure du VRMS maximal réel de l'ADL5511.
- **Offset MCP6004** : ±4,5 mV max, du même ordre que le signal utile à 10 mW. La calibration b_cal l'absorbe, mais la dérive impose de recaler le zéro avant chaque séance (la mesure se fait déjà RF coupée pendant les 10 s de démarrage).
- **Ondulation résiduelle FLT4** (τ = 8,8 µs) : ±2,3 % sur la RMS à 200 kHz, ±0,9 % à 517 kHz, ±0,7 % à 650 kHz. Temps de montée 10–90 % ≈ 19 µs. C'est compatible avec des tirs ≥ 50 µs, et les impulsions tFUS habituelles durent 0,1 à 50 ms. Le moyennage firmware sur 1 ms rend l'ondulation négligeable.
- **Référence ADC STM32** : VREF+ = VDDA de la Nucleo (LDO de la carte, environ ±2 %). Le calcul des moyennes de puissance repose sur l'ADC interne : corriger chaque bloc par VREFINT, ou recaler sur la lecture MCP3208 (référence REF3030, 0,2 %).
- **ADL5511 hors de sa zone de caractérisation** : la fiche est surtout caractérisée au-dessus de 100 MHz. À 500 kHz, linéarité, pente et impédance d'entrée (R6 = 75 Ω suppose une entrée ADL ≈ 250 Ω pour obtenir ≈ 57 Ω au total) sont à mesurer au VNA et en injection. Si la précision sous 1 W devient une exigence, envisager un LTC1968 (RMS-DC ΔΣ, spécifié en dessous de quelques MHz) sur une voie lente parallèle.
- **Directivité ≥ 20 dB** : avec 30 W incidents, la fuite équivaut à environ 0,3 W réfléchis. La détection de désadaptation (|Γ| > 0,2–0,3) est fiable ; la mesure fine de faibles réflexions ne l'est pas. C'est déjà documenté.

Pour le tFUS avec un transducteur focalisé de 80 mm, la puissance électrique utile se situe typiquement entre quelques watts et ≈ 60 W, selon l'ISPPA visée et la perte crânienne. Cette zone tombe dans la partie confortable des deux chaînes.

## 4. Alimentation

| Rail | Charges principales | Estimation | Dissipation |
|---|---|---|---|
| 5 V (TPS7A26, 12→5 V) | Nucleo E5V (ST-LINK + F401 ≈ 80–120 mA), 2× ADL5511, 2× OPA810, DAC, entrées SSR U4/U5, AHCT | 150–250 mA | 1,0–1,75 W → +77 à +128 °C : **hors limite** |
| 3,3 V (UA78M33, 12→3,3 V) | Logique HC/LVC, TLV3502 ×3, MCP3208, superviseurs | ≈ 40–60 mA | 0,35–0,5 W en SOT-223 : acceptable avec du cuivre |

Correction : buck 12→5 V (ex. TPS62933, LMR33610, ou module Recom R-78E5.0-0.5), puis LDO 5→3,3 V pour la logique. Conserver un filtrage LC ou un LDO dédié pour l'ADL5511 et l'OPA810 si le bruit du buck se voit sur VRMS. Le budget reste à mesurer sur carte.

## 5. Interfaces

- **Sortie GATE vers le Tomco** (U27 SN74AHCT1G08 + R35 = 33 Ω) : l'AHCT1G08 tient ±8 mA. Si l'entrée GATE du Tomco est terminée en 50 Ω, le niveau haut s'effondre. Vérifier l'impédance d'entrée dans le manuel Tomco. Si elle fait 50 Ω, utiliser un vrai pilote (ex. SN74LVC1G125 en parallèle, ou un pilote de ligne 50 Ω).
- **Analog Discovery 3** : ses E/S sont en 3,3 V LVCMOS, compatibles avec l'entrée AHCT (VIH = 2 V). Point de sécurité important : la sortie AWG peut dépasser le niveau d'entrée nécessaire au Tomco (≈ 0 dBm pour 100 W selon le gain). Un **atténuateur fixe à l'entrée du Tomco**, dimensionné pour que la pleine échelle de l'AD3 donne à peine la puissance maximale du protocole, crée un plafond physique indépendant de tout logiciel. Vérifier aussi la puissance d'entrée maximale admise par le Tomco.
- **U4/U5** sont des relais statiques Finder 34.81 (symbole `Relay_SolidState:34.81-7048`). Un SSR tombe en panne plutôt court-circuité. Sur la ligne d'interlock Tomco, préférer un relais électromécanique à contacts guidés, ou au moins tester périodiquement l'ouverture (relecture de TOMCO_SHUTDOWN_N). Le champ Datasheet pointe vers une fiche LTV-817 : à corriger.
- **J13** (Tomco DB25 broches 18/19/21) est un connecteur 1×3 au pas de 2,54 mm sans verrouillage. Utiliser un connecteur à verrou (Micro-Fit, JST XH) ou directement un DB25.

## 6. Seuils et UI (ISPPA, ISPTA, MI)

Référence réglementaire : FDA Track 3 (guide diagnostic à ultrasons, 2019/2023) — ISPTA.3 ≤ 720 mW/cm², MI ≤ 1,9, ISPPA.3 ≤ 190 W/cm². ITRUSST 2025 : MI ≤ 1,9 (ou MItc), puis critère thermique (ΔT ≤ 2 °C ou TIC/durée). Ce sont des valeurs **in situ / déclassées**. La carte ne contrôle que des grandeurs électriques ; la chaîne UI doit donc :

1. Caractériser en cuve d'eau avec hydrophone : p₊/p₋ au foyer en fonction de P_fwd mesurée par la carte elle-même (mêmes câbles, même coupleur), à la fréquence de travail. Donner l'incertitude à k = 2 (hydrophone ±10–15 % en pression, donc ±20–30 % en intensité).
2. Convertir vers l'in situ : déclassement 0,3 dB/cm/MHz (FDA) ou simulation transcrânienne (k-Wave, BabelBrain), conformément à ITRUSST.
3. Calculer, à partir des limites, P_crête_max = min(P(MI), P(ISPPA)) et P_moy_max = P(ISPTA) avec DC = PD × PRF. Programmer P_crête_max × marge sur le comparateur rapide, et P_moy_max sur la moyenne firmware. C'est ce que fait déjà le firmware ; l'UI doit fournir des coefficients qui sont des **bornes supérieures** (pente k = 2), pas des moyennes.
4. Vérifier que la fréquence du profil est bien celle du transducteur (le projet utilise 517 kHz ; confirmer la fréquence de résonance réelle du BrainSonix 80 mm). Le firmware exige une correspondance exacte.

## 7. Empreintes vérifiées

Vérifiées contre la fiche fabricant (brochage du symbole et boîtier) : TLV3502 SOIC-8 (brochage non standard, symbole correct), DAC80504 RTE0016D (pastille exposée de 0,8 mm, empreinte correcte), MCP3208 SOIC-16, OPA810 SOIC-8. Vérifiées par code boîtier TI/Nexperia uniquement : TPS3430 DRC, TPS3702/3700 DDC, TMUX1136 DGS, LVC2G86 DCU, LVC1G175 GW, TPS7A26 DRV, REF30xx DBZ. **Non vérifiée** (fiche inaccessible) : brochage du symbole ADL5511 en LFCSP-16 — à contrôler avant routage.

Le DAC80504 fonctionne sur référence interne, réglée par le firmware. VREF_2V5 n'est relié qu'à U17 ; il n'y a donc pas de conflit avec U38.

## 8. Disponibilité (Mouser/DigiKey, relevé du 2/11/2026)

Mouser a bloqué la consultation automatique à mi-parcours. Les lignes marquées « n/c » sont à revérifier à la main sur mouser.com.

**À changer :**

| Réf. BOM | Problème | Remplacement |
|---|---|---|
| U1 UA78M33QDCYRQ1 | Obsolète (DigiKey) | UA78M33QDCYRG4Q1 (même boîtier). Ou mieux : LDO 5→3,3 V après le buck (§4) |
| J6/J7 TE 1478204 | Obsolète | Amphenol RF 112404 (BNC vertical 50 Ω) — **l'empreinte change**, à refaire |
| U12/U32 « OPA810ID » | MPN inexistant | OPA810IDR (Mouser 2 660, DigiKey 3 230) |
| U74 CD74HC30M | Fin de vie (tube) | CD74HC30M96 (même puce, en bobine) |
| U4/U5 Finder 34.81.7.005.7048 | Combinaison introuvable (7048 n'existe qu'en commande 24 V) | 34.81.7.005.9024 (sortie DC ≤ 24 V, DigiKey 79), ou un relais électromécanique (§5) |
| U17 DAC80504RTER | Non stocké, 26 semaines | DAC80504RTET (même puce, petite bobine : Mouser 985, DigiKey 584) |

**En rupture actuellement** (réappro annoncée) : TPS3808G01DBVR (U18/U44/U45 ; Mouser juil. 2027, DigiKey fév. 2027 : **critique**, chercher un équivalent ou un stock courtier agréé), REF3025AIDBZR (DigiKey 5/11/2026), LTC6993IS6-2 (DigiKey janv. 2027), TPS7A2601DRVR (DigiKey 5/11/2026, de toute façon à remplacer, §4), SN74LVC2G86DCUR (DigiKey déc. 2026), RT0603BRD07348KL (DigiKey 9/11/2026), HAT-6A+ (en stock chez Mini-Circuits en direct).

**Disponibles** : ADL5511ACPZ-R7, TLV3502AIDR, MCP3208-CI/SL, MCP6004-I/SL, REF3030AIDBZR, SN74LVC2G17DBVR, TPS3430WDRCR, SN74HC32DR, SN74HC14DR (Mouser : variantes G4/G3), 74LVC1G175GW,125 (DigiKey ; Mouser seulement en -Q100H), TPS3702AX33DDCR, TPS3700DDCR, SN74AHCT1G14DBVR, SN74AHCT1G08DBVR, SN74HC21DR, SN74LVC32ADR, TMUX1136DGSR, SN74HC74DR, AO3400A, 1N4148WS, Amphenol 132134, TC2030-IDC, TL3342F160QG, résistances 0,1 % RT0603BRD07 (10,2 k faible en stock : Panasonic ERA-3AEB1022V).

**Coupleur Werlatone C10067-13** : uniquement sur devis auprès du fabricant (pas un article de distributeur ; achat hors Mouser, à valider avec les achats MGH). **Le couplage est ambigu** : une source donne 40 dB, le résumé du site Werlatone 30 dB, et le suffixe « -13 » n'est publié nulle part. Exiger la fiche de la variante exacte avant commande. À 30 dB, le prélèvement serait de 100 mW (3,2 V crête) à 100 W : la voie rapide saturerait et tous les seuils seraient décalés de 10 dB.

## 9. Corrections appliquées (2 novembre 2026)

Schémas : `tools/review_fixes_20261102.py` (édition ciblée, positions existantes inchangées, ERC 0). Empreintes J3/J4/J5/J6/J7/J8 corrigées ; arrêt d'urgence 2 canaux (J18 → U81 74LVC1G07 → STOP_N ; J19 en série dans l'interlock Tomco) ; pré-régulateur U80 TSR 0.5-2465 (12 → 6,5 V) devant U7 ; étirement OV_TRIP (D3, C165, R164) ; références commandables (OPA810IDR, CD74HC30M96, DAC80504RTET, UA78M33QDCYRG4Q1, TPS7A2601DRVT, LTC6993HS6-2, TPS3808G01QDBVRQ1, Finder 34.81.7.005.9024).

PCB : `tools/sync_pcb_20261102.py`, équivalent de « Mettre à jour le PCB depuis le schéma ». 167 empreintes conservées en place, 10 remplacées à la même position, 31 composants retirés du schéma supprimés, 126 ajoutées sous la carte (à placer). Trous H1–H3 conservés. Parité schéma/PCB : seuls H1–H3 sans symbole. Le PCB reste expérimental : chevauchements préexistants et nouveaux connecteurs (DE9, BNC) à replacer, aucune piste.

Sauvegardes : `archives/before_review_fixes_20261102/`. Achats : `docs/achats/BOM_achat_safety_20261102.xlsx`.

## 10. Seconde série de corrections (2 novembre 2026, suite)

- **Nucleo remise en montage superposé** : feuille `support_nucleo.kicad_sch` (J14 = CN7, J15 = CN10, H1–H3) remise dans la hiérarchie par `tools/restore_nucleo_20261102.py`. Les 24 signaux de J5 sont repris sur la broche Morpho de la broche MCU de `firmware/stm32f401/pinmap.csv` (vérifié par script : 24/24 identiques). J5 devient un accès de service non monté. Empreintes J14/J15 restaurées dans le PCB depuis la sauvegarde. À vérifier sur banc : PC0/PC1 (CN7/36 et 38) dépendent des ponts soudés de la Nucleo (UM1724 : « PC1 ou PB9 », « PC0 ou PB8 »). Hauteur des entretoises et entraxe : à valider avec la vraie carte.
- **ADL5511** : brochage et boîtier du symbole confirmés sur la fiche ADI rev. E (FLT3/RFIN/FLT1/ENBL/COMM/NC×5/EREF/VENV/VRMS/FLT4/VPOS/FLT2/EP). Fiche : VRMS 0–3,8 V, pente nominale 2 V/V, entrée −29 à +17 dBm, impédance d'entrée 250 Ω (75 Ω en parallèle pour ≈ 50 Ω), VPOS 4,75–5,25 V. Caractérisée seulement de 100 MHz à 6 GHz : le comportement à 0,2–2 MHz reste à mesurer.
- **Pont de sortie ADL5511** : R1/R2 10 k → 4,99 k (α 0,67 → 0,80). 3,8 V de sortie maximale deviennent 3,0 V, la pleine échelle du MCP3208 : toute l'excursion est utilisée, sans dépasser le tampon. Gain de résolution ×1,2 seulement : la résolution à 10 mW reste de l'ordre de ±5 % en puissance.
- **Étirement OV_TRIP simulé (LTspice, `simulation/ltspice/ov_trip_20261102`)** : modèle idéalisé (Schottky générique, sortie LVC32 25 Ω, seuil HC14 1,2–2,4 V). Avec 47 pF / 22 k, une impulsion de 2 ns ne dépasse pas 2,4 V. Avec 22 pF / 47 k (retenu) : crête ≥ 2,6 V dès 2 ns, maintien 0,6 à 0,95 µs au-dessus de 1,2 V pour des impulsions de 2 à 10 ns. Cela couvre la logique en aval, mais pas la dispersion réelle des composants ni le chemin complet jusqu'à GATE. D3 devient BAT54HT1G (stock à confirmer).
- **Fiche Tomco BT00100-AlphaS-CW (DS006697C)** : entrée RF 0 dBm nominale pour 100 W (gain ≈ 50 dB), **10 dBm sans dommage** ; RF IN et GATE en BNC femelle, RF OUT en N femelle ; GATE compatible CMOS/TTL, bas = blanking ; délai de coupure sur front descendant 500 ns typique. Une sortie AD3 pleine échelle (10 Vpp, ≈ +24 dBm sur 50 Ω) dépasserait 10 dBm : **atténuateur fixe 20 dB / 2 W** ajouté à la liste d'achat (plafond physique ≈ +4 dBm). Impédance d'entrée GATE non spécifiée (« CMOS et TTL »).
- **Coupleur Pulsar C40-112-481/5N** (fiche lue) : 40 ± 1 dB, directivité ≥ 20 dB, perte d'insertion ≤ 0,5 dB, **200 W seulement pour une charge de ROS < 1,2** ; tous les connecteurs en N. Le transducteur BrainSonix mal adapté dépasse peut-être cette condition : à mesurer au VNA avant usage à pleine puissance.
- **Non appliqué, avec raison** : bascule LVC en premier étage (l'étirement simulé suffit) ; relais électromécanique à la place du relais statique (le canal 2 d'arrêt d'urgence, contact à ouverture forcée, apporte la barrière indépendante) ; correction VREFINT (firmware, non testable ici).
- **Non fait** : régénération du guide illustré (le générateur impose 276 composants et un texte par groupe, il décrit la révision du 30 octobre) ; stock de la moitié des passifs et du coupleur ; stock Mouser.

## 11. Guide illustré régénéré (2 novembre 2026)

`output/guide_20261102/index.html` (et `guide_illustre_carte.pdf`, 73 pages) : 308 composants, 7 feuilles, 57 groupes. Générateur : `tools/build_illustrated_guide_20261102.py` (dérivé de celui du 30 octobre par `tools/make_guide_builder_20261102.py`), contenu dans `tools/guide_carte_content_20261102.py`. Neuf groupes ajoutés (P07, F13, F14, S17, S18, I06, N01–N03) et huit corrigés (P02, P03, P05, M02A, M09, F11, S09, I03). Chaque symbole est expliqué exactement une fois (vérifié par le générateur). Le guide du 30 octobre (`output/standard_resistors_20261030`) est obsolète.

Vérification de stock : Mouser refuse l'accès automatique (« Access denied ») et DigiKey place ses fiches produit derrière une vérification anti-robot, y compris dans le navigateur intégré ; je ne la contourne pas. L'extension Chrome n'était pas connectée. Les stocks du tableur restent ceux relevés le 2/11 par la première passe.
