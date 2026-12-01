"""Contenu du guide illustre, revision du 2 novembre 2026 (308 composants, 7 feuilles).

Reprend les 48 groupes du 30 octobre, corrige ceux dont le texte ou les valeurs ont change et ajoute les groupes
des gammes de mesure, de l'arret d'urgence externe, de l'etirement OV_TRIP, du pre-regulateur et du support Nucleo.
"""
import copy
from guide_carte_content_standard_20261030 import GROUPS as OLD

GROUPS = copy.deepcopy(OLD)
by = {g['code']: g for g in GROUPS}


def g(code, **kw):
    by[code].update(kw)


# ------------------------------------------------------------------ groupes corriges
g('P02', title='Régulation analogique 5 V',
  signals='+6V5 → U7 → +5V',
  formula='Vsortie ≈ 1,24 × (1 + 30,9k / 10,2k) = 4,99647 V nominal ; Pdiss ≈ (6,5 − 5) × I',
  note='U7 n’est plus alimenté directement par le 12 V : le pré-régulateur U80 (groupe P07) prend l’essentiel de la chute de tension. À 150–250 mA, U7 dissipe 0,23 à 0,38 W au lieu de 1,05 à 1,75 W.')
by['P02']['details'][0] = ('U7 TPS7A2601 abaisse le rail +6V5 fourni par U80. C12/C13 assurent le découplage. R138 = 30,9 kΩ et R139 = 10,2 kΩ, '
                          'valeurs E96 à 0,1 %, forment son retour de régulation : le rapport maintient la sortie nominale près de 5 V.')
g('P03',
  signals='+12V → U1 → +3V3')
by['P03']['details'][0] = ('U1 UA78M33QDCYRG4Q1 reçoit le +12V directement (le UA78M33QDCYRQ1 d’origine est obsolète ; même fiche, même boîtier SOT-223). '
                          'C5 et C6 sont ses condensateurs locaux. Le rail +3V3 alimente les portes logiques, le watchdog et les interfaces.')
g('P05', title='Accès de service du STM32 (non monté)',
  role='Offrir un accès de service aux mêmes signaux que ceux repris sur la Nucleo empilée.')
by['P05']['details'] = [
    'J5 est désormais un accès de service non monté et exclu de la nomenclature : la Nucleo F401RE s’enfiche sur les supports J14/J15 (feuille 7). '
    'Les mêmes noms de net arrivent sur les deux connecteurs ; ne jamais brancher un faisceau sur J5 pendant que la Nucleo est enfichée.',
    'R3, R4 et R5 fixent un état bas pour WD, Out et RESERVED_RESET quand ils flottent. C16 et C17 découplent le +5V près de l’accès.']
g('M02A', signals='VRMS_J1_RAW → pont 0,80 → Analog1 → acquisition',
  formula='Gain continu = 20k / (4,99k + 20k) = 0,80 ; VRMS max 3,8 V → 3,0 V (pleine échelle du MCP3208)')
by['M02A']['details'][0] = ('J10 donne accès à la mesure avant le pont d’adaptation. R1 = 4,99 kΩ et R8 = 20 kΩ réduisent le niveau au facteur 0,80 : la sortie '
                            'maximale nominale de l’ADL5511 (3,8 V) correspond à la pleine échelle de l’ADC (3,0 V). C3 = 100 pF ajoute un filtrage local ; TP11 donne accès au signal conditionné.')
by['M09']['details'][1] = ('J11 expose la mesure ; R2/R9 réduisent le niveau au facteur 0,80 (même pont que J1) et C4 ajoute le filtrage local. TP12 expose la mesure conditionnée. '
                           'Cette voie ne comporte pas de filtre matériel de puissance moyenne 10 s ; la protection RF rapide J2 reste présente.')
g('F11', title='Regroupement des défauts RF',
  signals='OV1_TRIP OU OV2_TRIP → OV_TRIP (→ étirement S18)')
by['F11']['details'][0] = ('U76D effectue le OU entre OV1_TRIP et OV2_TRIP. La sortie OV_TRIP part vers le groupe d’étirement S18, avant la décision de sécurité. '
                           'C87 est un découplage local, TP15 un accès de test et R119 isole l’observation vers le STM32 (OV_TRIP_MON).')
