"""Descriptions de la révision native 356 composants. Sources: schémas et fiches fabricants."""
GROUPS=[]
def G(sheet,code,title,refs,role,details,signals='',formula='',note='',source=''):
 GROUPS.append(dict(sheet=sheet,code=code,title=title,refs=refs.split(),role=role,details=details,signals=signals,formula=formula,note=note,source=source))
G(0,'P01','Entrée et réserve du 12 V','J4 C1 C2','Recevoir l’alimentation externe et absorber une partie des variations locales.',[
'J4 distribue le +12V et le retour GND. C1 et C2 constituent le découplage de cette entrée : les appels de courant commencent ainsi par puiser dans une réserve proche des circuits.',
'Ce groupe alimente les régulateurs et le générateur de tension négative. Il ne mesure ni la puissance RF ni la puissance acoustique. La tenue de l’alimentation externe, ses protections et son isolation ne sont pas démontrées par ces deux condensateurs.'], 'J4 → +12V / GND')
G(0,'P02','Régulation analogique 5 V','U7 C12 C13 R138 R139','Fabriquer le rail +5V utilisé par les mesures et les interfaces.',[
'U7 TPS7A2601 abaisse le +12V. C12 et C13 stabilisent et découplent son entrée et sa sortie. R138 et R139 forment le pont de retour : leur implantation est désormais rapprochée du régulateur.',
'La dissipation suit approximativement (12−5) × I. Le calcul thermique final dépend du courant réel, du cuivre et du boîtier : le schéma seul ne le clôt pas.'], '+12V → U7 → +5V', 'Vsortie ≈ 1,24 × (1 + 30,3k / 10k) = 4,997 V nominal',source='https://www.ti.com/product/TPS7A26')
G(0,'P03','Régulation logique 3,3 V','U1 C5 C6','Alimenter la logique et les interfaces numériques.',[
'U1 UA78M33 reçoit ici le +12V directement. C5 et C6 sont ses condensateurs locaux. Le rail +3V3 alimente notamment les portes logiques, le watchdog et les interfaces côté STM32.',
'Le régulateur dissipe environ 8,7 × I watts. Par exemple, 100 mA correspondent à environ 0,87 W : le refroidissement doit être vérifié sur le futur PCB.'], '+12V → U1 → +3V3', 'Pdiss ≈ (12 − 3,3) × I',source='https://www.ti.com/product/UA78M')
G(0,'P04','Rail négatif des multiplieurs','U62 C137 C138 C139','Fournir la tension négative nécessaire au calcul analogique de puissance.',[
'U62 LTC3261 inverse l’alimentation grâce au condensateur volant C137. C138 découple l’entrée et C139 stocke l’énergie côté négatif.',
'NEG12 est un nom de net : ce n’est pas une garantie de −12,000 V régulés. La charge, les pertes et l’ondulation modifient cette tension ; les comparateurs de chaque chaîne moyenne surveillent sa présence.'], '+12V → pompe de charge → NEG12',source='https://www.analog.com/en/products/ltc3261.html')
G(0,'P05','Faisceau de commande STM32','J5 R3 R4 R5 C16 C17','Raccorder le STM32 externe aux commandes, mesures et alimentations.',[
'J5 est le connecteur de liaison ; il n’est pas un microcontrôleur monté sur cette carte. R3 et R4 fixent un état bas pour les commandes concernées quand elles flottent. R5 rappelle au bas RESERVED_RESET, qui n’arme plus la sécurité.',
'C16 et C17 apportent du découplage près du faisceau. Les liaisons RMS, SPI, configuration, watchdog et demande d’émission passent vers les autres feuilles par leurs nets nommés. Les broches marquées non connectées ne portent pas une fonction implicite.'], 'STM32 ↔ J5 ↔ mesures / SPI / commandes')
G(0,'P06','Accès de mise au point','J9','Rendre accessibles les commandes et quelques états pour les essais.',[
'J9 reprend les signaux de commande et les retours WD_OK_MON et Blanking_MON, avec des retours GND intercalés. Le futur banc peut observer les états sans se connecter directement sur les boîtiers.',
'RESERVED_RESET est conservé comme broche réservée. Une impulsion sur cette ligne ne remplace pas le bouton de réarmement physique SW2.'], 'J9 ↔ commandes et retours logiques')
G(1,'M01A','Détecteur RMS incident — chaîne A','J1 R6 U8 C18 C19 C22 C24 C26 C28 C30','Convertir le signal RF incident de J1 en une tension représentant son amplitude RMS.',[
'R6 charge l’entrée par 75 Ω. C18 assure le couplage RF vers U8 ADL5511. C19 est le filtre FLT1 ; C24, C26 et C22 servent aux autres entrées de filtrage du détecteur. C28 et C30 découplent son alimentation.',
'La sortie VRMS décrit l’amplitude RMS après la dynamique propre du détecteur et de ses filtres. Ce n’est pas directement une puissance en watts. Les sorties VENV et EREF ne constituent pas ici une voie de mesure supplémentaire utilisée.'], 'RF_J1 → U8 → Analog1 → acquisition et calcul de puissance',note='La terminaison est 75 Ω. Toute conversion en watts doit intégrer le coupleur, les atténuateurs, l’impédance et l’étalonnage.',source='https://www.analog.com/media/en/technical-documentation/data-sheets/adl5511.pdf')
G(1,'M02A','Adaptation et accès de la mesure J1','J10 R1 R8 C3 TP11','Adapter le niveau RMS pour l’acquisition et offrir un point de contrôle.',[
'J10 donne accès à la mesure avant le pont d’adaptation. R1 = 10 kΩ et R8 = 20 kΩ réduisent le niveau au facteur 2/3. C3 = 100 pF ajoute un filtrage local ; TP11 donne accès au signal conditionné.',
'Le signal part vers le tampon d’acquisition puis le MCP3208, et une copie tamponnée rejoint le STM32. Il reste disponible même lorsque la chaîne de protection moyenne travaille de manière autonome.'], 'Analog1 → pont 2/3 → acquisition', 'Gain continu = 20k / (10k + 20k) = 0,667')
G(1,'M03A','Mise au carré du RMS — A','U59 C127 C131 TP31','Transformer une amplitude RMS en une grandeur proportionnelle à la puissance.',[
'U59 AD734 reçoit la mesure RMS, corrigée du zéro d’entrée. Le câblage multiplie cette mesure par elle-même. C127 et C131 sont les découplages de ses deux rails ; TP31 permet d’observer la sortie avant le filtre lent.',
'La mise au carré est indispensable : lisser une tension RMS seule ne donnerait pas une moyenne fidèle de puissance lorsque l’amplitude varie. L’erreur et le décalage du multiplieur doivent être inclus dans le budget de précision.'], 'Analog1, RMS_NULL_A → U59 → puissance instantanée estimée', 'Vmult ≈ (VRMS − Vnull)² / 10 V + Vzero',note='L’expression est le transfert idéal. Elle ne supprime pas les erreurs réelles du détecteur et du multiplieur.',source='https://www.analog.com/media/en/technical-documentation/data-sheets/ad734.pdf')
G(1,'M04A','Réglages des zéros analogiques — A','U61@1 R128 R129 RV1 RV3 R168 R169 R172 R173','Ajuster les décalages avant et après la mise au carré.',[
'U61A et le pont R128/R129 produisent une référence négative à partir de HW_REF2V5. RV3 et son réseau R168/R169 règlent le petit décalage RMS_NULL_A avant la multiplication.',
'RV1 et R172/R173 règlent le zéro ajouté au calcul de puissance. Les plages sont de l’ordre de 0 à 80 mV pour le zéro RMS et ±80 mV pour le zéro du multiplieur. Ces réglages nécessitent des mesures avec un signal connu.'], 'HW_REF2V5 → AVG_NEG_BIAS ; réglages → entrées U59', 'Inverseur : −2,5 × 100k / 100k = −2,5 V nominal',note='Un réglage correct à zéro ne prouve pas la précision sur toute la plage de puissance.')
G(1,'M05A','Moyenne analogique et comparaison — A','R140 C128 U61@2 R141 R142 R143 D3 U51@1 TP32','Couper si la puissance incidente moyenne dépasse le seuil de la chaîne A.',[
'R140 = 1 MΩ et C128 = 10 µF constituent le lissage de la sortie mise au carré. U61B adapte ensuite le signal avec un gain nominal de 1,1 et un décalage d’environ 0,25 V. TP32 expose cette grandeur lente.',
'U51A compare cette mesure au seuil AVG_LIMIT. R143 et D3 limitent les contraintes d’entrée du comparateur. La sortie AVG_A_OK participe directement à l’effacement matériel du verrou d’armement.'], 'U59 → RC 10 s → U61B → U51A → AVG_A_OK', 'τ = R × C = 10 s ; réponse à un échelon : 1 − exp(−t/10 s)',note='C’est une moyenne exponentielle. Après 10 s d’un échelon, elle atteint 63,2 % de la valeur finale ; aucune limite de durée de tir n’est créée.')
G(1,'M06A','Alimentation de l’amplificateur — A','U61@3 C132 C133','Découpler le boîtier qui réalise les deux fonctions analogiques U61A/B.',[
'U61C représente les broches d’alimentation du même boîtier OPA2192 que U61A et U61B. C132 et C133 sont placés près de ce symbole d’alimentation.',
'Ce symbole n’ajoute pas un troisième amplificateur. Sur le PCB, les condensateurs doivent rejoindre les broches réelles du boîtier avec des boucles courtes.'], 'Rails analogiques → U61')
G(1,'M07A','Seuil numérique de moyenne — A','U60 C129 R132 R133 R134 R135','Définir le seuil matériel lent par un DAC distinct des seuils RF.',[
'U60 MCP4921 reçoit le code de seuil via SPI. C129 découple le circuit et R132 fixe l’état de repos du chip-select. Les résistances R133/R134/R135 combinent sa sortie, la référence 2,5 V et la masse.',
'Ce pont borne le seuil accessible : la sortie DAC ne rejoint pas directement le comparateur. Le code est transmis par le STM32, mais la comparaison et la coupure fonctionnent ensuite sans calcul logiciel.'], 'SPI / DAC_AVG_CS_N → U60 → AVG_LIMIT', 'Vlim = (VDAC/2490 + 2,5/10000) / (1/2490 + 1/10000 + 1/1000)',note='La programmation n’est pas une calibration en watts ; elle doit utiliser le transfert mesuré de la chaîne.')
G(1,'M08A','Surveillance du rail négatif — A','U51@2 U51@3 R130 R131 R144 R145 C114','Signaler la perte du rail négatif nécessaire à une mesure moyenne valide.',[
'R144/R145 transposent le rail NEG12 vers une tension compatible avec U51B. R130/R131 construisent le seuil fixe à partir de HW_REF2V5. C114 découple le boîtier du comparateur.',
'Un rail trop peu négatif provoque AVG_NEG_FAULT. Cette faute rejoint le chemin matériel de coupure, même si la mesure de moyenne n’a pas elle-même dépassé son seuil.'], 'NEG12 → U51B → AVG_NEG_FAULT', 'Seuil de référence ≈ 2,5 × 10 / (21,5 + 10) = 0,794 V ; bascule NEG12 ≈ −9,51 V nominal')
# Même architecture sur la voie redondante, composants et sorties séparés.
import copy,re
mp=dict(zip('U8 U59 U61 U51 U60 C18 C19 C22 C24 C26 C28 C30 C127 C131 R128 R129 RV1 RV3 R168 R169 R172 R173 R140 C128 R141 R142 R143 D3 C132 C133 C129 R132 R133 R134 R135 R130 R131 R144 R145 C114 TP31 TP32'.split(),'U67 U70 U71 U68 U69 C146 C145 C142 C143 C144 C140 C141 C149 C150 R160 R161 RV2 RV4 R170 R171 R174 R175 R162 C151 R163 R164 R165 D4 C152 C153 C148 R156 R157 R158 R159 R154 R155 R166 R167 C147 TP33 TP34'.split()))
mp.update({'Analog1':'Analog1_B','RMS_NULL_A':'RMS_NULL_B','AVG_NEG_BIAS':'AVG_B_NEG_BIAS','AVG_LIMIT':'AVG_B_LIMIT','AVG_A_OK':'AVG_B_OK','AVG_NEG_FAULT':'AVG_B_NEG_FAULT'})
def remap(s):
 return re.sub(r'\b('+'|'.join(sorted(map(re.escape,mp),key=len,reverse=True))+r')\b',lambda m:mp[m[0]],s).replace('chaîne A','chaîne B').replace('— A','— B')
