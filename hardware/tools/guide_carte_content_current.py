"""Guide actuel, 3 novembre 2026."""
GROUPS = [{'sheet': 0,
  'code': 'P01',
  'title': 'Entrée et réserve du 12 V',
  'refs': ['J4', 'C1', 'C2'],
  'role': 'Recevoir l’alimentation externe et absorber une partie des variations locales.',
  'details': ['J4 distribue le +12V et le retour GND. C1 et C2 constituent le découplage de cette entrée : les appels de '
              'courant commencent ainsi par puiser dans une réserve proche des circuits.',
              'Le +12 V alimente le convertisseur U80. Alimentation externe retenue : Mean Well GSM18U12-P1J, 12 V / 1,5 A, '
              'connecteur centre positif. Le secteur reste dans le bloc externe.'],
  'signals': 'J4 → +12V / GND',
  'formula': '',
  'note': '',
  'source': ''},
 {'sheet': 0,
  'code': 'P02',
  'title': 'Régulation analogique 5 V',
  'refs': ['U7', 'C12', 'C13', 'R138', 'R139'],
  'role': 'Fabriquer le rail +5V utilisé par les mesures et les interfaces.',
  'details': ['U7 TPS7A2601 abaisse le rail +6V5 fourni par U80. C12/C13 assurent le découplage. R138 = 30,9 kΩ et R139 = '
              '10,2 kΩ, valeurs E96 à 0,1 %, forment son retour de régulation : le rapport maintient la sortie nominale '
              'près de 5 V.',
              'Le retour R138/R139 mesure +5V_RAW avant la protection U84 : la coupure de U84 ne force pas le régulateur à '
              'augmenter sa sortie. À 250 mA, U7 dissipe environ 0,38 W ; la température dépend du cuivre et du boîtier.'],
  'signals': '+6V5 → U7 → +5V_RAW → U84 → +5V',
  'formula': 'Vsortie ≈ 1,24 × (1 + 30,9k / 10,2k) = 4,99647 V nominal ; Pdiss ≈ (6,5 − 5) × I',
  'note': 'U7 n’est plus alimenté directement par le 12 V : le pré-régulateur U80 (groupe P07) prend l’essentiel de la '
          'chute de tension. À 150–250 mA, U7 dissipe 0,23 à 0,38 W au lieu de 1,05 à 1,75 W.',
  'source': 'https://www.ti.com/product/TPS7A26'},
 {'sheet': 0,
  'code': 'P03',
  'title': 'Régulation logique 3,3 V',
  'refs': ['U1', 'C5', 'C6'],
  'role': 'Alimenter la logique et les interfaces numériques.',
  'details': ['U1 UA78M33CDCYR abaisse le rail protégé +6V5 en +3V3_RAW. U85 protège ensuite le rail logique +3.3V contre '
              'une surtension ou une surcharge. C5/C6 sont les capacités locales du régulateur.',
              'À 50 mA, la dissipation nominale de U1 vaut environ (6,5 − 3,3) × 0,05 = 0,16 W. La valeur maximale doit '
              'être vérifiée avec les tolérances et la température du PCB.'],
  'signals': '+6V5 → U1 → +3V3_RAW → U85 → +3.3V',
  'formula': 'Pdiss ≈ (6,5 − 3,3) × I',
  'note': '',
  'source': 'https://www.ti.com/product/UA78M'},
 {'sheet': 0,
  'code': 'P05',
  'title': 'Accès de service du STM32 (non monté)',
  'refs': ['J5', 'R3', 'R4', 'R5', 'C16', 'C17'],
  'role': 'Offrir un accès de service aux mêmes signaux que ceux repris sur la Nucleo empilée.',
  'details': ['J5 est désormais un accès de service non monté et exclu de la nomenclature : la Nucleo F401RE s’enfiche sur '
              'les supports J14/J15 (feuille 7). Les mêmes noms de net arrivent sur les deux connecteurs ; ne jamais '
              'brancher un faisceau sur J5 pendant que la Nucleo est enfichée.',
              'R3, R4 et R5 fixent un état bas pour WD, Out et RESERVED_RESET quand ils flottent. C16 et C17 découplent le '
              '+5V près de l’accès.'],
  'signals': 'STM32 ↔ J5 ↔ mesures / SPI / commandes',
  'formula': '',
  'note': '',
  'source': ''},
 {'sheet': 0,
  'code': 'P06',
  'title': 'Accès de mise au point',
  'refs': ['J9'],
  'role': 'Rendre accessibles les commandes et quelques états pour les essais.',
  'details': ['J9 reprend les signaux de commande et les retours WD_OK_MON et Blanking_MON, avec des retours GND '
              'intercalés. Le futur banc peut observer les états sans se connecter directement sur les boîtiers.',
              'RESERVED_RESET est conservé comme broche réservée. Une impulsion sur cette ligne ne remplace pas le bouton '
              'de réarmement physique SW2.'],
  'signals': 'J9 ↔ commandes et retours logiques',
  'formula': '',
  'note': '',
  'source': ''},
 {'sheet': 1,
  'code': 'M01A',
  'title': 'Détecteur RMS incident — chaîne A',
  'refs': ['J1', 'R6', 'U8', 'C18', 'C19', 'C22', 'C24', 'C26', 'C28', 'C30'],
  'role': 'Convertir le signal RF incident de J1 en une tension représentant son amplitude RMS.',
  'details': ['J1 reçoit le prélèvement RF incident, nommé RF_J1. R6 = 75 Ω est une résistance d’adaptation en parallèle '
              'avec l’entrée ; ce nombre ne signifie pas que toute la ligne est à 75 Ω. C18 = 100 nF assure le couplage '
              'vers RFIN (broche 2) de U8.',
              'La broche ENBL (4) reçoit RF_RMS_EN5V : EN signifie activation, pas enveloppe. VPOS (15) reçoit +5V ; COMM '
              '(5) et le pad exposé sont reliés à GND. C28/C30 découplent le boîtier.',
              'FLT1 (3), via C19 = 1 nF vers GND, adapte une branche interne au fonctionnement basse fréquence, avec une '
              'coupure nominale proche de 15,8 kHz. FLT2 (16), via C26 = 4,7 nF, et FLT3 (1), via C24 = 8,2 nF, sont reliés '
              'au +5V et donnent deux coupures de traitement d’enveloppe proches de 84,6 et 77,6 kHz. FLT4 (14), via C22 = '
              '22 nF vers +5V, règle le lissage RMS : coupure nominale 18,1 kHz. Ces RC ne garantissent pas la réponse '
              'impulsionnelle du composant réel.',
              'VRMS (11) fournit VRMS_J1_RAW, une tension représentant l’amplitude RMS après traitement interne. Les '
              'sorties VENV (10) et EREF (9) ne sont pas utilisées ; les broches NC restent non connectées. Le gain et '
              'l’offset demandent une calibration à la fréquence utilisée. Le firmware développé applique un profil de '
              'calibration et intègre la puissance calculée à partir du carré de la mesure ; aucun lissage analogique 10 s '
              'ne subsiste.'],
  'signals': 'RF_J1 → U8 → VRMS_J1_RAW → pont Analog1 → acquisition / STM32',
  'formula': '',
  'note': 'R6/R7 = 75 Ω sont des charges en parallèle avec les entrées ADL5511, pas des lignes 75 Ω. L’impédance RF '
          'effective, les gains et les offsets se mesurent à la fréquence utilisée. La précision RMS à 0,01 W avec un '
          'prélèvement −40 dB reste à caractériser.',
  'source': 'https://www.analog.com/media/en/technical-documentation/data-sheets/adl5511.pdf'},
 {'sheet': 1,
  'code': 'M02A',
  'title': 'Adaptation et accès de la mesure J1',
  'refs': ['J10', 'R1', 'R8', 'C3', 'TP11'],
  'role': 'Adapter le niveau RMS pour l’acquisition et offrir un point de contrôle.',
  'details': ['J10 expose VRMS_J1_RAW et GND pour une mesure en haute impédance avant adaptation. RAW désigne ici la '
              'tension RMS du détecteur, pas la porteuse RF.',
              'R1 = 4,99 kΩ et R8 = 20 kΩ donnent Analog1 = 0,80032 × VRMS_J1_RAW en continu. C3 = 100 pF avec le parallèle '
              'des deux résistances donne une coupure nominale proche de 399 kHz. Ce filtre s’applique à la sortie du '
              'détecteur.',
              'Analog1 rejoint U29A, puis le MCP3208 CH0 et la copie PA0 de l’ADC interne STM32. Le firmware convertit la '
              'tension en puissance avec les coefficients du profil ; les moyennes courte et 10 s sont numériques.'],
  'signals': 'VRMS_J1_RAW → pont 0,80 → Analog1 → acquisition',
  'formula': 'Analog1 ≈ 0,80032 × VRMS_J1_RAW ; 3,8 V → 3,041 V ; entrée ADC 3 V atteinte à VRMS_RAW ≈ 3,749 V',
  'note': 'Le pont ne garantit pas une lecture non saturée pour toute sortie ADL5511 possible : 3,8 V dépasse légèrement la '
          'référence nominale 3 V du MCP3208 après division. Le domaine utile doit être mesuré et calibré. Aucun profil '
          'clinique qualifié n’est fourni.',
  'source': ''},
 {'sheet': 1,
  'code': 'M09',
  'title': 'Détecteur RMS réfléchi J2',
  'refs': ['J2', 'R7', 'U9', 'C20', 'C21', 'C23', 'C25', 'C27', 'C29', 'C31', 'J11', 'R2', 'R9', 'C4', 'TP12'],
  'role': 'Mesurer le signal RF réfléchi et le transmettre à l’acquisition.',
  'details': ['U9 ADL5511 reprend la chaîne de U8 pour le prélèvement réfléchi RF_J2 : charge R7 = 75 Ω, couplage C20, '
              'filtres C21/C23/C25/C27 et découplage C29/C31.',
              'J11 expose VRMS_J2_RAW. R2 = 4,99 kΩ et R9 = 20 kΩ donnent Analog2 ≈ 0,80032 × VRMS_J2_RAW ; C4 = 100 pF '
              'filtre cette tension. U29B transmet ensuite la mesure vers MCP3208 CH1 et PA1 du STM32.',
              'La voie rapide J2 dispose de ses propres comparateurs et seuils. Les deux moyennes de sécurité du firmware '
              'portent sur J1 ; J2 est surveillée par son plafond instantané et sa mesure RMS. Les deux ports ne sont pas '
              'deux mesures redondantes du même prélèvement.'],
  'signals': 'RF_J2 → U9 → VRMS_J2_RAW → pont → Analog2 → acquisition',
  'formula': 'Analog2 ≈ 0,80032 × VRMS_J2_RAW',
  'note': 'R6/R7 = 75 Ω sont des charges en parallèle avec les entrées ADL5511, pas des lignes 75 Ω. L’impédance RF '
          'effective, les gains et les offsets se mesurent à la fréquence utilisée. La précision RMS à 0,01 W avec un '
          'prélèvement −40 dB reste à caractériser.',
  'source': ''},
 {'sheet': 1,
  'code': 'M10',
  'title': 'Validation commune des détecteurs',
  'refs': ['U66', 'C130'],
  'role': 'Adapter le niveau logique d’activation des deux détecteurs RMS.',
  'details': ['U66 adapte la commande d’activation issue de la logique 3,3 V à un niveau 5 V pour les deux détecteurs. Le '
              'niveau haut ENBL de l’ADL5511 doit atteindre au moins 3,6 V : une commande 3,3 V ne garantit pas '
              'l’activation. C130 découple U66.',
              'PWR5_OK passe par U53E puis U66 ; ces deux inversions font que RF_RMS_EN5V active U8/U9 lorsque la condition '
              'd’alimentation est valide. Ce signal ne transporte aucune mesure RF et ne coupe pas directement '
              'l’amplificateur.'],
  'signals': 'PWR5_OK_N → U66 → RF_RMS_EN5V',
  'formula': '',
  'note': '',
  'source': ''},
 {'sheet': 2,
  'code': 'F01',
  'title': 'Conditionnement RF J1 — deux gammes',
  'refs': ['U12', 'C40', 'R11', 'R12', 'R10', 'C35', 'C32', 'TP13'],
  'role': 'Centrer le RF et sélectionner sa sensibilité avant le tir.',
  'details': ['Le couplage capacitif et le biais 1,25 V sont conservés. Le pont 2,49 kΩ / 10 kΩ atténue au facteur 0,8006. '
              'Il laisse une marge pour les tolérances à forte puissance.',
              'L’OPA810 existant passe du gain unité au gain proche de 10,07. Le TMUX1136 sélectionne le retour de la '
              'résistance de 1 kΩ : vers la sortie pour le gain unité, ou vers VBIAS pour le gain élevé. La résistance de '
              '9,09 kΩ garde une contre-réaction même pendant la commutation.',
              'GAIN_J1_ACT=0 sélectionne nominalement 1–100 W ; =1 sélectionne 0,01–1 W, avec un coupleur −40 dB et une '
              'porteuse sinusoïdale. Ces plages ne sont pas une précision garantie. R10/R62 = 560 Ω limite le courant '
              'd’entrée des comparateurs lors d’une saturation, y compris si le rail 3,3 V manque.',
              'Les condensateurs restent près des symboles d’alimentation. Le gain réel dépend de la fréquence, du '
              'commutateur, du prélèvement et des charges ; chaque gamme doit être calibrée.'],
  'signals': 'RF_J1 → couplage / atténuation → U12 → RF1_FAST',
  'formula': 'v_cmp ≈ 1,25 V + G × (v_J1 filtré AC) ; G ≈ 0,8006 ou 8,064',
  'note': 'À 517 kHz : environ 86 mV crête à 0,01 W en gamme sensible et 0,855 V crête à 100 W en gamme haute dans le '
          'modèle nominal. L’offset et l’hystérésis des TLV3502 restent significatifs aux faibles niveaux. La commutation '
          'et la précision nécessitent des essais réels.',
  'source': 'https://www.ti.com/lit/ds/symlink/tmux1136.pdf'},
 {'sheet': 2,
  'code': 'F02',
  'title': 'Fenêtre de seuil rapide J1',
  'refs': ['R15', 'R16', 'R109', 'R110', 'R111', 'R112', 'C47', 'C48', 'TP1', 'TP2'],
  'role': 'Construire les seuils haut et bas de la protection instantanée J1.',
  'details': ['Les résistances de pondération valent maintenant 2 kΩ côté DAC, 1,78 kΩ et 30,1 kΩ côté référence et masse. '
              'C = 1 nF. Les quatre réseaux conservent leur emplacement et le DAC quatre voies est conservé.',
              'Avec des sorties DAC 0–2,5 V : VHI couvre environ 1,283–2,424 V et VLO 0,076–1,217 V. Le logiciel doit '
              'programmer une fenêtre adaptée à la gamme et aux coefficients de calibration. Les résistances ne prouvent '
              'pas la justesse du seuil en watts.'],
  'signals': 'DAC RF haut/bas → seuils U13',
  'formula': 'VHI ≈ 1,28262 + 0,456613 × VDAC_HI ; VLO ≈ 0,075849 + 0,456613 × VDAC_LO',
  'note': '',
  'source': ''},
 {'sheet': 2,
  'code': 'F03',
  'title': 'Comparaison et défaut instantané J1',
  'refs': ['U13', 'C36', 'C33', 'U76@1', 'C38'],
  'role': 'Déclencher lorsque le signal J1 sort de la fenêtre autorisée.',
  'details': ['U13 TLV3502 contient deux comparateurs : l’un surveille l’excursion haute, l’autre l’excursion basse. U76A '
              'combine leurs sorties pour former OV1_TRIP.',
              'C36/C33 découplent le comparateur et C38 le boîtier logique selon le schéma. Ce groupe produit une décision '
              'matérielle ; il ne dépend pas d’un échantillonnage ADC du STM32.',
              'Les TLV3502 sont alimentés en +5 V comme les OPA810 pour éviter l’injection dans le rail logique lors d’une '
              'saturation. Leurs sorties passent uniquement par U76 SN74LVC32A : entrées tolérantes 5 V, sorties logiques '
              '3,3 V.'],
  'signals': 'RF1_FAST + seuils → U13 → U76A → OV1_TRIP',
  'formula': '',
  'note': '',
  'source': 'https://www.ti.com/product/TLV3502'},
 {'sheet': 2,
  'code': 'F04',
  'title': 'Conditionnement RF J2 — deux gammes',
  'refs': ['U32', 'C81', 'R60', 'R61', 'R62', 'C83', 'C82', 'TP29'],
  'role': 'Centrer le RF et sélectionner sa sensibilité avant le tir.',
  'details': ['Le couplage capacitif et le biais 1,25 V sont conservés. Le pont 2,49 kΩ / 10 kΩ atténue au facteur 0,8006. '
              'Il laisse une marge pour les tolérances à forte puissance.',
              'L’OPA810 existant passe du gain unité au gain proche de 10,07. Le TMUX1136 sélectionne le retour de la '
              'résistance de 1 kΩ : vers la sortie pour le gain unité, ou vers VBIAS pour le gain élevé. La résistance de '
              '9,09 kΩ garde une contre-réaction même pendant la commutation.',
              'GAIN_J2_ACT=0 sélectionne nominalement 1–100 W ; =1 sélectionne 0,01–1 W, avec un coupleur −40 dB et une '
              'porteuse sinusoïdale. Ces plages ne sont pas une précision garantie. R10/R62 = 560 Ω limite le courant '
              'd’entrée des comparateurs lors d’une saturation, y compris si le rail 3,3 V manque.',
              'Les condensateurs restent près des symboles d’alimentation. Le gain réel dépend de la fréquence, du '
              'commutateur, du prélèvement et des charges ; chaque gamme doit être calibrée.'],
  'signals': 'RF_J2 → U32 → RF2_FAST',
  'formula': 'v_cmp ≈ 1,25 V + G × (v_J2 filtré AC) ; G ≈ 0,8006 ou 8,064',
  'note': 'À 517 kHz : environ 86 mV crête à 0,01 W en gamme sensible et 0,855 V crête à 100 W en gamme haute dans le '
          'modèle nominal. L’offset et l’hystérésis des TLV3502 restent significatifs aux faibles niveaux. La commutation '
          'et la précision nécessitent des essais réels.',
  'source': 'https://www.ti.com/lit/ds/symlink/tmux1136.pdf'},
 {'sheet': 2,
  'code': 'F05',
  'title': 'Fenêtre de seuil rapide J2',
  'refs': ['R17', 'R18', 'R114', 'R115', 'R116', 'R117', 'C91', 'C92', 'TP27', 'TP28'],
  'role': 'Définir les limites instantanées du signal réfléchi.',
  'details': ['Les résistances de pondération valent maintenant 2 kΩ côté DAC, 1,78 kΩ et 30,1 kΩ côté référence et masse. '
              'C = 1 nF. Les quatre réseaux conservent leur emplacement et le DAC quatre voies est conservé.',
              'Avec des sorties DAC 0–2,5 V : VHI couvre environ 1,283–2,424 V et VLO 0,076–1,217 V. Le logiciel doit '
              'programmer une fenêtre adaptée à la gamme et aux coefficients de calibration. Les résistances ne prouvent '
              'pas la justesse du seuil en watts.'],
  'signals': 'DAC RF J2 → seuils U33',
  'formula': 'VHI ≈ 1,28262 + 0,456613 × VDAC_HI ; VLO ≈ 0,075849 + 0,456613 × VDAC_LO',
  'note': '',
  'source': ''},
 {'sheet': 2,
  'code': 'F06',
  'title': 'Comparaison et défaut instantané J2',
  'refs': ['U33', 'C85', 'C84', 'U76@3', 'C86', 'TP30', 'R118'],
  'role': 'Produire le défaut instantané de puissance réfléchie.',
  'details': ['Les deux comparateurs U33 TLV3502 détectent les excursions hors fenêtre. U76C les rassemble en OV2_TRIP. '
              'C85/C84 et C86 sont les condensateurs locaux associés.',
              'TP30 donne accès au défaut. R118 isole la branche de retour de diagnostic ; cette observation n’est pas le '
              'chemin principal de coupure.',
              'Les TLV3502 sont alimentés en +5 V comme les OPA810 pour éviter l’injection dans le rail logique lors d’une '
              'saturation. Leurs sorties passent uniquement par U76 SN74LVC32A : entrées tolérantes 5 V, sorties logiques '
              '3,3 V.'],
  'signals': 'RF2_FAST + seuils → U33 → U76C → OV2_TRIP / OV2_TRIP_MON',
  'formula': '',
  'note': '',
  'source': ''},
 {'sheet': 2,
  'code': 'F07',
  'title': 'Présence RF avant armement — fenêtre ajustable',
  'refs': ['U14', 'C37', 'C34', 'U76@2', 'C39', 'R76', 'R77', 'R78', 'R79', 'C49', 'C50', 'TP3', 'TP4', 'R113', 'RV1'],
  'role': 'Détecter une activité RF J1 déjà présente pour interdire l’armement.',
  'details': ['U14 détecte les excursions de RF_CMP hors d’une fenêtre autour de 1,25 V. U76B regroupe les sorties en '
              'RF_EVENTS ; U46 prolonge ces événements en RF_PRESENT. Cette fonction interdit l’armement en présence '
              'd’activité ; les limites de surpuissance réglables restent distinctes.',
              'Les deux diviseurs fixes sont remplacés par une seule chaîne : HW_REF2V5 → R76 (4,99 kΩ) → seuil haut → R77 '
              '(237 Ω) → [R78 (1 kΩ) en parallèle avec RV1] → seuil bas → R79 (4,99 kΩ) → GND. Les deux résistances '
              'extérieures égales conservent le centre nominal à HW_REF2V5/2.',
              'RV1 est un Bourns 3296W-1-102LF de 1 kΩ, ajustable 25 tours, traversant et réglable par le dessus. Son '
              'curseur (2) est relié à sa borne 3. Le réglage augmente ou réduit les deux marges ensemble : environ ±29 à '
              '±86 mV nominaux, soit 1,221…1,279 V au plus étroit et 1,164…1,336 V au plus large.',
              'R77 empêche de fermer complètement la fenêtre lorsque RV1 est au minimum. R78 maintient un chemin résistif '
              'si la piste de RV1 est coupée ; dans ce cas la fenêtre peut atteindre environ ±138 mV. Cela ne constitue pas '
              'une détection de panne ni une garantie de sécurité. C49/C50 filtrent les seuils ; TP3 et TP4 permettent de '
              'les mesurer.',
              'Les TLV3502 sont alimentés en +5 V comme les OPA810 pour éviter l’injection dans le rail logique lors d’une '
              'saturation. Leurs sorties passent uniquement par U76 SN74LVC32A : entrées tolérantes 5 V, sorties logiques '
              '3,3 V.'],
  'signals': 'RF1_FAST → petite fenêtre U14 → RF_EVENTS → U46',
  'formula': 'Rmilieu = 237 Ω + (1000 Ω × rRV1)/(1000 Ω + rRV1) ; VHI/LO = 1,25 V ± 1,25 V × Rmilieu / (9,98 kΩ + Rmilieu)',
  'note': 'Régler RF coupée, puis vérifier TP3/TP4, le centre VBIAS et la détection par injection connue dans les deux '
          'gammes. Les chiffres sont nominaux : tolérances des résistances, trimmer ±10 %, offsets et hystérésis '
          's’ajoutent. Ne pas modifier ce réglage pendant un tir ; une fenêtre élargie détecte moins bien les faibles '
          'signaux.',
  'source': 'https://www.bourns.com/docs/product-datasheets/3296.pdf'},
 {'sheet': 2,
  'code': 'F08',
  'title': 'Référence analogique de sécurité',
  'refs': ['U38', 'C96', 'C97'],
  'role': 'Produire la référence HW_REF2V5 commune aux seuils et aux adaptations.',
  'details': ['U38 REF3025 crée le niveau nominal de 2,5 V. C96/C97 assurent le découplage et la stabilité prescrits par la '
              'topologie du schéma.',
              'Cette référence est utilisée dans plusieurs fonctions : fenêtres RF, réglages des voies moyennes et contrôle '
              'de rail. Sa valeur est surveillée dans la feuille interverrouillage.'],
  'signals': '+5V → U38 → HW_REF2V5',
  'formula': '',
  'note': 'La référence est un point commun de l’architecture ; sa surveillance ne rend pas tous ses modes de panne '
          'indépendants.',
  'source': 'https://www.ti.com/product/REF3025'},
 {'sheet': 2,
  'code': 'F09',
  'title': 'Point milieu des signaux RF',
  'refs': ['R13', 'R14', 'C42', 'C41', 'TP6', 'TP14'],
  'role': 'Créer le centre de fenêtre à 1,25 V.',
  'details': ['R13 et R14, égales à 10 kΩ, divisent HW_REF2V5 par deux. C42/C41 filtrent ce point ; TP6 et TP14 sont deux '
              'accès au même net VBIAS.',
              'Les amplificateurs rapides utilisent ce centre pour représenter les alternances positives et négatives du '
              'signal sur une alimentation positive. Les comparateurs travaillent autour de ce niveau.'],
  'signals': 'HW_REF2V5 → pont 1/2 → VBIAS',
  'formula': 'VBIAS = 2,5 / 2 = 1,25 V nominal',
  'note': '',
  'source': ''},
 {'sheet': 2,
  'code': 'F10',
  'title': 'DAC quatre voies des seuils RF',
  'refs': ['U17', 'C43', 'C44', 'C45', 'C46', 'R28', 'R29', 'R30', 'R31', 'TP5'],
  'role': 'Régler les quatre limites instantanées : haut et bas pour J1 et J2.',
  'details': ['U17 DAC80504 reçoit quatre codes via SPI2 : seuils haut et bas J1, puis haut et bas J2. R28 à R31 fixent les '
              'états de repos des commandes. C43 découple la logique, C44/C45 l’alimentation et C46 la référence ; TP5 '
              'permet de la mesurer.',
              'Le firmware active la référence interne 2,5 V et le gain unité. VREF_2V5 ne doit pas être confondu avec la '
              'référence séparée HW_REF2V5 de U38. Il écrit les registres, les relit puis applique les quatre codes par '
              'LDAC.',
              'Les quatre tensions réellement appliquées aux comparateurs sont ensuite vérifiées via MCP3208 CH2…CH5. '
              'CONFIG_VALID n’est levé qu’après établissement, contrôles et concordance des gammes. Une modification retire '
              'les permissions et demande un nouvel armement physique.'],
  'signals': 'STM32 SPI → U17 → quatre seuils RF',
  'formula': '',
  'note': 'Le firmware est développé et compilé. Le profil fourni est synthétique ; la version de production refuse les '
          'configurations sans calibration qualifiée.',
  'source': 'https://www.ti.com/product/DAC80504'},
 {'sheet': 2,
  'code': 'F11',
  'title': 'Regroupement des défauts RF',
  'refs': ['U76@4', 'C87', 'R119', 'TP15'],
  'role': 'Faire remonter le défaut de l’une ou l’autre entrée RF.',
  'details': ['U76D effectue le OU entre OV1_TRIP et OV2_TRIP. La sortie OV_TRIP part vers le groupe d’étirement S18, avant '
              'la décision de sécurité. C87 est un découplage local, TP15 un accès de test et R119 isole l’observation vers '
              'le STM32 (OV_TRIP_MON).',
              'Une excursion excessive sur une seule entrée suffit donc à retirer l’autorisation. Le composant U76 est un '
              'boîtier commun aux quatre portes décrites dans les groupes RF.'],
  'signals': 'OV1_TRIP OU OV2_TRIP → OV_TRIP (→ étirement S18)',
  'formula': '',
  'note': '',
  'source': ''},
 {'sheet': 2,
  'code': 'F12',
  'title': 'Connecteur auxiliaire des protections',
  'refs': ['J16'],
  'role': 'Donner accès au retour de défaut RF J2.',
  'details': ['J16 conserve sa position. Les broches 3 et 4 exposent maintenant GAIN_J1_ACT et GAIN_J2_ACT en diagnostic ; '
              '2 et 6 sont GND, 5 reste OV2_TRIP_MON, 1 reste non utilisée. Les commandes des gammes arrivent par les '
              'broches libres de J5.',
              'Ces retours montrent les états logiques mémorisés, pas une mesure indépendante du gain analogique effectif.'],
  'signals': 'J16/5 : OV2_TRIP_MON ; J16/1 : non connecté',
  'formula': '',
  'note': '',
  'source': ''},
 {'sheet': 3,
  'code': 'S01',
  'title': 'Arrêt demandé et validité du 5 V',
  'refs': ['U18', 'C53', 'R19', 'R20', 'C51', 'C52', 'R21', 'R25', 'SW1', 'U53@5'],
  'role': 'Retirer l’autorisation si le 5 V est insuffisant ou si SW1 est actionné.',
  'details': ['U18 TPS3808 surveille le +5V via R19/R20. C51/C52/C53 servent au découplage et à la temporisation ; R21 '
              'fournit le rappel de sortie. U53E crée la polarité complémentaire utilisée pour l’activation des détecteurs.',
              'SW1 est câblé comme un contact normalement ouvert qui tire STOP_N à la masse lorsqu’on appuie. R25 rappelle '
              'cette ligne au haut. Ce câblage commande un arrêt, mais ne détecte pas une rupture du fil de SW1.'],
  'signals': '+5V et STOP_N → U18 → PWR5_OK / PWR5_OK_N',
  'formula': 'Seuil nominal du pont : 0,405 × (1 + 100k/10k) = 4,455 V',
  'note': 'Ne pas assimiler ce bouton à une boucle d’arrêt d’urgence à contact normalement fermé supervisée.',
  'source': 'https://www.ti.com/product/TPS3808'},
 {'sheet': 3,
  'code': 'S02',
  'title': 'Sous-tension précise du 5 V',
  'refs': ['U63', 'R146', 'R147', 'C134'],
  'role': 'Détecter une baisse du 5 V avant que les fonctions analogiques ne sortent de leur plage prévue.',
  'details': ['U63 TPS3702 et son pont R146 = 499 Ω / R147 = 1 kΩ définissent une limite basse nominale proche de 4,848 V. '
              'C134 découple le circuit. La résistance non normalisée de 493 Ω est remplacée par 499 Ω en conservant 0,1 %.',
              'La sortie utilisée agit sur STOP_N, ce qui désarme le verrou via la chaîne de supervision. L’autre sortie du '
              'circuit est laissée non connectée selon le symbole.'],
  'signals': '+5V trop faible → STOP_N bas',
  'formula': 'Seuil UV nominal ≈ 3,234 × (1 + 487 / 1000) = 4,809 V ; bornes calculées 4,763 à 4,855 V, résistances 0,1 %.',
  'note': 'Bornes initiales seules : environ 4,763–4,855 V. Avec dérive totale 0,35 % par résistance et courant SENSE : '
          'environ 4,754–4,864 V. Les transitoires de chute doivent être vérifiés au banc.',
  'source': ''},
 {'sheet': 3,
  'code': 'S03',
  'title': 'Surtension du 5 V',
  'refs': ['U64', 'R148', 'R149', 'C135'],
  'role': 'Couper si le rail analogique devient trop élevé.',
  'details': ['U64 TPS3702 utilise son pont R148/R149 pour détecter une surtension nominale proche de 5,170 V. C135 '
              'découple son alimentation.',
              'La sortie de défaut rejoint STOP_N. La borne haute et la borne basse du groupe précédent encadrent le rail '
              '+5V ; les tolérances de référence, de résistances et l’hystérésis élargissent les valeurs réelles.'],
  'signals': '+5V trop élevé → STOP_N bas',
  'formula': 'Fenêtre nominale +5V ≈ 4,848 à 5,170 V',
  'note': 'VDD de U64 et son condensateur de découplage sont reliés au +3,3 V dans les schémas actuels. Le contrôle ERC '
          'configuré ne relève pas de violation. Les seuils et les séquences d’alimentation restent à mesurer sur banc.',
  'source': ''},
 {'sheet': 3,
  'code': 'S04',
  'title': 'Validité de l’alimentation logique',
  'refs': ['U44', 'C104', 'R83', 'R84', 'C103', 'C105', 'R87'],
  'role': 'Maintenir la logique désarmée si le 3,3 V est insuffisant.',
  'details': ['U44 TPS3808 mesure le +3V3 au moyen de R83/R84. Les condensateurs assurent découplage et délai ; R87 '
              'rappelle le net de validité commun HW_SUPPLY_OK.',
              'Le signal de sortie partage une liaison de type drain ouvert avec la surveillance de référence. L’une ou '
              'l’autre surveillance peut donc retirer HW_SUPPLY_OK.'],
  'signals': '+3V3 → U44 → HW_SUPPLY_OK',
  'formula': 'Seuil nominal = 0,405 × (1 + 68,1k/10k) = 3,163 V',
  'note': '',
  'source': ''},
 {'sheet': 3,
  'code': 'S05',
  'title': 'Validité de la référence 2,5 V',
  'refs': ['U45', 'C107', 'R85', 'R86', 'C106', 'C108'],
  'role': 'Détecter une référence analogique devenue trop basse.',
  'details': ['U45 TPS3808 surveille HW_REF2V5 avec le pont R85/R86. C106/C107/C108 assurent la temporisation et le '
              'découplage.',
              'La sortie peut forcer HW_SUPPLY_OK au bas. Cette fonction vérifie un seuil bas ; elle ne prouve pas la '
              'précision de tous les niveaux dérivés de la référence, ni tous les modes de panne de celle-ci.'],
  'signals': 'HW_REF2V5 → U45 → HW_SUPPLY_OK',
  'formula': 'Seuil nominal = 0,405 × (1 + 48,7k/10k) = 2,377 V',
  'note': '',
  'source': ''},
 {'sheet': 3,
  'code': 'S06',
  'title': 'Fenêtre de l’alimentation externe',
  'refs': ['U65', 'C136', 'R150', 'R151', 'R152', 'R153'],
  'role': 'Surveiller le 12 V avant les régulations locales.',
  'details': ['U65 TPS3700 surveille le +12V avec deux ponts. R150/R151 définissent la borne basse. R152 = 348 kΩ et R153 = '
              '10 kΩ définissent la borne haute ; leur point commun rejoint maintenant INB−, broche 4 de U65. La valeur '
              'équivalente de 358 kΩ n’est pas le critère de réglage : c’est le rapport du pont qui fixe le seuil. C136 est '
              'le découplage local.',
              'Les deux sorties de défaut agissent sur STOP_N. Une entrée hors fenêtre retire donc l’armement, même si les '
              'condensateurs des rails secondaires maintiennent momentanément une tension correcte.'],
  'signals': '+12V hors fenêtre → STOP_N bas',
  'formula': 'Limites nominales ≈ 9,88 et 14,32 V',
  'note': 'VDD de U65 et son condensateur de découplage sont reliés au +3,3 V dans les schémas actuels. Le contrôle ERC '
          'configuré ne relève pas de violation. Les seuils et les séquences d’alimentation restent à mesurer sur banc.',
  'source': 'https://www.ti.com/product/TPS3700'},
 {'sheet': 3,
  'code': 'S07',
  'title': 'Watchdog à fenêtre du STM32',
  'refs': ['U43', 'C102', 'R80', 'R81', 'R82', 'R122'],
  'role': 'Désarmer si le rythme de vie du STM32 est absent ou hors fenêtre.',
  'details': ['U43 TPS3430 contrôle les transitions WDI. R80/R81 configurent les temporisations, C102 découple le circuit '
              'et R82 rappelle WD_OK. R122 isole la branche de mesure de cet état.',
              'La configuration vise une fenêtre nominale d’environ 1,85 à 11 ms ; une stimulation de 4 ms a été utilisée '
              'dans les scénarios de simulation. Des impulsions trop rapides ou trop lentes entraînent un défaut.'],
  'signals': 'WDI → U43 → WD_OK / WD_OK_MON',
  'formula': '',
  'note': 'Un logiciel fautif qui continue à produire un rythme valide peut échapper au watchdog. Les comparaisons '
          'analogiques restent nécessaires.',
  'source': 'https://www.ti.com/lit/ds/symlink/tps3430.pdf'},
 {'sheet': 3,
  'code': 'S08',
  'title': 'Présence RF et condition de repos',
  'refs': ['U46', 'C109', 'R88', 'TP8', 'R123', 'U47@1', 'U47@2', 'U53@2'],
  'role': 'Empêcher un armement lorsqu’une émission est déjà demandée ou observée.',
  'details': ['U46 LTC6993-2 prolonge les événements RF en RF_PRESENT. R88 règle une tenue nominale proche de 9,98 µs, C109 '
              'découple le circuit ; TP8 et R123 servent à l’observation.',
              'U47A/B font le OU de RF_PRESENT, du retour HW_GATE_ACTUAL et de la demande Out. U53B inverse ce résultat '
              'pour former HW_MASTER_D, haut seulement au repos.'],
  'signals': 'RF_EVENTS → RF_PRESENT ; RF_PRESENT OU GATE OU Out → inversion → HW_MASTER_D',
  'formula': 'Maintien de présence ≈ 9,98 µs nominal',
  'note': 'Ce délai sert à reconnaître une présence RF. Il ne limite pas la durée d’un tir.',
  'source': 'https://www.analog.com/en/products/ltc6993-2.html'},
 {'sheet': 3,
  'code': 'S09',
  'title': 'Défaut RF et portes inutilisées',
  'refs': ['U47@4', 'U47@3', 'U53@1'],
  'role': 'Transmettre directement le défaut instantané RF vers la décision d’armement.',
  'details': ['U53A inverse OV_TRIP_STR, la version étirée de OV_TRIP (groupe S18), pour former OV_OK. Les anciennes fautes '
              'de moyenne et de rail négatif ont disparu.',
              'U47C/D sont les deux portes devenues inutilisées du même boîtier que U47A/B. Leurs entrées sont fixées à GND '
              'et leurs sorties sont non connectées ; elles n’ajoutent plus de conditions de sécurité.'],
  'signals': 'OV_OK = NON OV_TRIP_STR',
  'formula': '',
  'note': '',
  'source': ''},
 {'sheet': 3,
  'code': 'S10',
  'title': 'Réarmement physique et anti-rebond',
  'refs': ['SW2', 'R105', 'R124', 'C126', 'U53@3', 'U53@4'],
  'role': 'Produire un front d’acquittement propre lors d’un nouvel appui sur SW2.',
  'details': ['R105 fixe l’état de repos du bouton. R124 et C126 filtrent ses rebonds ; les inverseurs à hystérésis U53C/D '
              'remettent en forme le signal HW_ACK.',
              'Ce front horloge le verrou U58. Maintenir le bouton appuyé n’équivaut pas à une suite de nouveaux '
              'acquittements. Après un défaut, les conditions doivent redevenir valides et un nouvel appui au repos est '
              'requis.'],
  'signals': 'SW2 → filtre / Schmitt → HW_ACK',
  'formula': 'Constante RC du filtrage = 22 kΩ × 1 µF = 22 ms',
  'note': '',
  'source': ''},
 {'sheet': 3,
  'code': 'S12',
  'title': 'Validation de la configuration des seuils',
  'refs': ['U75@1', 'R27'],
  'role': 'Exiger une configuration validée et le repos des commandes du DAC RF.',
  'details': ['U75A réalise le ET de CONFIG_VALID, DAC_CS_N et DAC_LDAC_N. La quatrième entrée, anciennement dédiée au DAC '
              'de moyenne supprimé, est reliée au +3,3 V. R27 garde CONFIG_VALID bas par défaut.',
              'Une écriture des seuils RF ou une dévalidation logicielle efface l’armement. Un nouvel appui physique au '
              'repos est nécessaire ensuite.'],
  'signals': 'CONFIG_OK = CONFIG_VALID ET DAC_CS_N ET DAC_LDAC_N',
  'formula': '',
  'note': 'CONFIG_VALID reste une déclaration du logiciel ; les lectures ADC et la calibration doivent vérifier les niveaux '
          'réels.',
  'source': ''},
 {'sheet': 3,
  'code': 'S13',
  'title': 'Décision centrale d’effacement',
  'refs': ['U74@1', 'U53@6', 'TP9'],
  'role': 'Effacer le verrou dès qu’une des huit conditions de sécurité disparaît.',
  'details': ['U74 est une NAND huit entrées, suivie de l’inverseur U53F. Sept entrées contrôlent PWR5_OK, HW_SUPPLY_OK, '
              'WD_OK, OV_OK, CONFIG_OK et les concordances de gain J1/J2. La huitième entrée est fixée au +3,3 V après '
              'suppression de S11.',
              'CLEAR_N vaut 1 si toutes les conditions sont valides. Une seule condition basse efface immédiatement ARMED. '
              'J20 permet d’observer les sept conditions et CLEAR_N.'],
  'signals': 'Huit conditions → U74 / U53F → CLEAR_N',
  'formula': 'CLEAR_N = PWR5_OK ET HW_SUPPLY_OK ET WD_OK ET OV_OK ET CONFIG_OK ET GAIN_J1_OK ET GAIN_J2_OK',
  'note': '',
  'source': 'https://www.ti.com/product/CD74HC30'},
 {'sheet': 3,
  'code': 'S14',
  'title': 'Mémoire matérielle d’armement',
  'refs': ['U58', 'C123', 'R32', 'TP7', 'R125', 'R127', 'TP10'],
  'role': 'Mémoriser l’armement et le perdre sur défaut sans attendre le STM32.',
  'details': ['U58 est la bascule unique de sécurité. HW_ACK commande son horloge ; HW_MASTER_D exige le repos au moment du '
              'front. CLEAR_N possède un chemin d’effacement asynchrone.',
              'C123 découple le boîtier et R32 fixe un état bas de l’armement. TP7 expose ARMED ; TP10 fournit un GND de '
              'mesure. R125/R127 isolent les retours ARMED_MON et Blanking_MON.'],
  'signals': 'Au front HW_ACK : ARMED ← HW_MASTER_D ; si CLEAR_N = 0 : ARMED ← 0',
  'formula': '',
  'note': 'Un état armé n’est pas une émission : il faut aussi Out et une entrée GATE pour produire la sortie.',
  'source': ''},
 {'sheet': 3,
  'code': 'S15',
  'title': 'Autorisation finale d’émission',
  'refs': ['U75@2'],
  'role': 'Combiner armement, demande et validité avant le pilote GATE.',
  'details': ['U75B réalise le ET de ARMED, Out, WD_OK et CLEAR_N. Son résultat Blanking rejoint U27 dans la feuille '
              'interface ampli.',
              'Le nom historique Blanking est trompeur si on le lit comme une demande d’arrêt : dans ce circuit, un niveau '
              'haut autorise le passage du GATE. Un niveau bas bloque ce passage.'],
  'signals': 'Blanking = ARMED ET Out ET WD_OK ET CLEAR_N',
  'formula': '',
  'note': 'La polarité du connecteur et le délai d’extinction de l’amplificateur réel doivent être vérifiés au banc.',
  'source': ''},
 {'sheet': 3,
  'code': 'S16',
  'title': 'Alimentations des boîtiers logiques',
  'refs': ['U47@5', 'U53@7', 'U74@2', 'U75@3', 'C110', 'C118', 'C156', 'C157'],
  'role': 'Montrer les broches d’alimentation des portes déjà utilisées sur cette feuille.',
  'details': ['Ces quatre symboles correspondent aux broches d’alimentation des boîtiers U47, U53, U74 et U75. '
              'C110/C118/C156/C157 sont leurs découplages locaux.',
              'Il ne s’agit pas de quatre fonctions logiques supplémentaires. Sur le futur PCB, chaque condensateur doit '
              'être associé au boîtier correspondant, même si les différentes portes sont distribuées sur le schéma.'],
  'signals': '+3V3 et GND → quatre boîtiers logiques',
  'formula': '',
  'note': '',
  'source': ''},
 {'sheet': 4,
  'code': 'I01',
  'title': 'Pilote GATE de l’amplificateur',
  'refs': ['J6', 'J7', 'U27', 'C65', 'R35', 'R36', 'R37', 'R38'],
  'role': 'Ne transmettre le GATE entrant que lorsque la sécurité autorise l’émission.',
  'details': ['J6 reçoit TXgateIn. U27, porte ET AHCT alimentée en 5 V, combine ce signal avec Blanking. R35 = 33 Ω isole '
              'la sortie vers J7 ; R36/R37/R38 imposent les états bas. C65 est son découplage.',
              'Les deux connecteurs et la porte sont maintenant alignés dans le sens du signal. Lorsque Blanking tombe, le '
              'niveau logique de sortie est forcé bas ; la fin de RF dépend ensuite du comportement de l’amplificateur.',
              'La spécification Tomco T002968 indique une entrée GATE avec pull-down interne 10 kΩ, commune au coaxial et '
              'au DB25/20. Avec R37, la charge est environ 5 kΩ ; ne pas ajouter de terminaison 50 Ω. Le signal nommé '
              'Blanking est une autorisation active à 1.'],
  'signals': 'TXgateOut = TXgateIn ET Blanking ; J6 → U27 → J7',
  'formula': '',
  'note': '',
  'source': ''},
 {'sheet': 4,
  'code': 'I02',
  'title': 'Commande du relais de permission',
  'refs': ['Q1', 'R33', 'R34', 'C14', 'C15'],
  'role': 'Activer U4 lorsque la carte est armée.',
  'details': ['ARMED commande la grille de Q1 via R33. Q1 ramène SSR_RETURN à la masse et permet le courant dans la '
              'commande A1/A2 de U4. R34 garde Q1 éteint si sa commande est absente.',
              'C14/C15 découplent le 5 V. Le relais suit l’armement général ; les impulsions GATE sont traitées par I01. Le '
              'second relais U5 et sa sortie de statut ont été supprimés.'],
  'signals': 'ARMED → R33 → Q1 → SSR_RETURN',
  'formula': '',
  'note': '',
  'source': ''},
 {'sheet': 4,
  'code': 'I03',
  'title': 'Contact de permission ampli',
  'refs': ['U4', 'D1', 'J13', 'R39'],
  'role': 'Commander le contact SHUTDOWN de l’interface TOMCO.',
  'details': ['U4 est un relais statique Finder 34.81.7.005.9024 (entrée 5 V, sortie DC 24 V ; la référence 7048 d’origine '
              'n’existe pas en commande 5 V). Son contact relie TOMCO_AUX5_AU à SHUTDOWN_N quand son entrée est activée. '
              'R39 rappelle SHUTDOWN_N au bas ; D1 protège l’entrée contre une polarité inverse.',
              'J13/1, /2 et /3 portent respectivement AUX, SHUTDOWN et TOMCO_GND (broches 18, 19 et 21 du DB25 Tomco). '
              'TOMCO_AUX5_AU est le +5 V auxiliaire du Tomco après le contact d’arrêt d’urgence du groupe I06.'],
  'signals': 'ARMED → U4 ; TOMCO_AUX5 → contact → SHUTDOWN_N',
  'formula': '',
  'note': 'La permission réelle et sa polarité doivent être confirmées avec le modèle exact d’amplificateur. Ne pas '
          'confondre le relais statique avec une bobine à diode de roue libre.',
  'source': ''},
 {'sheet': 5,
  'code': 'A01',
  'title': 'Tampons et acquisition des deux RMS',
  'refs': ['U29@1', 'U29@2', 'R136', 'R137', 'R40', 'R41', 'C66', 'C67', 'TP17', 'TP18'],
  'role': 'Transmettre les deux tensions RMS à l’ADC et au STM32 sans charger directement les détecteurs.',
  'details': ['U29A/B MCP6004 tamponnent les mesures conditionnées J1/J2. R136/R137 = 1 kΩ isolent les copies directes vers '
              'le STM32. R40/R41 = 100 Ω et C66/C67 = 1 nF filtrent les entrées CH0/CH1 du MCP3208.',
              'TP17/TP18 donnent accès aux voies ADC. La constante de 100 ns de ces petits RC ne représente pas le temps de '
              'réponse global, qui inclut les détecteurs RMS et leurs filtres.',
              'L’ADC1 interne lit PA0/J1 puis PA1/J2 à 200 000 paires/s nominales avec DMA. Les deux conversions sont '
              'successives. Le MCP3208 lit ces mêmes mesures à cadence de diagnostic. Il ne s’agit pas de numériser '
              'directement le RF à 517 kHz.'],
  'signals': 'RMS J1/J2 → U29A/B → CH0/CH1 et copies STM32',
  'formula': 'RC local ADC = 100 Ω × 1 nF = 100 ns',
  'note': '',
  'source': ''},
 {'sheet': 5,
  'code': 'A02',
  'title': 'Relecture des quatre seuils RF',
  'refs': ['R42', 'R43', 'R44', 'R45', 'C68', 'C69', 'C70', 'C71', 'TP19', 'TP20', 'TP21', 'TP22'],
  'role': 'Mesurer les seuils réellement présents sur les comparateurs rapides.',
  'details': ['R42 à R45 = 1 kΩ et C68 à C71 = 100 nF filtrent les quatre seuils avant CH2 à CH5. TP19 à TP22 donnent les '
              'accès de contrôle correspondants.',
              'CH2/CH3 observent les seuils J1 ; CH4/CH5 observent J2. Le temps d’établissement comprend ces RC et '
              'l’impédance des ponts qui génèrent les seuils. Il faut attendre leur stabilisation après une écriture DAC.'],
  'signals': 'Seuils J1 haut/bas et J2 haut/bas → CH2…CH5',
  'formula': 'RC de chaque branche seule = 1 kΩ × 100 nF = 100 µs',
  'note': '',
  'source': ''},
 {'sheet': 5,
  'code': 'A03',
  'title': 'Relecture des alimentations',
  'refs': ['U29@3', 'U29@4', 'R48', 'R49', 'R50', 'R51', 'R46', 'R47', 'C72', 'C73', 'TP23', 'TP24'],
  'role': 'Suivre les niveaux +5V et +3V3 avec les deux dernières entrées ADC.',
  'details': ['R48/R49 et R50/R51 divisent les deux rails par deux. U29C/D tamponnent les ponts avant les filtres R46/C72 '
              'et R47/C73.',
              'CH6 observe donc environ 2,5 V pour un rail 5 V et CH7 environ 1,65 V pour un rail 3,3 V. TP23/TP24 '
              'permettent la vérification. Ces lectures de diagnostic s’ajoutent aux superviseurs autonomes.'],
  'signals': '+5V/2 → CH6 ; +3V3/2 → CH7',
  'formula': 'Ponts nominaux 10 kΩ / 10 kΩ : gain = 0,5',
  'note': '',
  'source': ''},
 {'sheet': 5,
  'code': 'A04',
  'title': 'ADC huit voies et référence',
  'refs': ['U28', 'U30', 'C74', 'C75', 'C76', 'C77', 'R52', 'R53', 'TP16'],
  'role': 'Numériser les huit mesures pour leur lecture par le STM32.',
  'details': ['U28 MCP3208 est un ADC 12 bits à huit voies multiplexées. Les huit tensions ne sont donc pas acquises '
              'strictement au même instant. U30 REF3030 fournit la référence nominale de 3 V, accessible sur TP16.',
              'C74/C75 découplent l’ADC ; C76/C77 accompagnent la référence. R52 fixe l’état de repos de CS et R53 isole la '
              'ligne MISO. La liaison SPI transmet les résultats au STM32.',
              'Ordre des voies : CH0 RMS J1 ; CH1 RMS J2 ; CH2/CH3 seuil haut/bas J1 ; CH4/CH5 seuil haut/bas J2 ; CH6 +5 '
              'V/2 ; CH7 +3,3 V/2. Le firmware lit une voie par milliseconde, soit un scan nominal de 8 ms, puis envoie les '
              'diagnostics au PC à 10 Hz.'],
  'signals': 'CH0…CH7 → MCP3208 → SPI ; U30 → VREF',
  'formula': 'Pas idéal = 3 V / 4096 ≈ 0,732 mV',
  'note': 'La résolution n’est pas la précision absolue : référence, offsets, bruit et étalonnage s’y ajoutent.',
  'source': 'https://www.microchip.com/en-us/product/MCP3208'},
 {'sheet': 5,
  'code': 'A05',
  'title': 'Alimentation du tampon quadruple',
  'refs': ['U29@5', 'C78', 'C79'],
  'role': 'Découpler les quatre amplificateurs de mesure U29A à U29D.',
  'details': ['U29E est le symbole des broches d’alimentation du boîtier MCP6004. C78/C79 fournissent le découplage local.',
              'Les quatre amplificateurs partagent ce boîtier et son alimentation. Les symboles séparés du schéma '
              'facilitent la lecture mais ne créent pas quatre alimentations indépendantes.'],
  'signals': 'Alimentation analogique → U29',
  'formula': '',
  'note': '',
  'source': ''},
 {'sheet': 5,
  'code': 'A06',
  'title': 'Retours des commandes GATE',
  'refs': ['U31', 'C80', 'R54', 'R55', 'R56', 'R57', 'R58', 'R59', 'TP25', 'TP26'],
  'role': 'Observer les niveaux logiques à l’entrée et à la sortie du pilote d’émission.',
  'details': ['R54/R55 limitent les courants vers U31, un double tampon à hystérésis alimenté en 3,3 V avec entrées '
              'tolérantes au 5 V. R58/R59 imposent les rappels bas et R56/R57 isolent les sorties de mesure ; TP25/TP26 en '
              'donnent l’accès. C80 découple U31.',
              'HW_GATE_ACTUAL est prélevé avant la résistance d’isolement du retour vers le STM32. Il sert à refuser '
              'l’armement si une commande de sortie est déjà constatée haute.'],
  'signals': 'TXgateIn / TXgateOut → U31 → retours GATE et HW_GATE_ACTUAL',
  'formula': '',
  'note': 'Ces retours observent des tensions logiques. Ils ne prouvent ni l’extinction RF de l’ampli ni l’absence de '
          'puissance acoustique.',
  'source': ''},
 {'sheet': 0,
  'code': 'P07',
  'title': 'Pré-régulateur 12 V → 6,5 V',
  'refs': ['U80', 'C161', 'C162'],
  'role': 'Prendre la chute de tension du 12 V avant le régulateur 5 V pour limiter l’échauffement.',
  'details': ['U80 est un convertisseur à découpage TRACO TSR 0.5-2465 (6,5 V, 0,5 A, boîtier SIP-3). C161 filtre son '
              'entrée 12 V, C162 sa sortie 6,5 V.',
              'Le rail +6V5 alimente uniquement U7. Un LDO de 12 V à 5 V dissiperait (12 − 5) × I, soit jusqu’à 1,75 W à '
              '250 mA dans un boîtier 2 × 2 mm : ce n’est pas tenable. Avec ce pré-régulateur, U7 ne dissipe plus que (6,5 '
              '− 5) × I.'],
  'signals': '+12V → U80 → +6V5_RAW → U83 → +6V5',
  'formula': 'Pdiss(U7) ≈ (6,5 − 5) × I = 0,23 à 0,38 W pour 150 à 250 mA',
  'note': 'Le courant total du +5V (Nucleo par E5V, deux ADL5511, deux OPA810, DAC, relais) doit être mesuré : 0,5 A est la '
          'limite du TSR. Le bruit de commutation sur +5V doit être contrôlé sur la voie RMS.',
  'source': 'https://www.tracopower.com/products/tsr0.5.pdf'},
 {'sheet': 2,
  'code': 'F13',
  'title': 'Commutation de gamme des voies rapides J1 et J2',
  'refs': ['U77', 'R154', 'R155', 'R156', 'R157', 'C158', 'R158', 'R159'],
  'role': 'Choisir, pour chaque voie, entre une gamme 1–100 W (gain 0,8) et une gamme sensible 0,01–1 W (gain 8).',
  'details': ['U77 TMUX1136 contient deux commutateurs. Pour chaque voie, le retour de la résistance Rg (R155 ou R157) va '
              'soit vers la sortie de l’OPA810 (ACT = 0 : gain d’amplificateur 1), soit vers VBIAS (ACT = 1 : gain 1 + '
              '9,09k/(1k + Ron) ≈ 10).',
              'La résistance de contre-réaction R154 ou R156 reste connectée pendant la commutation : l’amplificateur ne '
              'perd jamais sa boucle. Le pont d’entrée donne 0,80 : gain total proche de 0,80 (gamme haute) ou de 8,06 '
              '(gamme sensible). La commutation ne se fait jamais pendant un tir.',
              'C158 découple le +5V du commutateur. Ron, les capacités du commutateur et la fréquence modifient le gain '
              'réel : il se calibre par voie, par gamme et par fréquence.',
              'R158/R159 = 100 kΩ sont les rappels au bas des commandes ACT, placés près des commutateurs analogiques de '
              'chaque voie. Ils appartiennent à ce groupe de sélection du gain ; ils n’imposent pas les demandes REQ du '
              'STM32.'],
  'signals': 'GAIN_J1_ACT / GAIN_J2_ACT → U77 → gain des OPA810',
  'formula': 'Gain AOP = 1 (ACT = 0) ou 1 + 9090 / (1000 + Ron) ≈ 10,07 (ACT = 1)',
  'note': 'Le bit ACT ne mesure pas le gain analogique réel : un commutateur bloqué ou une gamme cohérente mais erronée ne '
          'sont pas détectés. Un essai avec injection RF connue est nécessaire.',
  'source': 'https://www.ti.com/product/TMUX1136'},
 {'sheet': 2,
  'code': 'F14',
  'title': 'Mémoire et concordance des gammes',
  'refs': ['U78', 'U79', 'R160', 'R161', 'C159', 'C160', 'U82', 'C166'],
  'role': 'Mémoriser la gamme validée pour chaque voie et empêcher le tir si la gamme demandée diffère de la gamme '
          'mémorisée.',
  'details': ['U78 est un seul boîtier SN74HC74 à deux mémoires : U78A pour J1 et U78B pour J2. Les entrées D reçoivent '
              'GAIN_Jx_REQ (demande STM32). Au front montant de CONFIG_VALID, chaque mémoire copie REQ dans sa sortie Q, '
              'GAIN_Jx_ACT. Entre deux fronts, ACT reste mémorisé et commande le TMUX du groupe F13.',
              'PWR5_OK bas efface les deux mémoires par leurs entrées CLR : les sorties ACT reviennent à zéro. Les entrées '
              'de préréglage S sont maintenues inactives au +3,3 V. Le symbole U78C montre uniquement les broches '
              'd’alimentation du même boîtier ; C159 est son découplage local.',
              'U79 est un second boîtier contenant deux portes XOR : U79A vérifie J1 et U79B vérifie J2. Chaque porte '
              'reçoit REQ et l’inverse de la ligne GAIN_Jx_ACT elle-même, relue par l’inverseur U82 (SN74LVC2G04, '
              'GAIN_Jx_ACT_N). Cette ligne est celle qui pilote la broche SEL du TMUX1136 : un court-circuit sur elle est '
              'donc vu. Ce câblage donne OK = 1 lorsque REQ et ACT sont identiques. U79C représente son alimentation ; C160 '
              'découple ce boîtier. U82A/U82B sont les deux inverseurs, U82C leur alimentation, C166 leur découplage.',
              'R160/R161 = 10 kΩ rappellent les deux demandes REQ à zéro si les sorties STM32 flottent. Les résistances '
              'R158/R159, proches des commutateurs et reliées aux ACT, sont décrites dans F13 plutôt que dans ce cadre.',
              'Si REQ change sans nouvelle validation, ACT conserve l’ancienne gamme et OK tombe à zéro. La chaîne S13 '
              'efface l’armement en matériel. Revenir à une demande cohérente ne réarme pas : une nouvelle procédure de '
              'configuration et un acquittement physique restent nécessaires.',
              'U82 inverse les lignes GAIN_Jx_ACT qui pilotent effectivement le TMUX ; U79 compare ces retours inversés aux '
              'demandes. Les sorties /Q de U78 sont inutilisées. Ce contrôle relit la ligne de sélection, sans mesurer le '
              'gain analogique interne du TMUX.'],
  'signals': 'GAIN_Jx_REQ + CONFIG_VALID → U78 → GAIN_Jx_ACT ; U79 → GAIN_Jx_OK',
  'formula': 'GAIN_Jx_OK = REQ XOR NON(ACT lu sur la ligne SEL) : OK = 1 si REQ = ACT ; OK = 0 sinon',
  'note': 'Ce bloc vérifie des états logiques. Il ne mesure pas le gain réel de l’AOP ni la position électrique effective '
          'du commutateur analogique. Les demandes et validations se changent uniquement RF coupée.',
  'source': 'https://www.ti.com/product/SN74HC74'},
 {'sheet': 3,
  'code': 'S17',
  'title': 'Arrêt d’urgence externe, canal 1 (boucle surveillée)',
  'refs': ['J18', 'R162', 'R163', 'C163', 'U81', 'C164'],
  'role': 'Déclencher STOP_N si la boucle normalement fermée de l’arrêt d’urgence s’ouvre : contact actionné, câble coupé '
          'ou connecteur débranché.',
  'details': ['La boucle externe relie les deux contacts de J18. R162 (1 kΩ) tire une extrémité vers +3,3 V ; l’autre '
              'extrémité va à l’entrée de U81 avec R163 (10 kΩ) vers GND et C163 (100 nF) pour filtrer les parasites.',
              'Boucle fermée : l’entrée de U81 est haute, sa sortie à drain ouvert est relâchée et STOP_N reste haut grâce '
              'à R25. Boucle ouverte, câble coupé ou connecteur absent : R163 tire l’entrée au bas, U81 abaisse STOP_N et '
              'le système se désarme.',
              'STOP_N alimente le superviseur U18, les superviseurs U63/U64 et U65 : le défaut est donc traité comme la '
              'demande d’arrêt de SW1. C164 est le découplage de U81.'],
  'signals': 'J18 ⇄ boucle NC → U81 → STOP_N',
  'formula': 'Boucle fermée : V(entrée) = 3,3 × 10/(10 + 1) ≈ 3,0 V ; boucle ouverte : 0 V',
  'note': 'Sans boucle branchée (ou sans strap entre les deux bornes de J18), la carte reste en arrêt permanent. Ce canal '
          'ne remplace pas le canal 2 (I06), qui est indépendant de toute l’électronique.',
  'source': 'https://www.ti.com/product/SN74LVC1G07'},
 {'sheet': 3,
  'code': 'S18',
  'title': 'Étirement des impulsions OV_TRIP',
  'refs': ['D3', 'C165', 'R164'],
  'role': 'Prolonger les événements de surpuissance pour leur traitement par la logique aval.',
  'details': ['D3 (Schottky BAT54HT1G) charge C165 = 22 pF lors d’une impulsion OV_TRIP. R164 = 47 kΩ décharge le nœud ; la '
              'constante RC nominale seule est 1,034 µs. Avec les 5 pF de charge supposés dans le modèle, elle devient '
              'environ 1,27 µs.',
              'Les essais LTspice enregistrés explorent des impulsions de quelques nanosecondes et l’étirement obtenu avec '
              'des modèles simplifiés. Ils ne garantissent pas qu’une impulsion arbitrairement courte soit détectée par la '
              'diode et toute la logique réelle.',
              'Le signal étiré, OV_TRIP_STR, entre dans U53A. Le STM32 observe toujours OV_TRIP brut sur OV_TRIP_MON.'],
  'signals': 'OV_TRIP → D3 → OV_TRIP_STR',
  'formula': 'τ RC seul = 47 kΩ × 22 pF ≈ 1,03 µs ; avec charge modélisée 5 pF : ≈ 1,27 µs',
  'note': 'Le modèle de simulation est idéalisé (diode générique, seuils de porte supposés) : la dispersion réelle des '
          'composants et le chemin complet jusqu’à GATE restent à mesurer.',
  'source': ''},
 {'sheet': 4,
  'code': 'I06',
  'title': 'Arrêt d’urgence externe, canal 2 (en série avec l’interlock Tomco)',
  'refs': ['J19'],
  'role': 'Couper physiquement le +5 V auxiliaire du Tomco, indépendamment de toute électronique de la carte.',
  'details': ['J19 reçoit un deuxième contact normalement fermé, à ouverture forcée, du même coup-de-poing que J18. Il est '
              'en série entre TOMCO_AUX5 (J13/1) et l’entrée du contact U4.',
              'Arrêt d’urgence actionné, câble coupé ou connecteur débranché : l’autorisation envoyée à SHUTDOWN_N est '
              'interrompue, quelle que soit la décision du STM32 ou de la logique.'],
  'signals': 'TOMCO_AUX5 → J19 → TOMCO_AUX5_AU → U4',
  'formula': '',
  'note': 'Sans arrêt d’urgence branché (ou sans strap entre les deux bornes de J19), le Tomco ne reçoit jamais son '
          'autorisation. Le contact doit être à ouverture forcée (IEC 60947-5-5).',
  'source': ''},
 {'sheet': 6,
  'code': 'N01',
  'title': 'Support Nucleo CN7',
  'refs': ['J14'],
  'role': 'Recevoir le connecteur Morpho CN7 de la Nucleo F401RE (2 × 19, pas 2,54 mm).',
  'details': ['J14 est un support femelle traversant. Sa numérotation est celle de la face d’accouplement : la pastille 1 '
              'correspond à la broche 2 de CN7, la pastille 2 à la broche 1, et ainsi de suite par paires.',
              'Signaux repris (broche CN7 → net) : 6 → +5V (E5V), 28 → Analog1_MCU (PA0), 30 → Analog2_MCU (PA1), 32 → '
              'GAIN_J1_REQ (PA4), 34 → GAIN_J2_REQ (PB0), 36 → GAIN_J1_ACT (PC1), 38 → GAIN_J2_ACT (PC0), 35 → OV_TRIP_MON '
              '(PC2), 37 → ARMED_MON (PC3) et les masses. Les autres broches ne sont pas connectées.'],
  'signals': 'Nucleo CN7 ↔ nets de la carte',
  'formula': '',
  'note': 'E5V est alimenté par la carte : JP5 de la Nucleo en position E5V (2–3) et JP1 retiré, selon UM1724. PC0/PC1 '
          'dépendent des ponts soudés de la Nucleo : à vérifier. Ne pas relier les 3,3 V des deux cartes.',
  'source': 'https://www.st.com/resource/en/user_manual/um1724-stm32-nucleo64-boards-mb1136-stmicroelectronics.pdf'},
 {'sheet': 6,
  'code': 'N02',
  'title': 'Support Nucleo CN10',
  'refs': ['J15'],
  'role': 'Recevoir le connecteur Morpho CN10 de la Nucleo F401RE (2 × 19, pas 2,54 mm).',
  'details': ['J15 reprend la même numérotation par paires que J14.',
              'Signaux repris (broche CN10 → net) : 1 → DAC_LDAC_N (PC9), 2 → ADC_CS_N (PC8), 3 → GATE_IN_MON (PB8), 4 → '
              'RF_PRESENT_MON (PC6), 5 → GATE_OUT_MON (PB9), 16 → DAC_CS_N (PB12), 19 → CONFIG_VALID (PC7), 21 → TX (PA9), '
              '23 → RF_EVENTS_MON (PA8), 25 → WD (PB10), 26 → SPI2_MOSI (PB15), 27 → RESERVED_RESET (PB4), 28 → SPI2_MISO '
              '(PB14), 29 → Out (PB5), 30 → SPI2_SCK (PB13), 33 → RX (PA10), plus les masses.'],
  'signals': 'Nucleo CN10 ↔ nets de la carte',
  'formula': '',
  'note': 'Ces correspondances reprennent exactement firmware/stm32f401/pinmap.csv (24 signaux sur 24 vérifiés par script).',
  'source': ''},
 {'sheet': 6,
  'code': 'N03',
  'title': 'Fixations mécaniques de la Nucleo',
  'refs': ['H1', 'H2', 'H3'],
  'role': 'Maintenir la Nucleo à la bonne hauteur sur les supports.',
  'details': ['Trois trous non métallisés de 2,2 mm pour vis et entretoises M2 isolantes (diamètre extérieur conseillé 4 mm '
              'au plus). Leur position reprend les trois fixations de la Nucleo 70 × 82,5 mm.',
              'La hauteur de 12 mm du modèle 3D est illustrative : choisir la référence des entretoises puis confirmer '
              'l’engagement des broches avant fabrication.'],
  'signals': '',
  'formula': '',
  'note': '',
  'source': ''},
 {'sheet': 0,
  'code': 'P08',
  'title': 'Protection du rail 6,5 V',
  'refs': ['U83', 'R165', 'R166', 'R167', 'C167', 'C168'],
  'role': 'Couper la transmission d’une surtension et limiter le courant du rail.',
  'details': ['Le TPS259630DDAR reçoit le rail brut du régulateur et alimente le rail protégé. Le pont résistif surveille '
              'son entrée sur OVLO ; EN est relié à l’entrée. Une surtension ouvre le transistor de passage au lieu de '
              'demander à une petite Zener de dissiper le défaut.',
              'La résistance ILM fixe la limite de courant. Le condensateur 33 nF règle la montée de sortie ; le 47 µF / 16 '
              'V fournit une réserve locale. La sortie FLT à drain ouvert peut abaisser STOP_N. Les temps de réponse '
              'constructeur sont typiques : les transitoires, la thermique et le comportement en panne doivent être '
              'vérifiés au banc.'],
  'signals': 'Rail RAW → protection → rail distribué ; FLT → STOP_N',
  'formula': 'OVLO nominal = 7,188 V ; limite de courant nominale ≈ 0,452 A',
  'note': 'Les protections D61/D62 ont été supprimées. Ne pas assimiler les calculs et le modèle fonctionnel à une '
          'qualification physique.',
  'source': 'https://www.ti.com/lit/ds/symlink/tps2596.pdf'},
 {'sheet': 0,
  'code': 'P09',
  'title': 'Protection du rail 5 V',
  'refs': ['U84', 'R168', 'R169', 'R170', 'C169', 'C170'],
  'role': 'Couper la transmission d’une surtension et limiter le courant du rail.',
  'details': ['Le TPS259630DDAR reçoit le rail brut du régulateur et alimente le rail protégé. Le pont résistif surveille '
              'son entrée sur OVLO ; EN est relié à l’entrée. Une surtension ouvre le transistor de passage au lieu de '
              'demander à une petite Zener de dissiper le défaut.',
              'La résistance ILM fixe la limite de courant. Le condensateur 33 nF règle la montée de sortie ; le 47 µF / 16 '
              'V fournit une réserve locale. La sortie FLT à drain ouvert peut abaisser STOP_N. Les temps de réponse '
              'constructeur sont typiques : les transitoires, la thermique et le comportement en panne doivent être '
              'vérifiés au banc.'],
  'signals': 'Rail RAW → protection → rail distribué ; FLT → STOP_N',
  'formula': 'OVLO nominal = 5,280 V ; limite de courant nominale ≈ 0,400 A',
  'note': 'Les protections D61/D62 ont été supprimées. Ne pas assimiler les calculs et le modèle fonctionnel à une '
          'qualification physique.',
  'source': 'https://www.ti.com/lit/ds/symlink/tps2596.pdf'},
 {'sheet': 0,
  'code': 'P10',
  'title': 'Protection du rail 3,3 V',
  'refs': ['U85', 'R171', 'R172', 'R173', 'C171', 'C172'],
  'role': 'Couper la transmission d’une surtension et limiter le courant du rail.',
  'details': ['Le TPS259630DDAR reçoit le rail brut du régulateur et alimente le rail protégé. Le pont résistif surveille '
              'son entrée sur OVLO ; EN est relié à l’entrée. Une surtension ouvre le transistor de passage au lieu de '
              'demander à une petite Zener de dissiper le défaut.',
              'La résistance ILM fixe la limite de courant. Le condensateur 33 nF règle la montée de sortie ; le 47 µF / 16 '
              'V fournit une réserve locale. La sortie FLT à drain ouvert peut abaisser STOP_N. Les temps de réponse '
              'constructeur sont typiques : les transitoires, la thermique et le comportement en panne doivent être '
              'vérifiés au banc.'],
  'signals': 'Rail RAW → protection → rail distribué ; FLT → STOP_N',
  'formula': 'OVLO nominal = 3,660 V ; limite de courant nominale ≈ 0,126 A',
  'note': 'Les protections D61/D62 ont été supprimées. Ne pas assimiler les calculs et le modèle fonctionnel à une '
          'qualification physique.',
  'source': 'https://www.ti.com/lit/ds/symlink/tps2596.pdf'},
 {'sheet': 3,
  'code': 'S19',
  'title': 'Connecteur de diagnostic des sécurités',
  'refs': ['J20'],
  'role': 'Observer les sept conditions de sécurité et CLEAR_N sans sonder les pattes des circuits.',
  'details': ['Broches 1 à 8 : PWR5_OK, HW_SUPPLY_OK, WD_OK, GAIN_J1_OK, GAIN_J2_OK, OV_OK, CONFIG_OK, CLEAR_N. Broches 9 '
              'et 10 : GND.',
              'Ce sont des sorties de diagnostic logiques 3,3 V, reliées directement aux réseaux de sécurité. Utiliser une '
              'sonde haute impédance ; une charge ou un court-circuit peut influencer la protection.'],
  'signals': 'Sept conditions + CLEAR_N + deux masses',
  'formula': '',
  'note': 'S11 et HW_CAL_OK ont été supprimés ; la huitième entrée de U74 est fixée au niveau haut.',
  'source': ''}]