by['S09']['details'][0] = ('U53A inverse OV_TRIP_STR, la version étirée de OV_TRIP (groupe S18), pour former OV_OK. Les anciennes fautes de moyenne et de rail négatif ont disparu.')
by['S09']['signals'] = 'OV_OK = NON OV_TRIP_STR'
g('I03', title='Contact de permission ampli')
by['I03']['details'][0] = ('U4 est un relais statique Finder 34.81.7.005.9024 (entrée 5 V, sortie DC 24 V ; la référence 7048 d’origine n’existe pas en commande 5 V). '
                           'Son contact relie TOMCO_AUX5_AU à SHUTDOWN_N quand son entrée est activée. R39 rappelle SHUTDOWN_N au bas ; D1 protège l’entrée contre une polarité inverse.')
by['I03']['details'][1] = ('J13/1, /2 et /3 portent respectivement AUX, SHUTDOWN et TOMCO_GND (broches 18, 19 et 21 du DB25 Tomco). TOMCO_AUX5_AU est le +5 V auxiliaire '
                           'du Tomco après le contact d’arrêt d’urgence du groupe I06.')

# ------------------------------------------------------------------ nouveaux groupes
NEW = [
    dict(sheet=0, code='P07', title='Pré-régulateur 12 V → 6,5 V', refs=['U80', 'C161', 'C162'],
         role='Prendre la chute de tension du 12 V avant le régulateur 5 V pour limiter l’échauffement.',
         details=['U80 est un convertisseur à découpage TRACO TSR 0.5-2465 (6,5 V, 0,5 A, boîtier SIP-3). C161 filtre son entrée 12 V, C162 sa sortie 6,5 V.',
                  'Le rail +6V5 alimente uniquement U7. Un LDO de 12 V à 5 V dissiperait (12 − 5) × I, soit jusqu’à 1,75 W à 250 mA dans un boîtier 2 × 2 mm : ce n’est pas tenable. Avec ce pré-régulateur, U7 ne dissipe plus que (6,5 − 5) × I.'],
         signals='+12V → U80 → +6V5', formula='Pdiss(U7) ≈ (6,5 − 5) × I = 0,23 à 0,38 W pour 150 à 250 mA',
         note='Le courant total du +5V (Nucleo par E5V, deux ADL5511, deux OPA810, DAC, relais) doit être mesuré : 0,5 A est la limite du TSR. Le bruit de commutation sur +5V doit être contrôlé sur la voie RMS.',
         source='https://www.tracopower.com/products/tsr0.5.pdf'),
    dict(sheet=2, code='F13', title='Commutation de gamme des voies rapides J1 et J2',
         refs=['U77', 'R154', 'R155', 'R156', 'R157', 'C158'],
         role='Choisir, pour chaque voie, entre une gamme 1–100 W (gain 0,8) et une gamme sensible 0,01–1 W (gain 8).',
         details=['U77 TMUX1136 contient deux commutateurs. Pour chaque voie, le retour de la résistance Rg (R155 ou R157) va soit vers la sortie de l’OPA810 (ACT = 0 : gain d’amplificateur 1), soit vers VBIAS (ACT = 1 : gain 1 + 9,09k/(1k + Ron) ≈ 10).',
                  'La résistance de contre-réaction R154 ou R156 reste connectée pendant la commutation : l’amplificateur ne perd jamais sa boucle. Le pont d’entrée donne 0,80 : gain total proche de 0,80 (gamme haute) ou de 8,06 (gamme sensible). La commutation ne se fait jamais pendant un tir.',
                  'C158 découple le +5V du commutateur. Ron, les capacités du commutateur et la fréquence modifient le gain réel : il se calibre par voie, par gamme et par fréquence.'],
         signals='GAIN_J1_ACT / GAIN_J2_ACT → U77 → gain des OPA810', formula='Gain AOP = 1 (ACT = 0) ou 1 + 9090 / (1000 + Ron) ≈ 10,07 (ACT = 1)',
         note='Le bit ACT ne mesure pas le gain analogique réel : un commutateur bloqué ou une gamme cohérente mais erronée ne sont pas détectés. Un essai avec injection RF connue est nécessaire.',
         source='https://www.ti.com/product/TMUX1136'),
    dict(sheet=2, code='F14', title='Mémoire et concordance des gammes',
         refs=['U78', 'U79', 'R158', 'R159', 'R160', 'R161', 'C159', 'C160'],
         role='Mémoriser la gamme validée pour chaque voie et empêcher le tir si la gamme demandée diffère de la gamme mémorisée.',
         details=['U78 SN74HC74 mémorise séparément les demandes GAIN_Jx_REQ au front montant de CONFIG_VALID. PWR5_OK bas remet les deux bits ACT à zéro.',
                  'U79 SN74LVC2G86 compare chaque demande à la gamme mémorisée (concordance). Les deux sorties GAIN_J1_OK et GAIN_J2_OK rejoignent la décision d’effacement (S13) : un changement de demande retire donc l’autorisation avant toute validation de la nouvelle gamme.',
                  'R158 à R161 (100 kΩ / 10 kΩ) fixent des états bas pour les demandes et les retours quand ils flottent. C159/C160 découplent les deux boîtiers.'],
         signals='GAIN_Jx_REQ + CONFIG_VALID → U78 → GAIN_Jx_ACT ; U79 → GAIN_Jx_OK', formula='GAIN_Jx_OK = NON (REQ XOR ACT)',
         note='Pendant un tir, ne changer ni REQ, ni CONFIG_VALID, ni les seuils.', source='https://www.ti.com/product/SN74HC74'),
    dict(sheet=3, code='S17', title='Arrêt d’urgence externe, canal 1 (boucle surveillée)',
         refs=['J18', 'R162', 'R163', 'C163', 'U81', 'C164'],
         role='Déclencher STOP_N si la boucle normalement fermée de l’arrêt d’urgence s’ouvre : contact actionné, câble coupé ou connecteur débranché.',
         details=['La boucle externe relie les deux contacts de J18. R162 (1 kΩ) tire une extrémité vers +3,3 V ; l’autre extrémité va à l’entrée de U81 avec R163 (10 kΩ) vers GND et C163 (100 nF) pour filtrer les parasites.',
                  'Boucle fermée : l’entrée de U81 est haute, sa sortie à drain ouvert est relâchée et STOP_N reste haut grâce à R25. Boucle ouverte, câble coupé ou connecteur absent : R163 tire l’entrée au bas, U81 abaisse STOP_N et le système se désarme.',
                  'STOP_N alimente le superviseur U18, les superviseurs U63/U64 et U65 : le défaut est donc traité comme la demande d’arrêt de SW1. C164 est le découplage de U81.'],
         signals='J18 ⇄ boucle NC → U81 → STOP_N', formula='Boucle fermée : V(entrée) = 3,3 × 10/(10 + 1) ≈ 3,0 V ; boucle ouverte : 0 V',
         note='Sans boucle branchée (ou sans strap entre les deux bornes de J18), la carte reste en arrêt permanent. Ce canal ne remplace pas le canal 2 (I06), qui est indépendant de toute l’électronique.',
         source='https://www.ti.com/product/SN74LVC1G07'),
    dict(sheet=3, code='S18', title='Étirement des impulsions OV_TRIP',
         refs=['D3', 'C165', 'R164'],
         role='Allonger jusqu’à environ 1 µs une impulsion de surpuissance de quelques nanosecondes pour que la logique aval la voie sûrement.',
         details=['D3 (Schottky BAT54HT1G) charge C165 (22 pF) à la moindre impulsion de OV_TRIP ; R164 (47 kΩ) décharge ensuite lentement. La constante de temps vaut environ 1,3 µs.',
                  'La simulation LTspice (hardware/simulation/ltspice/ov_trip_20261102) montre, pour des impulsions de 2 à 10 ns et une sortie de porte à 3,0 V, une crête d’au moins 2,6 V et un maintien de 0,6 à 0,95 µs au-dessus de 1,2 V, seuil bas des portes HC14.',
                  'Le signal étiré, OV_TRIP_STR, entre dans U53A. Le STM32 observe toujours OV_TRIP brut sur OV_TRIP_MON.'],
         signals='OV_TRIP → D3 → OV_TRIP_STR', formula='τ ≈ (22 pF + 5 pF) × 47 kΩ ≈ 1,3 µs',
         note='Le modèle de simulation est idéalisé (diode générique, seuils de porte supposés) : la dispersion réelle des composants et le chemin complet jusqu’à GATE restent à mesurer.'),
    dict(sheet=4, code='I06', title='Arrêt d’urgence externe, canal 2 (en série avec l’interlock Tomco)',
         refs=['J19'],
         role='Couper physiquement le +5 V auxiliaire du Tomco, indépendamment de toute électronique de la carte.',
         details=['J19 reçoit un deuxième contact normalement fermé, à ouverture forcée, du même coup-de-poing que J18. Il est en série entre TOMCO_AUX5 (J13/1) et l’entrée du contact U4.',
                  'Arrêt d’urgence actionné, câble coupé ou connecteur débranché : l’autorisation envoyée à SHUTDOWN_N est interrompue, quelle que soit la décision du STM32 ou de la logique.'],
         signals='TOMCO_AUX5 → J19 → TOMCO_AUX5_AU → U4', formula='',
         note='Sans arrêt d’urgence branché (ou sans strap entre les deux bornes de J19), le Tomco ne reçoit jamais son autorisation. Le contact doit être à ouverture forcée (IEC 60947-5-5).'),
    dict(sheet=6, code='N01', title='Support Nucleo CN7', refs=['J14'],
         role='Recevoir le connecteur Morpho CN7 de la Nucleo F401RE (2 × 19, pas 2,54 mm).',
         details=['J14 est un support femelle traversant. Sa numérotation est celle de la face d’accouplement : la pastille 1 correspond à la broche 2 de CN7, la pastille 2 à la broche 1, et ainsi de suite par paires.',
                  'Signaux repris (broche CN7 → net) : 6 → +5V (E5V), 28 → Analog1_MCU (PA0), 30 → Analog2_MCU (PA1), 32 → GAIN_J1_REQ (PA4), 34 → GAIN_J2_REQ (PB0), 36 → GAIN_J1_ACT (PC1), 38 → GAIN_J2_ACT (PC0), 35 → OV_TRIP_MON (PC2), 37 → ARMED_MON (PC3) et les masses. Les autres broches ne sont pas connectées.'],
         signals='Nucleo CN7 ↔ nets de la carte', formula='',
         note='E5V est alimenté par la carte : JP5 de la Nucleo en position E5V (2–3) et JP1 retiré, selon UM1724. PC0/PC1 dépendent des ponts soudés de la Nucleo : à vérifier. Ne pas relier les 3,3 V des deux cartes.',
         source='https://www.st.com/resource/en/user_manual/um1724-stm32-nucleo64-boards-mb1136-stmicroelectronics.pdf'),
    dict(sheet=6, code='N02', title='Support Nucleo CN10', refs=['J15'],
         role='Recevoir le connecteur Morpho CN10 de la Nucleo F401RE (2 × 19, pas 2,54 mm).',
         details=['J15 reprend la même numérotation par paires que J14.',
                  'Signaux repris (broche CN10 → net) : 1 → DAC_LDAC_N (PC9), 2 → ADC_CS_N (PC8), 3 → GATE_IN_MON (PB8), 4 → RF_PRESENT_MON (PC6), 5 → GATE_OUT_MON (PB9), 16 → DAC_CS_N (PB12), 19 → CONFIG_VALID (PC7), 21 → TX (PA9), 23 → RF_EVENTS_MON (PA8), 25 → WD (PB10), 26 → SPI2_MOSI (PB15), 27 → RESERVED_RESET (PB4), 28 → SPI2_MISO (PB14), 29 → Out (PB5), 30 → SPI2_SCK (PB13), 33 → RX (PA10), plus les masses.'],
         signals='Nucleo CN10 ↔ nets de la carte', formula='',
         note='Ces correspondances reprennent exactement firmware/stm32f401/pinmap.csv (24 signaux sur 24 vérifiés par script).'),
    dict(sheet=6, code='N03', title='Fixations mécaniques de la Nucleo', refs=['H1', 'H2', 'H3'],
         role='Maintenir la Nucleo à la bonne hauteur sur les supports.',
         details=['Trois trous non métallisés de 2,2 mm pour vis et entretoises M2 isolantes (diamètre extérieur conseillé 4 mm au plus). Leur position reprend les trois fixations de la Nucleo 70 × 82,5 mm.',
                  'La hauteur de 12 mm du modèle 3D est illustrative : choisir la référence des entretoises puis confirmer l’engagement des broches avant fabrication.'],
         signals='', formula='', note='', source=''),
]
GROUPS.extend(NEW)
for _g in GROUPS:
    for _k in ('signals', 'formula', 'note', 'source'):
        _g.setdefault(_k, '')