for g in list(GROUPS):
 if g['code'].startswith('M') and g['code'].endswith('A') and g['code']!='M02A':
  b=copy.deepcopy(g);b['code']=b['code'][:-1]+'B';b['title']=remap(b['title']);b['refs']=[remap(r) for r in b['refs']];b['details']=[remap(t) for t in b['details']];b['role']=remap(b['role']);b['signals']=remap(b['signals']);b['formula']=remap(b['formula']);b['note']=remap(b['note'])
  if g['code']=='M01A':
   b['title']='Détecteur RMS incident — chaîne B';b['refs']=[r for r in b['refs'] if r not in ['J1','R6']]
   b['details']=['U67 ADL5511 mesure le même signal RF_J1 que U8, avec son propre couplage C146, ses filtres C145/C142/C143/C144 et ses découplages C140/C141. Il n’y a pas de seconde résistance de terminaison de 75 Ω sur cette branche.','Sa sortie Analog1_B alimente sa propre chaîne de calcul et de comparaison. Elle ne dispose pas d’une copie de la voie ADC J1 : les points TP33/TP34 permettent le contrôle de la chaîne redondante.']
   b['note']='Le connecteur RF, les alimentations, certaines références et la décision finale restent communs aux deux chaînes.'
  if g['code']=='M07A':b['details'].append('U69 est un DAC distinct de U60, mais reçoit le même code via les lignes SPI et chip-select communes. Ce n’est pas une seconde décision logicielle indépendante.')
  GROUPS.append(b)
G(1,'M09','Détecteur RMS réfléchi J2','J2 R7 U9 C20 C21 C23 C25 C27 C29 C31 J11 R2 R9 C4 TP12','Mesurer le signal RF réfléchi et le transmettre à l’acquisition.',[
'U9 ADL5511 reprend l’architecture de U8 : terminaison R7 de 75 Ω, couplage C20, filtres C21/C23/C25/C27 et découplage C29/C31. Le signal Analog2 décrit l’amplitude RMS réfléchie.',
'J11 expose la mesure ; R2/R9 réduisent le niveau au facteur 2/3 et C4 ajoute le filtrage local. TP12 expose la mesure conditionnée. Cette voie ne comporte pas de filtre matériel de puissance moyenne 10 s ; la protection RF rapide J2 reste présente.'], 'RF_J2 → U9 → Analog2 → ADC CH1 et STM32',note='La puissance moyenne autonome est surveillée sur J1 seulement, conformément au choix d’architecture.')
G(1,'M10','Validation commune des détecteurs','U66 C130','Adapter le niveau logique d’activation des trois détecteurs RMS.',[
'U66 est un inverseur AHCT alimenté en 5 V ; C130 est son découplage. Avec l’inversion précédente U53E, l’activation RF_RMS_EN suit la validité PWR5_OK.',
'Le niveau de commande devient compatible avec les détecteurs. Cette activation est commune aux trois circuits : la redondance des mesures ne rend pas cette commande indépendante.'], 'PWR5_OK_N → U66 → RF_RMS_EN')
G(2,'F01','Conditionnement RF rapide J1','U12 C40 R11 R12 R10 C35 C32 TP13','Centrer et réduire le signal J1 avant la comparaison rapide.',[
'C40 bloque la composante continue. Le réseau R11/R12 réduit le signal RF, puis U12 OPA810 le tamponne autour de VBIAS. R10 isole la sortie et TP13 permet son observation. C35/C32 découplent l’amplificateur.',
'Cette voie conserve les excursions du signal RF dans la bande du montage ; elle n’attend pas le calcul RMS ou le filtre 10 s. Son délai réel comprend le conditionnement, les comparateurs, la logique et l’amplificateur commandé.'], 'RF_J1 → couplage / atténuation → U12 → RF1_FAST', 'Atténuation nominale = 2,2 / (8,87 + 2,2) = 0,1987 ; centre ≈ 1,25 V',source='https://www.ti.com/product/OPA810')
G(2,'F02','Fenêtre de seuil rapide J1','R15 R16 R109 R110 R111 R112 C47 C48 TP1 TP2','Construire les seuils haut et bas de la protection instantanée J1.',[
'Les sorties DAC traversent R15/R16, puis les réseaux R109 à R112 les combinent avec HW_REF2V5 et GND. C47/C48 filtrent les seuils ; TP1/TP2 permettent de les mesurer.',
'Les codes haut et bas doivent définir une fenêtre cohérente autour de VBIAS. Les résistances bornent les niveaux accessibles mais ne vérifient pas que le logiciel a choisi une paire correcte. Une fenêtre mal réglée peut déclencher dès le repos.'], 'DAC RF haut/bas → seuils U13', 'Résistances de pondération : 10 kΩ, 1,91 kΩ et 2 kΩ ; C = 1 nF')
G(2,'F03','Comparaison et défaut instantané J1','U13 C36 C33 U76@1 C38','Déclencher lorsque le signal J1 sort de la fenêtre autorisée.',[
'U13 TLV3502 contient deux comparateurs : l’un surveille l’excursion haute, l’autre l’excursion basse. U76A combine leurs sorties pour former OV1_TRIP.',
'C36/C33 découplent le comparateur et C38 le boîtier logique selon le schéma. Ce groupe produit une décision matérielle ; il ne dépend pas d’un échantillonnage ADC du STM32.'], 'RF1_FAST + seuils → U13 → U76A → OV1_TRIP',source='https://www.ti.com/product/TLV3502')
G(2,'F04','Conditionnement RF rapide J2','U32 C81 R60 R61 R62 C83 C82 TP29','Préparer le signal réfléchi J2 pour la comparaison instantanée.',[
'C81, R60/R61 et U32 OPA810 assurent le couplage, l’atténuation et le tampon autour de VBIAS. R62 isole sa sortie. TP29 expose le signal rapide conditionné ; C83/C82 découplent U32.',
'La topologie correspond à la voie J1. Le placement RF futur doit garder une géométrie courte et un retour de courant maîtrisé ; la ressemblance du schéma ne prouve pas l’impédance du routage.'], 'RF_J2 → U32 → RF2_FAST', 'Atténuation nominale ≈ 0,1987 ; centre ≈ 1,25 V')
G(2,'F05','Fenêtre de seuil rapide J2','R17 R18 R114 R115 R116 R117 C91 C92 TP27 TP28','Définir les limites instantanées du signal réfléchi.',[
'R17/R18 acheminent les deux sorties DAC dédiées à J2. Les quatre autres résistances imposent les mêmes pondérations que sur J1 ; C91/C92 stabilisent les seuils.',
'TP27 et TP28 servent à vérifier les tensions réellement appliquées. Les lectures ADC CH4/CH5 donnent aussi une observation numérique de ces seuils.'], 'DAC RF J2 → seuils U33')
G(2,'F06','Comparaison et défaut instantané J2','U33 C85 C84 U76@3 C86 TP30 R118','Produire le défaut instantané de puissance réfléchie.',[
'Les deux comparateurs U33 TLV3502 détectent les excursions hors fenêtre. U76C les rassemble en OV2_TRIP. C85/C84 et C86 sont les condensateurs locaux associés.',
'TP30 donne accès au défaut. R118 isole la branche de retour de diagnostic ; cette observation n’est pas le chemin principal de coupure.'], 'RF2_FAST + seuils → U33 → U76C → OV2_TRIP / OV2_TRIP_MON')
G(2,'F07','Présence RF avant armement','U14 C37 C34 U76@2 C39 R76 R77 R78 R79 C49 C50 TP3 TP4 R113','Détecter une activité RF J1 déjà présente pour interdire l’armement.',[
'U14 utilise une petite fenêtre fixe autour de VBIAS, définie par R76 à R79. C49/C50 filtrent ces seuils ; TP3/TP4 les exposent. Les sorties sont regroupées par U76B en RF_EVENTS.',
'C37/C34/C39 découplent les circuits ; R113 isole le retour prévu. Le monostable de la feuille sécurité prolonge ces événements pour former RF_PRESENT. Cette petite fenêtre ne remplace pas les seuils de puissance réglables.'], 'RF1_FAST → petite fenêtre U14 → RF_EVENTS → U46', 'Limites nominales ≈ 1,22065 et 1,27935 V ; demi-largeur ≈ 29,35 mV')
G(2,'F08','Référence analogique de sécurité','U38 C96 C97','Produire la référence HW_REF2V5 commune aux seuils et aux adaptations.',[
'U38 REF3025 crée le niveau nominal de 2,5 V. C96/C97 assurent le découplage et la stabilité prescrits par la topologie du schéma.',
'Cette référence est utilisée dans plusieurs fonctions : fenêtres RF, réglages des voies moyennes et contrôle de rail. Sa valeur est surveillée dans la feuille interverrouillage.'], '+5V → U38 → HW_REF2V5',note='La référence est un point commun de l’architecture ; sa surveillance ne rend pas tous ses modes de panne indépendants.',source='https://www.ti.com/product/REF3025')
G(2,'F09','Point milieu des signaux RF','R13 R14 C42 C41 TP6 TP14','Créer le centre de fenêtre à 1,25 V.',[
'R13 et R14, égales à 10 kΩ, divisent HW_REF2V5 par deux. C42/C41 filtrent ce point ; TP6 et TP14 sont deux accès au même net VBIAS.',
'Les amplificateurs rapides utilisent ce centre pour représenter les alternances positives et négatives du signal sur une alimentation positive. Les comparateurs travaillent autour de ce niveau.'], 'HW_REF2V5 → pont 1/2 → VBIAS', 'VBIAS = 2,5 / 2 = 1,25 V nominal')
G(2,'F10','DAC quatre voies des seuils RF','U17 C43 C44 C45 C46 R28 R29 R30 R31 TP5','Régler les quatre limites instantanées : haut et bas pour J1 et J2.',[
'U17 DAC80504 reçoit les codes via SPI. R28 à R31 fixent les états de repos des commandes. C43 découple l’interface logique, C44/C45 l’alimentation et C46 la référence ; TP5 donne accès à cette dernière.',
'La plage prévue pour les sorties est 0–2,5 V avec la configuration de référence et de gain correspondante. L’écriture ou la validation des seuils désarme la carte via la logique CONFIG_OK ; un réarmement physique est ensuite nécessaire.'], 'STM32 SPI → U17 → quatre seuils RF',note='Le firmware de configuration n’est pas développé ici. Il devra écrire et relire les niveaux, puis valider la configuration au repos.',source='https://www.ti.com/product/DAC80504')
G(2,'F11','Regroupement des défauts RF','U76@4 C87 R119 TP15','Faire remonter le défaut de l’une ou l’autre entrée RF.',[
'U76D effectue le OU entre OV1_TRIP et OV2_TRIP. La sortie OV_TRIP rejoint la décision de sécurité. C87 est un découplage local, TP15 un accès de test et R119 isole l’observation prévue.',
'Une excursion excessive sur une seule entrée suffit donc à retirer l’autorisation. Le composant U76 est un boîtier commun aux quatre portes décrites dans les groupes RF.'], 'OV1_TRIP OU OV2_TRIP → OV_TRIP')
G(2,'F12','Connecteur auxiliaire des protections','J16','Acheminer les signaux auxiliaires de réglage et d’observation.',[
'J16/1 transporte le chip-select des DAC de moyenne. J16/5 donne accès à OV2_TRIP_MON. Les broches J16/3 et J16/4 sont volontairement non connectées dans cette révision.',
'Ce connecteur ne contient ni capteur ni protection supplémentaire. Son rôle est d’organiser le faisceau entre les commandes et les blocs déjà décrits.'], 'J16 ↔ DAC_AVG_CS_N / OV2_TRIP_MON')
G(3,'S01','Arrêt demandé et validité du 5 V','U18 C53 R19 R20 C51 C52 R21 R25 SW1 U53@5','Retirer l’autorisation si le 5 V est insuffisant ou si SW1 est actionné.',[
'U18 TPS3808 surveille le +5V via R19/R20. C51/C52/C53 servent au découplage et à la temporisation ; R21 fournit le rappel de sortie. U53E crée la polarité complémentaire utilisée pour l’activation des détecteurs.',
'SW1 est câblé comme un contact normalement ouvert qui tire STOP_N à la masse lorsqu’on appuie. R25 rappelle cette ligne au haut. Ce câblage commande un arrêt, mais ne détecte pas une rupture du fil de SW1.'], '+5V et STOP_N → U18 → PWR5_OK / PWR5_OK_N', 'Seuil nominal du pont : 0,405 × (1 + 100k/10k) = 4,455 V',note='Ne pas assimiler ce bouton à une boucle d’arrêt d’urgence à contact normalement fermé supervisée.',source='https://www.ti.com/product/TPS3808')
G(3,'S02','Sous-tension précise du 5 V','U63 R146 R147 C134','Détecter une baisse du 5 V avant que les fonctions analogiques ne sortent de leur plage prévue.',[
'U63 TPS3702 et son pont R146/R147 définissent une limite basse nominale proche de 4,828 V. C134 est le découplage local.',
'La sortie utilisée agit sur STOP_N, ce qui désarme le verrou via la chaîne de supervision. L’autre sortie du circuit est laissée non connectée selon le symbole.'], '+5V trop faible → STOP_N bas', '0,4 × (1 + 493k/44,5k) : vérifier le pont réel dans la nomenclature',note='Le seuil détaillé et les tolérances doivent être vérifiés avec la variante exacte du superviseur.')
# Correction: valeurs issues du schéma, formule chiffrée non extrapolée au superviseur.
GROUPS[-1]['formula']='Seuil de sous-tension nominal ≈ 4,828 V (pont et variante du superviseur)'
G(3,'S03','Surtension du 5 V','U64 R148 R149 C135','Couper si le rail analogique devient trop élevé.',[
'U64 TPS3702 utilise son pont R148/R149 pour détecter une surtension nominale proche de 5,170 V. C135 découple son alimentation.',
'La sortie de défaut rejoint STOP_N. La borne haute et la borne basse du groupe précédent encadrent le rail +5V ; les tolérances de référence, de résistances et l’hystérésis élargissent les valeurs réelles.'], '+5V trop élevé → STOP_N bas', 'Fenêtre nominale +5V ≈ 4,828 à 5,170 V')
G(3,'S04','Validité de l’alimentation logique','U44 C104 R83 R84 C103 C105 R87','Maintenir la logique désarmée si le 3,3 V est insuffisant.',[
'U44 TPS3808 mesure le +3V3 au moyen de R83/R84. Les condensateurs assurent découplage et délai ; R87 rappelle le net de validité commun HW_SUPPLY_OK.',
'Le signal de sortie partage une liaison de type drain ouvert avec la surveillance de référence. L’une ou l’autre surveillance peut donc retirer HW_SUPPLY_OK.'], '+3V3 → U44 → HW_SUPPLY_OK', 'Seuil nominal = 0,405 × (1 + 68,1k/10k) = 3,163 V')
G(3,'S05','Validité de la référence 2,5 V','U45 C107 R85 R86 C106 C108','Détecter une référence analogique devenue trop basse.',[
'U45 TPS3808 surveille HW_REF2V5 avec le pont R85/R86. C106/C107/C108 assurent la temporisation et le découplage.',
'La sortie peut forcer HW_SUPPLY_OK au bas. Cette fonction vérifie un seuil bas ; elle ne prouve pas la précision de tous les niveaux dérivés de la référence, ni tous les modes de panne de celle-ci.'], 'HW_REF2V5 → U45 → HW_SUPPLY_OK', 'Seuil nominal = 0,405 × (1 + 48,7k/10k) = 2,377 V')
G(3,'S06','Fenêtre de l’alimentation externe','U65 C136 R150 R151 R152 R153','Surveiller le 12 V avant les régulations locales.',[
'U65 TPS3700 reçoit deux ponts résistifs qui définissent une sous-tension et une surtension du +12V. C136 est son condensateur local.',
'Les deux sorties de défaut agissent sur STOP_N. Une entrée hors fenêtre retire donc l’armement, même si les condensateurs des rails secondaires maintiennent momentanément une tension correcte.'], '+12V hors fenêtre → STOP_N bas', 'Limites nominales ≈ 9,88 et 14,48 V',source='https://www.ti.com/product/TPS3700')
G(3,'S07','Watchdog à fenêtre du STM32','U43 C102 R80 R81 R82 R122','Désarmer si le rythme de vie du STM32 est absent ou hors fenêtre.',[
'U43 TPS3430 contrôle les transitions WDI. R80/R81 configurent les temporisations, C102 découple le circuit et R82 rappelle WD_OK. R122 isole la branche de mesure de cet état.',
'La configuration vise une fenêtre nominale d’environ 1,85 à 11 ms ; une stimulation de 4 ms a été utilisée dans les scénarios de simulation. Des impulsions trop rapides ou trop lentes entraînent un défaut.'], 'WDI → U43 → WD_OK / WD_OK_MON',note='Un logiciel fautif qui continue à produire un rythme valide peut échapper au watchdog. Les comparaisons analogiques restent nécessaires.',source='https://www.ti.com/lit/ds/symlink/tps3430.pdf')
G(3,'S08','Présence RF et condition de repos','U46 C109 R88 TP8 R123 U47@1 U47@2 U53@2','Empêcher un armement lorsqu’une émission est déjà demandée ou observée.',[
'U46 LTC6993-2 prolonge les événements RF en RF_PRESENT. R88 règle une tenue nominale proche de 9,98 µs, C109 découple le circuit ; TP8 et R123 servent à l’observation.',
'U47A/B font le OU de RF_PRESENT, du retour HW_GATE_ACTUAL et de la demande Out. U53B inverse ce résultat pour former HW_MASTER_D, haut seulement au repos.'], 'RF_EVENTS → RF_PRESENT ; RF_PRESENT OU GATE OU Out → inversion → HW_MASTER_D', 'Maintien de présence ≈ 9,98 µs nominal',note='Ce délai sert à reconnaître une présence RF. Il ne limite pas la durée d’un tir.',source='https://www.analog.com/en/products/ltc6993-2.html')
G(3,'S09','Regroupement des fautes analogiques','U47@4 U47@3 U53@1','Rassembler les défauts RF et les pertes de rail négatif.',[
'U47D combine AVG_NEG_FAULT et AVG_B_NEG_FAULT. U47C y ajoute OV_TRIP. U53A transforme l’ensemble en OV_OK, haut uniquement sans ces fautes.',
'Cette regroupement ramène plusieurs décisions analogiques à une condition de la porte d’effacement. Une seule faute parmi ces entrées suffit à retirer OV_OK.'], 'Défaut rail négatif A/B OU défaut RF → inversion → OV_OK')
G(3,'S10','Réarmement physique et anti-rebond','SW2 R105 R124 C126 U53@3 U53@4','Produire un front d’acquittement propre lors d’un nouvel appui sur SW2.',[
'R105 fixe l’état de repos du bouton. R124 et C126 filtrent ses rebonds ; les inverseurs à hystérésis U53C/D remettent en forme le signal HW_ACK.',
'Ce front horloge le verrou U58. Maintenir le bouton appuyé n’équivaut pas à une suite de nouveaux acquittements. Après un défaut, les conditions doivent redevenir valides et un nouvel appui au repos est requis.'], 'SW2 → filtre / Schmitt → HW_ACK', 'Constante RC du filtrage = 22 kΩ × 1 µF = 22 ms')
G(3,'S11','Interlock de calibration','J17 R104','Exiger la présence du contact de validation prévu par le banc.',[
'Le contact externe de J17 relie HW_CAL_OK au niveau haut lorsqu’il est fermé. R104 = 10 kΩ impose un niveau bas si le contact est absent.',
'Ce contact autorise ou interdit la séquence d’armement. Il ne mesure pas les coefficients de calibration et ne vérifie pas leur exactitude.'], 'Contact J17 fermé → HW_CAL_OK haut')
G(3,'S12','Validation de la configuration des seuils','U75@1 R27','Autoriser l’armement uniquement avec une configuration déclarée valide et les DAC au repos.',[
'U75A réalise le ET de CONFIG_VALID, DAC_CS_N, DAC_AVG_CS_N et DAC_LDAC_N. R27 maintient CONFIG_VALID bas en l’absence d’une commande explicite.',
'Une écriture DAC ou une dévalidation logicielle retire CONFIG_OK et efface l’armement. Cela impose un réarmement physique après changement de seuils, au lieu d’appliquer silencieusement une nouvelle limite pendant une émission.'], 'CONFIG_OK = CONFIG_VALID ET DAC_CS_N ET DAC_AVG_CS_N ET DAC_LDAC_N',note='CONFIG_VALID reste une déclaration du logiciel ; les lectures ADC et la calibration doivent vérifier les niveaux réels.')
G(3,'S13','Décision centrale d’effacement','U74@1 U53@6 TP9','Effacer immédiatement le verrou dès qu’une condition requise disparaît.',[
'U74 est une porte NAND à huit entrées. U53F inverse sa sortie pour former CLEAR_N. TP9 expose cette autorisation globale.',
'Les huit entrées sont PWR5_OK, HW_SUPPLY_OK, WD_OK, AVG_A_OK, AVG_B_OK, HW_CAL_OK, OV_OK et CONFIG_OK. Elles doivent toutes être hautes. CLEAR_N bas agit sur l’effacement asynchrone de U58.'], 'CLEAR_N = ET des huit conditions matérielles et de configuration',source='https://www.ti.com/product/CD74HC30')
G(3,'S14','Mémoire matérielle d’armement','U58 C123 R32 TP7 R125 R127 TP10','Mémoriser l’armement et le perdre sur défaut sans attendre le STM32.',[
'U58 est la bascule unique de sécurité. HW_ACK commande son horloge ; HW_MASTER_D exige le repos au moment du front. CLEAR_N possède un chemin d’effacement asynchrone.',
'C123 découple le boîtier et R32 fixe un état bas de l’armement. TP7 expose ARMED ; TP10 fournit un GND de mesure. R125/R127 isolent les retours ARMED_MON et Blanking_MON.'], 'Au front HW_ACK : ARMED ← HW_MASTER_D ; si CLEAR_N = 0 : ARMED ← 0',note='Un état armé n’est pas une émission : il faut aussi Out et une entrée GATE pour produire la sortie.')
G(3,'S15','Autorisation finale d’émission','U75@2','Combiner armement, demande et validité avant le pilote GATE.',[
'U75B réalise le ET de ARMED, Out, WD_OK et CLEAR_N. Son résultat Blanking rejoint U27 dans la feuille interface ampli.',
'Le nom historique Blanking est trompeur si on le lit comme une demande d’arrêt : dans ce circuit, un niveau haut autorise le passage du GATE. Un niveau bas bloque ce passage.'], 'Blanking = ARMED ET Out ET WD_OK ET CLEAR_N',note='La polarité du connecteur et le délai d’extinction de l’amplificateur réel doivent être vérifiés au banc.')
G(3,'S16','Alimentations des boîtiers logiques','U47@5 U53@7 U74@2 U75@3 C110 C118 C156 C157','Montrer les broches d’alimentation des portes déjà utilisées sur cette feuille.',[
'Ces quatre symboles correspondent aux broches d’alimentation des boîtiers U47, U53, U74 et U75. C110/C118/C156/C157 sont leurs découplages locaux.',
'Il ne s’agit pas de quatre fonctions logiques supplémentaires. Sur le futur PCB, chaque condensateur doit être associé au boîtier correspondant, même si les différentes portes sont distribuées sur le schéma.'], '+3V3 et GND → quatre boîtiers logiques')
G(5,'A01','Tampons et acquisition des deux RMS','U29@1 U29@2 R136 R137 R40 R41 C66 C67 TP17 TP18','Transmettre les deux tensions RMS à l’ADC et au STM32 sans charger directement les détecteurs.',[
'U29A/B MCP6004 tamponnent les mesures conditionnées J1/J2. R136/R137 = 1 kΩ isolent les copies directes vers le STM32. R40/R41 = 100 Ω et C66/C67 = 1 nF filtrent les entrées CH0/CH1 du MCP3208.',
'TP17/TP18 donnent accès aux voies ADC. La constante de 100 ns de ces petits RC ne représente pas le temps de réponse global, qui inclut les détecteurs RMS et leurs filtres.'], 'RMS J1/J2 → U29A/B → CH0/CH1 et copies STM32', 'RC local ADC = 100 Ω × 1 nF = 100 ns')
G(5,'A02','Relecture des quatre seuils RF','R42 R43 R44 R45 C68 C69 C70 C71 TP19 TP20 TP21 TP22','Mesurer les seuils réellement présents sur les comparateurs rapides.',[
'R42 à R45 = 1 kΩ et C68 à C71 = 100 nF filtrent les quatre seuils avant CH2 à CH5. TP19 à TP22 donnent les accès de contrôle correspondants.',
'CH2/CH3 observent les seuils J1 ; CH4/CH5 observent J2. Le temps d’établissement comprend ces RC et l’impédance des ponts qui génèrent les seuils. Il faut attendre leur stabilisation après une écriture DAC.'], 'Seuils J1 haut/bas et J2 haut/bas → CH2…CH5', 'RC de chaque branche seule = 1 kΩ × 100 nF = 100 µs')
G(5,'A03','Relecture des alimentations','U29@3 U29@4 R48 R49 R50 R51 R46 R47 C72 C73 TP23 TP24','Suivre les niveaux +5V et +3V3 avec les deux dernières entrées ADC.',[
'R48/R49 et R50/R51 divisent les deux rails par deux. U29C/D tamponnent les ponts avant les filtres R46/C72 et R47/C73.',
'CH6 observe donc environ 2,5 V pour un rail 5 V et CH7 environ 1,65 V pour un rail 3,3 V. TP23/TP24 permettent la vérification. Ces lectures de diagnostic s’ajoutent aux superviseurs autonomes.'], '+5V/2 → CH6 ; +3V3/2 → CH7', 'Ponts nominaux 10 kΩ / 10 kΩ : gain = 0,5')
G(5,'A04','ADC huit voies et référence','U28 U30 C74 C75 C76 C77 R52 R53 TP16','Numériser les huit mesures pour leur lecture par le STM32.',[
'U28 MCP3208 est un ADC 12 bits à huit voies multiplexées. Les huit tensions ne sont donc pas acquises strictement au même instant. U30 REF3030 fournit la référence nominale de 3 V, accessible sur TP16.',
'C74/C75 découplent l’ADC ; C76/C77 accompagnent la référence. R52 fixe l’état de repos de CS et R53 isole la ligne MISO. La liaison SPI transmet les résultats au STM32.'], 'CH0…CH7 → MCP3208 → SPI ; U30 → VREF', 'Pas idéal = 3 V / 4096 ≈ 0,732 mV',note='La résolution n’est pas la précision absolue : référence, offsets, bruit et étalonnage s’y ajoutent.',source='https://www.microchip.com/en-us/product/MCP3208')
G(5,'A05','Alimentation du tampon quadruple','U29@5 C78 C79','Découpler les quatre amplificateurs de mesure U29A à U29D.',[
'U29E est le symbole des broches d’alimentation du boîtier MCP6004. C78/C79 fournissent le découplage local.',
'Les quatre amplificateurs partagent ce boîtier et son alimentation. Les symboles séparés du schéma facilitent la lecture mais ne créent pas quatre alimentations indépendantes.'], 'Alimentation analogique → U29')
G(5,'A06','Retours des commandes GATE','U31 C80 R54 R55 R56 R57 R58 R59 TP25 TP26','Observer les niveaux logiques à l’entrée et à la sortie du pilote d’émission.',[
'R54/R55 limitent les courants vers U31, un double tampon à hystérésis alimenté en 3,3 V avec entrées tolérantes au 5 V. R58/R59 imposent les rappels bas et R56/R57 isolent les sorties de mesure ; TP25/TP26 en donnent l’accès. C80 découple U31.',
'HW_GATE_ACTUAL est prélevé avant la résistance d’isolement du retour vers le STM32. Il sert à refuser l’armement si une commande de sortie est déjà constatée haute.'], 'TXgateIn / TXgateOut → U31 → retours GATE et HW_GATE_ACTUAL',note='Ces retours observent des tensions logiques. Ils ne prouvent ni l’extinction RF de l’ampli ni l’absence de puissance acoustique.')
G(4,'I01','Pilote GATE de l’amplificateur','J6 J7 U27 C65 R35 R36 R37 R38','Ne transmettre le GATE entrant que lorsque la sécurité autorise l’émission.',[
'J6 reçoit TXgateIn. U27, porte ET AHCT alimentée en 5 V, combine ce signal avec Blanking. R35 = 33 Ω isole la sortie vers J7 ; R36/R37/R38 imposent les états bas. C65 est son découplage.',
'Les deux connecteurs et la porte sont maintenant alignés dans le sens du signal. Lorsque Blanking tombe, le niveau logique de sortie est forcé bas ; la fin de RF dépend ensuite du comportement de l’amplificateur.'], 'TXgateOut = TXgateIn ET Blanking ; J6 → U27 → J7')
G(4,'I02','Commande commune des relais statiques','Q1 R33 R34 C14 C15','Activer les entrées des deux relais seulement lorsque la carte est armée.',[
'Q1 AO3400A commute le retour SSR_RETURN. R33 limite les transitoires de grille et R34 rappelle celle-ci au bas. C14/C15 découplent l’alimentation locale.',
'Ce groupe a été déplacé de la feuille principale vers les relais qu’il commande. ARMED pilote Q1 ; les relais ne sont pas commandés par chaque impulsion RF.'], 'ARMED → R33 → Q1 → SSR_RETURN')
G(4,'I03','Contact de permission ampli','U4 D1 J13 R39','Commander le contact SHUTDOWN de l’interface TOMCO.',[
'U4 est un relais statique Finder 34.81.7.005.7048. Son contact relie TOMCO_AUX5 à SHUTDOWN_N quand son entrée est activée. R39 rappelle SHUTDOWN_N au bas ; D1 protège l’entrée contre une polarité inverse.',
'J13/1, /2 et /3 portent respectivement AUX, SHUTDOWN et TOMCO_GND. TOMCO_GND est distinct du GND de la carte dans le schéma ; ce découpage est conservé.'], 'ARMED → U4 ; TOMCO_AUX5 → contact → SHUTDOWN_N',note='La permission réelle et sa polarité doivent être confirmées avec le modèle exact d’amplificateur. Ne pas confondre le relais statique avec une bobine à diode de roue libre.')
G(4,'I04','Contact de statut externe','U5 D2 J8','Présenter un second contact isolé lié à l’état armé.',[
'U5 utilise la même commande SSR_RETURN que U4. Son contact commute StatusIn/StatusOut sur J8, broches 1 et 2. D2 protège l’entrée du relais contre la polarité inverse.',
'Ce retour indique l’état du contact lié à l’armement. Il ne mesure pas la puissance de sortie et ne constitue pas une preuve indépendante d’arrêt RF.'], 'ARMED → U5 ; J8/1 ↔ contact ↔ J8/2')
G(4,'I05','Connecteur série de service','J3','Acheminer les signaux TX/RX prévus vers un connecteur DE9.',[
'J3 expose les liaisons logiques indiquées par le schéma. Aucun transceiver RS-232 n’est présent dans ce groupe.',
'La forme DE9 ne détermine pas le protocole électrique : il faut vérifier les niveaux de l’équipement connecté. Un port RS-232 à tensions positives et négatives ne doit pas être supposé compatible avec ces signaux logiques.'], 'TX / RX / retours selon brochage J3')
# Noms exacts des nets de la révision native.
for g in GROUPS:
 for key in ['role','signals','formula','note']:
  g[key]=g[key].replace('Analog1_B','VRMS_J1_B_RAW').replace('AVG_B_NEG_FAULT','AVG_B_RANGE_TRIP').replace('AVG_NEG_FAULT','AVG_A_RANGE_TRIP').replace('AVG_LIMIT','AVG_J1_LIMIT').replace('RF_RMS_EN','RF_RMS_EN5V')
 g['details']=[t.replace('Analog1_B','VRMS_J1_B_RAW').replace('AVG_B_NEG_FAULT','AVG_B_RANGE_TRIP').replace('AVG_NEG_FAULT','AVG_A_RANGE_TRIP').replace('AVG_LIMIT','AVG_J1_LIMIT').replace('RF_RMS_EN','RF_RMS_EN5V') for t in g['details']]
 if g['code']=='M01A':
  g['signals']='RF_J1 → U8 → VRMS_J1_RAW → calcul de puissance et pont vers Analog1'
 if g['code']=='M02A':g['signals']='VRMS_J1_RAW → pont 2/3 → Analog1 → acquisition'
 if g['code']=='M03A':g['signals']='VRMS_J1_RAW, RMS_NULL_A → U59 → AVG_J1_SQUARE'
 if g['code']=='M03B':g['signals']='VRMS_J1_B_RAW, RMS_NULL_B → U70 → AVG_B_SQUARE'
 if g['code']=='M09':g['signals']='RF_J2 → U9 → VRMS_J2_RAW → pont → Analog2 → acquisition'
 if g['code']=='M01B':g['signals']='RF_J1 → U67 → VRMS_J1_B_RAW → chaîne moyenne B'
 if g['code']=='M03B':g['details'][0]=g['details'][0].replace('U59','U70')
 if g['code']=='M05B':g['signals']='U70 → RC 10 s → U71B → U68A → AVG_B_OK'
GROUPS.sort(key=lambda g:([0,1,2,3,4,5].index(g['sheet']),g['code']))
