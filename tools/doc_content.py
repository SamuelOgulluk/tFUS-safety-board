"""Texte de la documentation, par groupe. Les valeurs calculees viennent des valeurs du schema ACTUEL (netlist du 13/11/2026).
(a verifier) = chiffre de memoire / de la datasheet non relu pendant cette redaction : a confirmer avant de s'y fier."""
C = {}

def c(i, role, how, reglages, temps, vigilance):
    C[i] = dict(role=role, how=how, reglages=reglages, temps=temps, vigilance=vigilance)

# ------------------------------------------------------------------ ALIMENTATIONS
c('P1', "Amene le 12 V sur la carte et le protege : fusible rearmable, ecrêteur de surtensions, protection contre l'inversion de polarite.",
  ["J4 (bornier 5,08 mm) : broche 2 = +12 V, broche 1 = GND.",
   "F1 (1206L110/16WR) : PTC 1,1 A de tenue, 2,2 A de declenchement, 16 V max.",
   "D9 (SMBJ15A) : TVS unidirectionnelle 15 V, ecrete les surtensions apres le fusible.",
   "Q6 (DMP3099L, P-MOSFET) : source cote carte, drain cote fusible ; R186 100 kohm tire la grille a GND (passant) ; D10 (zener 15 V) limite Vgs. En inversion de polarite Q6 se bloque.",
   "C1 10 uF et C2 100 nF decouplent l'entree 12 V."],
  ["Aucun reglage."],
  ["Declenchement du PTC : de l'ordre de la seconde a 5 A, bien plus long a 2-3 A (non critique).",
   "Charge de C1+C2+C161 (environ 20 uF) a la mise sous tension : constante de temps = (R serie du cable + R PTC) x 20 uF, quelques microsecondes."],
  ["Tension max d'entree : 16 V (PTC). Le TVS ecrete a 24 V environ, au-dessus de ce que supporte le PTC en permanence : ne jamais alimenter au-dessus de 15 V.",
   "Branchement a chaud : la capacite d'entree en ceramique avec l'inductance du cable peut faire sonner la tension jusqu'a ~2 x 12 V = 24 V ; verifier au branchement avec une alimentation de laboratoire que le pic reste sous 24 V.",
   "Verifier sur la carte que Q6 est bien orientee (source cote charge) : sinon sa diode interne court-circuite la protection (le schema indique S sur +12 V, D sur +12V_F)."])

c('P2', "Convertisseur abaisseur 12 V vers 6,5 V (module TRACO TSR 0.5-2465) : reduit la dissipation du regulateur lineaire 5 V.",
  ["U80 : entree +12 V, sortie +6V5_RAW, courant de sortie nominal 0,5 A (a verifier datasheet).",
   "C161 10 uF (>= 25 V) sur l'entree, C162 10 uF (>= 16 V) sur la sortie."],
  ["Aucun reglage (tension de sortie fixe)."],
  ["Demarrage du module : quelques ms (a verifier datasheet). Ondulation de sortie : centaines de kHz (a verifier)."],
  ["Courant maximum 0,5 A pour tout le 6,5 V : c'est lui qui alimente le regulateur 5 V (U7) ET le regulateur 3,3 V (U1). A mesurer : courant total tire par la carte au demarrage et en fonctionnement, avec une alimentation limitee en courant.",
   "Les trois convertisseurs isoles RECOM (U87, U90, U100) sont alimentes en 5 V : leur courant d'appel a la mise sous tension s'ajoute au courant d'appel des condensateurs."])

c('P3', "Protege +6V5 : entree +6V5_RAW, sortie OUT vers +6V5. U83 (TPS259630) limite le courant et coupe en surtension OVLO. EN/UVLO est reliee a +6V5_RAW ; seule la sortie FLT rejoint STOP_N. Le composant n'a pas de broche MR.",
  ["U83 : OVLO fixe par R165 49,9 k / R166 10 k, limite de courant par R167 2,05 k (ILM), pente de montee par C167 33 nF (dV/dT).",
   "Seuil de surtension : Vovlo = 1,2 V x (R165 + R166)/R166 = 7,1 V (seuil interne 1,2 V a verifier datasheet TPS259630).",
   "C168 47 uF 16 V en sortie."],
  ["R167 2,05 k : limite de courant ; R165/R166 : seuil de surtension ; C167 : temps de montee."],
  ["Temps de montee fixe par C167 (a lire dans le tableau dV/dT de la datasheet).",
   "Le courant d'appel des capacites AVAL, dont C168 (47 uF), est limite par la pente dV/dT ; C162 est en amont et n'est pas protege de cette facon."],
  ["Premiere verification au banc : courbe de demarrage du +6V5 (pas de depassement, pas de redemarrages).",
   "FLT rejoint STOP_N mais STOP_N ne commande pas les EN des eFuses. FLT n'est pas active pour une simple sous-tension ou limitation de courant (datasheet TI TPS2596, tableau 3).",
   "Ilim nominal = 903/2050 + 0,0112 = 0,452 A. Les consommations 5 V et 3,3 V et les courants propres des LDO se cumulent sur cette limite ; verifier la marge et le demarrage."])

c('P4', "Regulateur lineaire 5 V (TPS7A2601) alimente depuis le 6,5 V.",
  ["U7 : sortie ajustable par R138 30,9 k / R139 10,2 k ; reference interne 1,24 V : Vout = 1,24 x (1 + 30,9/10,2) = 4,997 V.",
   "C12 2,2 uF >= 25 V (sortie 6,5 V cote entree), C13 4,7 uF >= 16 V (+5V_RAW), C5 330 nF."],
  ["R138/R139 : tension de sortie. Formule : Vout = 1,24 x (1 + R138/R139) (reference 1,24 V deduite des calculs precedents du projet, a verifier datasheet)."],
  ["Demarrage : quelques centaines de microsecondes (a verifier datasheet)."],
  ["Dissipation : (6,5 - 5) x I = 1,5 V x I ; a 0,3 A : 0,45 W (le boitier WSON le supporte, verifier le cuivre sous le pad thermique).",
   "Stabilite : le regulateur exige une capacite effective >= 1 uF en sortie ; les ceramiques perdent de la capacite sous polarisation : verifier que la valeur effective reste suffisante."])

c('P5', "Protege le +5 V : U84 coupe en surtension OVLO et limite le courant. EN/UVLO rejoint +5V_RAW ; FLT rejoint STOP_N sans commander directement les autres rails.",
  ["U84 : OVLO par R168 34 k / R169 10 k (seuil 1,2 x 44/10 = 5,3 V), limite de courant par R170 2,32 k, pente par C169 33 nF.",
   "C16 10 uF + C17 100 nF (decouplage), C170 47 uF 16 V.",
   "Ilim nominal = 903/2320 + 0,0112 = 0,400 A ; une limitation de courant seule n'active pas FLT. Verifier les consommations maximales et le courant d'appel."],
  ["R170 : limite de courant ; R168/R169 : seuil de surtension ; C169 : pente de montee."],
  ["Charge des condensateurs 5 V a la mise sous tension : limitee par la pente dV/dT fixee par C169."],
  ["Total des capacites sur le 5 V : voir la section « Alimentations » (pic de courant d'appel).",
   "Les ADL5511 et les isolateurs DC-DC sont alimentes par ce rail : ils ne doivent pas etre alimentes avant que le rail soit dans sa fenetre (superviseurs L2/L1)."])

c('P6', "Regulateur lineaire 3,3 V (UA78M33) alimente depuis le 6,5 V, avec son eFuse U85.",
  ["U1 : 6,5 V vers +3V3_RAW ; C6 100 nF.",
   "U85 : OVLO R171 20,5 k / R172 10 k (seuil 1,2 x 30,5/10 = 3,7 V), limite de courant R173 7,87 k, pente C171 33 nF ; C172 47 uF 16 V en sortie.",
   "Ilim nominal = 903/7870 + 0,0112 = 0,126 A. EN/UVLO rejoint +3V3_RAW, FLT rejoint STOP_N ; une simple limitation de courant n'active pas FLT."],
  ["R173 : limite de courant ; R171/R172 : surtension ; C171 : pente."],
  ["Montee du 3,3 V : fixee par C171."],
  ["Dissipation : (6,5 - 3,3) x I = 3,2 V x I ; a 100 mA : 0,32 W (boitier SOT-223, a verifier avec le cuivre disponible).",
   "Le 3,3 V alimente la logique de securite, le DAC et l'ADC : sa coupure par U85 met la carte en arret (voulu)."])

c('P7', "Connecteurs d'interface avec le STM32 (J5) et d'observation (J9) ; rappels a GND des signaux critiques.",
  ["J5 : 2x16 broches vers le STM32 (voir `support_nucleo_brochage.csv`). J9 : 2x10 broches d'observation (WD, Out, RESERVED_RESET, CONFIG_VALID, WD_OK_MON, Blanking_MON).",
   "R3, R4, R5 10 kohm tirent a GND WD, Out et RESERVED_RESET : les sorties du STM32 sont a l'etat sur (bas) tant que le firmware n'est pas actif."],
  ["Aucun reglage."],
  ["Aucun temps propre. Le STM32 doit mettre Out/CONFIG_VALID bas au demarrage et maintenir le watchdog (WD) entre 2,3 et 9,3 ms."],
  ["Le firmware attribue ses broches via les supports Nucleo (J14, J15), pas via J5 : verifier que J5 n'est pas branche en meme temps que la Nucleo sur les memes signaux."])

# ------------------------------------------------------------------ LOGIQUE DE SECURITE
c('L1', "Surveille le 5 V et gere le bouton STOP. Sa sortie STOP_N est le signal d'arret commun a toute la carte.",
  ["U18 (TPS3808G01) : diviseur R19 100 k / R20 10 k sur SENSE ; seuil SENSE = 0,405 V : arret sous 0,405 x 110/10 = 4,46 V (a verifier datasheet).",
   "C51 1 nF filtre SENSE ; C52 33 nF (CT) fixe le delai de liberation.",
   "SW1 STOP/DISARM tire STOP_N a GND ; R25 10 k le rappelle a +3,3 V. R21 10 k rappelle PWR5_OK."],
  ["R19/R20 : seuil de sous-tension. C52 : delai de liberation du reset."],
  ["Delai de liberation fixe par C52 = 33 nF (valeur a lire dans la datasheet TPS3808, non verifiee ici)."],
  ["Le seuil 4,46 V est plus bas que celui de la fenetre 5 V de L2 (UV 4,8 V) : L1 est une surveillance redondante, pas la principale.",
   "STOP_N est partage par plusieurs sorties en collecteur ouvert : verifier qu'aucune ne le bloque bas au demarrage."])

c('L2', "Fenetre de tension sur le 5 V : deux superviseurs separes (sous-tension U64, surtension U63) dont les sorties rejoignent STOP_N.",
  ["U63 (surtension) : diviseur R148 536 / R149 1 k, SENSE = 0,651 x V5.",
   "U64 (sous-tension) : diviseur R146 487 / R147 1 k, SENSE = 0,672 x V5.",
   "Seuils internes du TPS3702AX33 : UV et OV a environ 3,234 V et 3,366 V sur SENSE (deduits des calculs precedents, a verifier).",
   "Seuils sur le rail 5 V (nominal) : UV = 3,234 x (487+1000)/1000 = 4,81 V ; OV = 3,366 x (536+1000)/1000 = 5,17 V.",
   "C134 / C135 100 nF decouplent les VDD."],
  ["R146/R147 : seuil de sous-tension. R148/R149 : seuil de surtension."],
  ["Delai de detection : quelques dizaines de microsecondes a quelques millisecondes selon la datasheet (a verifier) ; delai de liberation en datasheet."],
  ["Regulation du 5 V : 4,93 a 5,06 V ; les seuils sont a 4,81 V et 5,17 V : marge de l'ordre de 100 mV a la baisse et 110 mV a la hausse : la tolerance des resistances (0,1 %) compte.",
   "R146 a change plusieurs fois (493, 499, 464, 487 ohm) dans l'historique du projet : toujours verifier la valeur finale dans la BOM."])

c('L3', "Surveille le 3,3 V et la reference 2,5 V : defaut = HW_SUPPLY_OK bas.",
  ["U44 (TPS3808G01) : 3,3 V via R83 63,4 k / R84 10 k : seuil = 0,405 x 73,4/10 = 2,97 V (a verifier).",
   "U45 (TPS3808G01) : reference 2,5 V via R85 48,7 k / R86 10 k : seuil = 0,405 x 58,7/10 = 2,38 V.",
   "C103/C106 1 nF (filtre SENSE), C105/C108 10 nF (CT), C104/C107 100 nF.",
   "R87 10 k : rappel de HW_SUPPLY_OK a +3,3 V (sorties en collecteur ouvert communes)."],
  ["R83/R84 et R85/R86 : seuils. C105/C108 : delai de liberation."],
  ["Delai de liberation fixe par CT = 10 nF (a lire dans la datasheet)."],
  ["TPS3808G01 : composant signale en rupture de stock jusqu'en 2027 dans les audits : verifier la disponibilite avant la commande.",
   "Marge de la reference : 2,50 V contre un seuil a 2,38 V = -4,9 % : une derive de la REF3025 (+/-0,2 %) ne declenche pas, une baisse de 5 % oui."])

c('L4', "Fenetre de tension sur le 12 V (TPS3700) : defaut si le 12 V sort de la plage.",
  ["U65 : INA+ par R150 237 k / R151 10 k (rapport 0,0405), INB- par R152 348 k / R153 10 k (rapport 0,0279).",
   "Les deux sorties sont reliees a STOP_N. C136 100 nF.",
   "Seuils calcules dans les revues precedentes : sous-tension 9,5 a 9,9 V, surtension 14,3 a 14,7 V (a verifier avec ces valeurs de resistances)."],
  ["R150/R151 : seuil bas. R152/R153 : seuil haut."],
  ["Delai du TPS3700 : quelques microsecondes (a verifier)."],
  ["Le TPS3700 est aussi le remplacant propose au TPS3808 : si les seuils sont modifies, refaire le calcul.",
   "Le 12 V ne peut pas depasser 16 V (PTC) : le seuil haut de 14,3 V est une marge de securite."])

c('L5', "Arret d'urgence externe, voie 1 : boucle normalement fermee ; un fil coupe ou un bouton enfonce commande STOP_N.",
  ["J18 : contact NC en serie ; R162 1 k tire une des broches a +3,3 V ; R163 10 k tire l'autre a GND.",
   "U81 (74LVC1G07, collecteur ouvert) : sa sortie tire STOP_N a GND quand la boucle est ouverte ; C163 100 nF filtre l'entree."],
  ["Aucun reglage."],
  ["Filtrage : R163 (10 k) x C163 (100 nF) = 1 ms sur la detection d'ouverture."],
  ["Boucle : branche ou coupee = arret (securite positive). Verifier au banc avec le vrai bouton la tension aux bornes de J18 et la propagation vers STOP_N."])

c('L6', "Watchdog materiel (TPS3430) : si le STM32 ne frappe pas WD dans la fenetre 2,3 a 9,3 ms, WD_OK passe bas et la carte retombe en securite.",
  ["U43 : WD frappe sur WDI (front descendant) ; CWD et CRST relies a +3,3 V par R80 / R81 10 k (reglage du temps interne par defaut) ; WDO = WD_OK.",
   "R82 10 k : rappel de WD_OK ; R122 47 k : separation vers WD_OK_MON ; C102 100 nF."],
  ["Les temps sont fixes par les broches CWD/CRST (via R80/R81)."],
  ["Fenetre de frappe garantie : 2,22 a 9,35 ms entre fronts descendants. Defaut tardif : jusqu'a 12,65 ms. Maintien du defaut : 8,5 a 11,5 ms (chiffres de l'audit du 23/10, a reverifier)."],
  ["Le firmware doit frapper WD toutes les 4 ms : verifier que la boucle ne se bloque pas quand les interruptions sont chargees (TR, ADC...).",
   "Le watchdog ne couvre pas un STM32 qui frappe WD mais calcule faux : c'est le role des autres verrous."])

c('L7', "Presence RF : maintient RF_PRESENT haut tant que des evenements RF recents ont ete detectes (LTC6993). Un armement est refuse si de la RF est presente.",
  ["U46 (LTC6993-2) : monostable redeclenchable par RF_EVENTS ; R88 499 k reglent la duree (SET) ; C109 100 nF.",
   "U47 (74HC32, OU) : HW_RF_ACTIVITY = RF_PRESENT OU HW_GATE_ACTUAL ; HW_BUSY = HW_RF_ACTIVITY OU Out.",
   "R123 47 k separe RF_PRESENT_MON de la logique."],
  ["R88 : duree du maintien RF_PRESENT (formule du LTC6993 : a verifier datasheet)."],
  ["Maintien RF_PRESENT : fixe par R88 = 499 k (duree exacte a lire dans la datasheet LTC6993 : non verifiee ici)."],
  ["Le temps de maintien reel doit etre mesure au banc (les audits precedents signalent : seuil d'activite RF_PRESENT reel a valider).",
   "Un LTC6993 en rupture a ete signale : prevoir un remplacant."])

c('L8', "Armement manuel : le bouton SW2 (MANUAL ARM) produit un front propre HW_ACK qui arme le verrou.",
  ["SW2 relie +3,3 V a R105 10 k vers GND ; R124 22 k + C126 1 uF filtrent le contact ; U53 (SN74HC14, Schmitt) regenere deux fronts propres : HW_ACK_N puis HW_ACK."],
  ["R124 x C126 fixent le filtrage anti-rebond."],
  ["Constante RC : 22 k x 1 uF = 22 ms (anti-rebond). L'armement ne peut avoir lieu qu'apres ce delai."],
  ["Un appui maintenu ne reconstitue pas l'armement (il faut un nouveau front) : voulu.",
   "Verifier au banc que le bouton physique, et pas seulement l'interface logicielle, est necessaire pour armer (hypothese de securite du projet)."])

c('L9', "Validation / CLEAR : combine toutes les conditions de bon fonctionnement en CLEAR_N, qui efface le verrou d'armement.",
  ["U74 (CD74HC30, NAND 8 entrees) : PWR5_OK, HW_SUPPLY_OK, WD_OK, GAIN_J1_OK, GAIN_J2_OK, TRX_CUT_OK, OV_OK, CONFIG_OK.",
   "U53 : FAULT_ANY (OV_TRIP memorise) inverse en CLEAR_N ; D3 + R164 47 k + C165 22 pF retiennent OV_TRIP (memoire par decharge lente).",
   "TP9 : point de test CLEAR_N."],
  ["Aucun reglage logique ; la memoire OV_TRIP depend de R164 x C165."],
  ["Memoire OV_TRIP : R164 x C165 = 47 k x 22 pF = 1,0 us ; la remise a zero est assuree par le verrou, pas par ce RC seul."],
  ["Une seule condition manquante force CLEAR_N bas : l'armement est impossible : comportement voulu.",
   "A verifier par simulation logique (autre document) : aucun aleatoire sur CLEAR_N au demarrage."])

c('L10', "Verrou d'armement (U58) et autorisation de GATE : Blanking = ARMED ET Out ET WD_OK ET CLEAR_N ET CONFIG_OK.",
  ["U58 (74LVC1G175) : D = HW_MASTER_D, horloge = HW_ACK, efface = CLEAR_N ; sortie ARMED.",
   "U75A/B (74HC21) : Blanking = ARMED ET Out ET WD_OK ET CLEAR_N ; CONFIG_OK = CONFIG_VALID ET DAC_CS_N ET DAC_LDAC_N.",
   "R32 10 k : ARMED a GND ; R125 / R127 47 k : lignes de monitoring ARMED_MON, Blanking_MON ; C123 100 nF."],
  ["Aucun reglage."],
  ["Delai de propagation HC21 a 3,3 V : quelques dizaines de ns ; negligeable devant les delais de commande de la coupure (C2)."],
  ["Blanking est le signal central : sa tenue au demarrage doit etre verifiee (bas a la mise sous tension).",
   "TP7 (ARMED) et TP10 (GND) : points de test pour l'oscilloscope."])

c('L11', "Interverrouillage de configuration : CONFIG_VALID tire a GND par R27.",
  ["R27 10 k : CONFIG_VALID reste bas tant que le STM32 n'a pas valide la configuration."],
  ["Aucun reglage."], ["Aucun temps propre."],
  ["La porte U75A est decrite dans le groupe L10."])

c('L12', "Diagnostics de securite sur J20 (10 broches) et decouplages des circuits logiques ; portes inutilisees mises a un niveau sur.",
  ["J20 : PWR5_OK, HW_SUPPLY_OK, WD_OK, GAIN_J1_OK, GAIN_J2_OK, OV_OK, CONFIG_OK, CLEAR_N + 2 GND.",
   "C110, C118, C156, C157, C192 : 100 nF sur chaque circuit logique ; entrees des portes inutilisees de U47 mises a GND."],
  ["Aucun reglage."], ["Aucun temps propre."],
  ["Chaque circuit logique doit avoir son 100 nF au plus pres de VCC : contraintes de placement (voir groupes)."])

# ------------------------------------------------------------------ DETECTION RAPIDE
c('D1', "Tampon amplifie de la voie J1 (incident) : amene le signal RF detecte vers les comparateurs avec un gain commutable (gamme).",
  ["U12 (OPA810) : entree couplee par C40 100 nF + R11 2,49 k, polarisee a VBIAS_RF par R12 10 k ; gain 1 + R154/R155 = 1 + 9,09 = 10,1 (gamme sensible) ou 1 (gamme normale) selon U77 ; sortie RF_BUF vers R10 560 puis RF_CMP.",
   "R158 100 k tire GAIN_J1_ACT a GND ; C32/C35/C40/C158 decouplent."],
  ["Gain du tampon : R154/R155. Polarisation : R12/R13/R14. Gamme : commutateur U77 pilote par le verrou de gamme (D7)."],
  ["Entree RF : filtre passe-haut C40 100 nF avec (R11 2,49 k + R12 10 k + source ~75 ohm) : coupure a 1/(2 pi x 12,6 k x 100 nF) = 127 Hz, tres en dessous de la bande utile (centaines de kHz a quelques MHz)."],
  ["Entree AC-couplee : la reponse aux impulsions courtes depend de la constante C40 x (R11 + R12//..) : voir la simulation de robustesse.",
   "Gain et seuil se compensent entre gammes : verifier pour chaque gamme."])

c('D2', "Tampon amplifie de la voie J2 (reflechi), meme structure que D1.",
  ["U32 (OPA810) : C81 100 nF + R60 2,49 k, polarisation R61 10 k vers VBIAS_RF ; gain 1 + R156/R157 = 10,1 ; sortie RF2_BUF vers R62 560 puis RF2_CMP.",
   "U77 (TMUX1136) commute la gamme pour J1 et J2."],
  ["R156/R157 : gain. Polarisation : R61."],
  ["Meme filtre d'entree que D1."],
  ["Les deux voies doivent etre symetriques : verifier au banc l'egalite des gains."])

c('D3', "Reference 2,5 V (REF3025) et polarisation RF (VBIAS_RF), plus le comparateur U14 qui detecte l'activite RF.",
  ["U38 (REF3025) : 2,5 V ; C97 1 uF en sortie ; HW_REF2V5 alimente les diviseurs de seuil et VBIAS_RF.",
   "VBIAS_RF = 2,5 V x R14/(R13+R14) = 1,25 V (R13 = R14 = 10 k) ; C41 100 nF + C42 1 uF le decouplent.",
   "U14 (TLV3502) : comparateurs de detection d'activite RF : V_DET_HI / V_DET_LO ; sortie RF_EVENTS via R113 10 k."],
  ["R13/R14 : point de polarisation. V_DET_* : voir D5."],
  ["Temps de reponse du TLV3502 : environ 4,5 ns (a verifier datasheet)."],
  ["REF3025 signale en rupture a un moment : verifier le stock.",
   "Le point de polarisation 1,25 V doit rester stable : toute perturbation sur VBIAS_RF decale tous les seuils."])

c('D4', "DAC80504 : fournit les quatre seuils hauts/bas pour J1 et J2, programmes par le STM32 via SPI.",
  ["U17 : 4 sorties DAC_J1_HI, DAC_J1_LO, DAC_J2_HI, DAC_J2_LO ; reference interne 2,5 V ; SPI2 (SCK/MOSI/MISO) ; CS et LDAC en +3,3 V par R28/R29.",
   "C43..C46, C191, C193 : decouplages ; C46 1 uF sur VREF."],
  ["Seuils : codes DAC ecrits par le firmware (profil de calibration). Le DAC est protege par CONFIG_VALID : l'armement exige DAC_CS_N et DAC_LDAC_N a des niveaux valides (U75A)."],
  ["Etablissement du DAC : quelques us ; SPI jusqu'a 5 MHz (firmware)."],
  ["Le DAC est la seule source des seuils : toute erreur de code = seuil errone : le firmware relit les seuils via l'ADC (voies CH2 a CH5).",
   "Interface SPI partagee avec le MCP3208 : verifier les modes SPI (firmware : CPHA change entre les deux)."])

c('D5', "Detection de surlimite J1 : compare la tension RF tamponnee a deux seuils (haut et bas) ; une depassement coupe via OV1_TRIP.",
  ["U13 (TLV3502) : deux comparateurs ; seuils V_OV_HI et V_OV_LO formes par le DAC (R15 2 k, R16 2 k) et la reference 2,5 V par ponts 1,78 k / 30,1 k (R109..R112) ; C47..C50 1 nF filtrent.",
   "V_DET_HI / V_DET_LO : seuils de detection d'activite RF : chaine R76 4,99 k - R77 237 - (RV1 1 k // R78 1 k) - R79 4,99 k entre 2,5 V et GND : V_DET_HI = 1,279 a 1,336 V et V_DET_LO = 1,221 a 1,164 V selon RV1, soit +/-29 a +/-86 mV autour de VBIAS_RF = 1,25 V.",
   "Seuils de surlimite : V_OV_HI = 1,282 + 0,457 x V_DAC_J1_HI et V_OV_LO = 0,076 + 0,457 x V_DAC_J1_LO (theveninisation de R15/R109/R110 et R16/R111/R112), soit 1,28 a 2,42 V et 0,08 a 1,22 V pour un DAC de 0 a 2,5 V.",
   "TP1..TP4 : points de test V_OV_HI, V_OV_LO, V_DET_HI, V_DET_LO."],
  ["RV1 (1 k) : largeur de la fenetre de detection d'activite RF (de +/-29 mV a +/-86 mV autour de 1,25 V), a regler au banc. Seuils V_OV_* : codes DAC du firmware, avec les formules ci-dessus."],
  ["Chaque seuil est filtre par 1 nF avec la resistance equivalente du pont R15 // R109 // R110 = 0,91 k : constante 0,91 us."],
  ["Le bruit sur RF_CMP (82 uV RMS en gamme normale, 268 uV en gamme sensible d'apres la simulation de robustesse) est tres inferieur aux marges (>= 3 mV a 98 % du seuil).",
   "Une impulsion de 100 mV de 20 ns sur RF_CMP declenche a 90 % du seuil : le couplage de commutations sur ce noeud est le risque principal (voir routage)."])

c('D6', "Detection de surlimite J2 : meme structure que D5.",
  ["U33 (TLV3502) : seuils V_OV2_HI / V_OV2_LO (DAC_J2_*, R17 2 k, R18 2 k, ponts R114..R117), C84..C92 filtrage et decouplage ; sortie OV2_TRIP via U76.",
   "R118 47 k : separation vers OV2_TRIP_MON (STM32)."],
  ["Seuils : codes DAC_J2_*."],
  ["Meme ordre de grandeur que D5."],
  ["Identique a D5."])

c('D7', "Defaut combine, verrous de gamme et OV_TRIP : combine les sorties des comparateurs et memorise la gamme active.",
  ["U76 (74LVC32) : OV1_TRIP = U13A OU U13B ; OV2_TRIP = U33A OU U33B ; OV_TRIP = OV1 OU OV2 ; RF_EVENTS = U14A OU U14B.",
   "U78 (74HC74, bascules D) : verrous de gamme GAIN_J1_ACT / GAIN_J2_ACT.",
   "U79 (74LVC2G86, XOR) : GAIN_Jx_OK = demande XOR retour (echoue si la gamme reelle ne correspond pas a la demande) ; U82 inverseurs.",
   "J16 : lecture des retours de gamme et OV2_TRIP_MON ; R160/R161 10 k tirent les demandes a GND."],
  ["Aucun reglage."],
  ["Propagation 74LVC32 : quelques ns ; bascules HC74 : quelques dizaines de ns."],
  ["Ordre de mise sous tension : les bascules de gamme doivent etre dans un etat connu (reset via CONFIG_VALID/PWR5_OK).",
   "Les sorties GAIN_Jx_OK alimentent CLEAR_N : une gamme incoherente interdit l'armement."])

# ------------------------------------------------------------------ MESURES RMS
for jid, name, u, ref in (('M1', 'J1 incident', 'U8', 'R1 4,99 k / R8 20 k'), ('M2', 'J2 reflechi', 'U9', 'R2 4,99 k / R9 20 k')):
    c(jid, f"Mesure RMS de la voie {name} (detecteur ADL5511 {u}). La sortie Analog{jid[1]} est lue par le STM32 et par le MCP3208.",
      [f"{'J1' if jid=='M1' else 'J2'} (SMA) : entree RF, charge 75 ohm (R{'6' if jid=='M1' else '7'}) vers GND, couplage C{'18' if jid=='M1' else '20'} 100 nF.",
       f"{u} (ADL5511) : detecteur de valeur efficace ; filtres de sortie par condensateurs FLT1..FLT4 (1 nF, 22 nF, 4,7 nF, 8,2 nF).",
       f"Sortie : diviseur {ref} -> Analog{jid[1]} ; C{'3' if jid=='M1' else '4'} 100 pF filtre ; point de test TP{'11' if jid=='M1' else '12'}.",
       "VPOS 5 V decouple par C28..C31 ; ENBL commande par RF_RMS_EN5V (M3)."],
      ["Filtres FLT1..FLT4 : fixent le temps de reponse du detecteur (voir plus bas)."],
      ["Temps de reponse : fixe par les capacites FLT (4,7 nF/8,2 nF/22 nF/1 nF) ; le detecteur RMS est lent devant la detection rapide par comparateurs (D1..D6) : il sert a la mesure de puissance moyenne, pas a la coupure rapide.",
       "Voir la simulation ADL5511 517 kHz / 50 us (section Simulations)."],
      ["Le detecteur lent peut sous-estimer une impulsion courte : la limite de puissance moyenne est donc verifiee de facon conservatrice dans le firmware (borne par le plafond instantane et le temps GATE).",
       "L'ADL5511 exige ENBL a un niveau haut >= 3,6 V : commande en 5 V tamponnee (M3)."])

c('M3', "Commande d'activation des detecteurs RMS : inverse PWR5_OK en un niveau 5 V franc.",
  ["U66 (SN74AHCT1G14, alimente en 5 V) : RF_RMS_EN5V = non(PWR5_OK_N) ; C130 100 nF."],
  ["Aucun reglage."], ["Propagation : quelques ns."],
  ["Le niveau 5 V est necessaire (ENBL >= 3,6 V)."])

# ------------------------------------------------------------------ ADC
c('A1', "ADC 12 bits MCP3208 (huit voies) et sa reference 3,0 V (REF3030).",
  ["U28 : SPI2 (SCK/MOSI/MISO) ; CS par ADC_CS_N (R52 10 k en rappel) ; R53 100 ohm en serie sur MISO.",
   "U30 (REF3030) : ADC_REF_3V avec C76 1 uF.",
   "C74..C80 : decouplages."],
  ["Aucun reglage."],
  ["Echantillonnage : le firmware lit une voie par ms (scan de 8 voies = 8 ms) ; frequence d'horloge SPI 625 kHz."],
  ["La reference 3,0 V est tres proche du rail 3,3 V : verifier que ADC_REF_3V reste inferieure a VDD (marge 0,3 V)."])

c('A2', "Voies CH0 et CH1 : copies tamponnees des deux mesures RMS vers l'ADC (U29A/B) et vers le STM32.",
  ["U29A/B (MCP6004) en suiveurs ; R40/R41 100 ohm + C66/C67 1 nF filtrent l'entree de l'ADC ; R136/R137 1 k vers Analog1_MCU / Analog2_MCU."],
  ["Aucun reglage."],
  ["R40 x C66 = 100 ohm x 1 nF = 100 ns (filtre d'ADC)."],
  ["Le MCP6004 a 3,3 V : sa plage d'entree/sortie doit couvrir la tension RMS maximale (verifier que Analog1/2 reste sous 3 V)."])

c('A3', "Voies CH2 a CH5 : relecture des quatre seuils (V_OV_HI, V_OV_LO, V_OV2_HI, V_OV2_LO) par l'ADC.",
  ["R42..R45 1 k + C68..C71 100 nF : filtre d'entree (100 us)."],
  ["Aucun reglage."],
  ["Constante : 1 k x 100 nF = 100 us."],
  ["Permet au firmware de verifier que les seuils ecrits dans le DAC sont bien presents."])

c('A4', "Voies CH6 et CH7 : surveillance du +5 V et du +3,3 V par l'ADC (diviseurs par 2).",
  ["U29C/D en suiveurs ; R48/R49 10 k / 10 k (5 V /2), R50/R51 10 k / 10 k (3,3 V /2) ; R46/R47 1 k + C72/C73 100 nF."],
  ["Aucun reglage."],
  ["Filtre : 1 k x 100 nF = 100 us."],
  ["Mesure de controle (non critique) : une erreur de lecture ne coupe pas la RF."])

c('A5', "Retours des signaux GATE d'entree et de sortie vers le STM32 et vers la logique materielle.",
  ["U31 (74LVC2G17, Schmitt) : GATE_IN_MON, GATE_OUT_MON, HW_GATE_ACTUAL (image de la GATE reelle) ; R54/R55 1 k, R56/R57 10 k, R58/R59 100 k."],
  ["Aucun reglage."],
  ["Propagation : quelques ns. Le firmware mesure ces signaux avec TIM4 (resolution 1 us)."],
  ["Les deux fronts (montant et descendant) doivent etre mesures : une GATE bloquee haut doit etre detectee."])

# ------------------------------------------------------------------ INTERFACE TOMCO
c('T1', "Interface avec l'amplificateur : GATE d'entree (J6) et GATE de sortie (J7), ET avec Blanking.",
  ["J6 : GATE du generateur (TXgateIn) ; J7 : GATE vers l'amplificateur (TXgateOut).",
   "U27 (SN74AHCT1G08) : TOMCO_GATE_DRV = TXgateIn ET Blanking ; R35 33 ohm en serie vers J7 ; R36/R37 10 k tirent a GND ; R38 10 k tire Blanking.",
   "C65 100 nF."],
  ["Aucun reglage."],
  ["Propagation AHCT1G08 : environ 5 a 8 ns (a verifier). GATE Tomco : retard 150 ns a la descente, descente 100 ns (datasheet Tomco)."],
  ["GATE Tomco : niveau bas = blanking : la porte ET met GATE a bas des que Blanking est bas.",
   "Si Blanking est flottant au demarrage, R38 le tire a GND : etat sur."])

c('T2', "Arret d'urgence voie 2 et commande SHUTDOWN du Tomco : le relais statique U4 relie TOMCO_AUX5 a SHUTDOWN_N via la boucle d'urgence J19.",
  ["Q1 (DMN3404L) commande la bobine de U4 depuis ARMED (R33 100 ohm, R34 10 k) ; D1 1N4148WS en roue libre sur la bobine.",
   "U4 (Finder 34.81) ferme TOMCO_AUX5 vers SHUTDOWN_N a travers J19 (contact NC) ; R39 1 k tire SHUTDOWN_N a GND : ouverture = arret.",
   "J13 : broches 18, 19, 21 du DB25 Tomco ; C14 10 uF, C15 100 nF decouplent le +5 V du relais."],
  ["Aucun reglage."],
  ["SHUTDOWN coupe le RF en environ 2 us (reponse du support Tomco). Temps de fermeture du relais statique : < 1 ms (a verifier datasheet Finder)."],
  ["Si ARMED retombe, U4 s'ouvre : SHUTDOWN_N tombe : le Tomco s'arrete (securite positive).",
   "Pointe de bobine : D1 doit etre bien orientee (K vers +5 V) ; verifier sur la carte."])

# ------------------------------------------------------------------ COUPURE TRANSDUCTEUR
c('C1', "Chemin RF : interrupteur serie (Q2/Q3) en serie avec le transducteur, derivation amortie (Q4/Q5 + R174) en parallele, TVS de protection.",
  ["J21 : entree amplificateur ; J22 : sortie transducteur.",
   "Q2/Q3 (IPA60R360P7, 600 V, dos a dos) : interrupteur serie, grille SER_G.",
   "Q4/Q5 + R174 4,7 ohm 2 W : derivation amortie vers GND, grille SHT_G.",
   "D4 (1,5KE200CA) : TVS 171 V bidirectionnelle sur la sortie transducteur."],
  ["R174 : amortissement de la derivation (valeur 4,7 ohm)."],
  ["Voir C2 : serie ouvert ~1,1 us apres Blanking, derivation fermee ~1,6 us, serie ferme ~1,1 us apres reprise (simulation du 12/11)."],
  ["R174 (2 W) ne supporte aucune RF : a 120 W sur 50 ohm la tension est de ~77 V efficaces, soit ~1,3 kW dans 4,7 ohm. C'est la sequence « blanking d'abord, puis fermeture de la derivation apres l'extinction du RF » qui le protege : ne pas raccourcir les retards de C2 sans refaire la simulation.",
   "Le TVS D4 ecrete l'energie du transducteur : a 171 V de tension de blocage il doit rester inactif en fonctionnement normal (tension crete du systeme : voir simulation)."])

c('C2', "Temporisation des commandes depuis Blanking : la coupure est declenchee tout de suite par la charge fictive ; le serie s'ouvre apres ~1,1 us, la derivation se ferme ensuite.",
  ["Serie : R183 1 k / C182 1,5 nF (D5 non monte : plus d'ouverture rapide) puis U93 (Schmitt) -> pilote U86.",
   "Derivation : U92 inverse Blanking -> TRX_BLK_N ; R184 1 k / C184 2,2 nF avec D6 (decharge rapide) -> U94 -> pilote U89.",
   "Decouplages C181, C183, C185 100 nF ; TP31 (SER_CMD) et TP32 (SHT_CMD)."],
  ["C182, C184, C198 : retards (valeurs choisies par la simulation LTspice du 12/11/2026)."],
  ["D'apres la simulation : charge fictive fermee a 82 ns ; serie ouvert a 1136 ns apres Blanking ; derivation fermee a 1606 ns ; a la reprise derivation ouverte a 98 ns, serie ferme a 1118 ns, charge fictive ouverte a 1616 ns.",
   "Fenetre « circuit ouvert avec RF » : 0 ns ; chevauchement serie/derivation : 0 ns (simulation)."],
  ["Hypotheses non mesurees : retard des pilotes 75 ns, seuils de portes 1,65 V. A mesurer : retards de grille avec deux sondes differentielles (checklist de banc).",
   "La campagne du 13/11 a 120 W trouve jusqu'a 276,4 V de VDS et environ 268 V au noeud du transducteur fictif derriere son adaptation. Ce ne sont pas des limites garanties du transducteur reel.",
   "Un retard de reprise RF de 3,4 us reduit le maximum VDS simule a 208,2 V, mais ne supprime pas la surtension du transducteur fictif. Ce retard reste une proposition non integree au circuit."])

c('C3', "Pilote isole de l'interrupteur serie : STGAP2SCM (U86) alimente par un DC-DC isole 5 V vers 15 V (U87).",
  ["U86 : entree IN+ par U93, sortie GOUT vers R175 4,7 ohm puis SER_G ; R176 10 k tire la grille a SER_SRC ; D7 zener 18 V protege la grille.",
   "U87 (RECOM R05P215S/P) : 5 V -> 15 V, 2 W, 133 mA ; C174 2,2 uF + C175 100 nF sur VH ; C176 4,7 uF + C173 100 nF cote 5 V.",
   "U88 (TLP291) : retour d'etat de la grille ; R177 2,2 k (LED) ; R178 10 k rappel : SER_ON_FB_N."],
  ["R175 : vitesse de commutation de la grille ; R177 : courant LED du retour d'etat."],
  ["Retard du pilote : environ 75 ns (hypothese, a verifier datasheet).",
   "Charge de grille de l'IPD60R360P7 (environ 20 nC) : courant de crete = 15 V / (4,7 + 2) = 2,2 A."],
  ["Sortie du DC-DC non regulee : 17 V a vide est une hypothese de simulation, pas une borne constructeur. Les specifications peuvent ne pas etre tenues sous 10 % de charge ; verifier tension et VGS au demarrage, a vide et en regime.",
   "Le retour de DC-DC est la source commune des MOSFET : toute connexion a la masse de ce noeud en dehors du chemin prevu cree un chemin de courant dangereux."])

c('C4', "Pilote isole de la derivation amortie : meme structure que C3 (U89, U90, U91).",
  ["U89 STGAP2SCM, U90 RECOM R05P215S/P, U91 TLP291 ; R179 4,7 ohm, R180 10 k, R181 2,2 k, R182 10 k ; D8 zener 18 V ; C177..C180."],
  ["Idem C3."], ["Idem C3."], ["Idem C3."])

c('C5', "Charge fictive : se ferme tout de suite sur Blanking pour charger l'ampli pendant la bascule ; interrupteur (Q7/Q8) sur le BNC J23, commande par U101 + R189/D12/C198, pilote U99.",
  ["U101 (74LVC1G14) : DUM_CMD = non(DUM_N) ; DUM_N = Blanking filtre par R189 1 k / C198 2,2 nF (D12 : fermeture rapide, ouverture retardee).",
   "U99 (STGAP2SCM) : pilote la grille DUM_G par R187 4,7 ohm ; R188 10 k + D11 zener 18 V ; C197 100 nF.",
   "Q7/Q8 (IPA60R360P7) : interrupteur entre RF_AMP_IN et DUM_LOAD (BNC J23)."],
  ["C198 : retard d'ouverture a la reprise (2,2 nF)."],
  ["Fermeture a 82 ns apres Blanking ; ouverture a 1616 ns apres la reprise (simulation)."],
  ["Charge fictive de 100 W alors que le Tomco peut sortir environ 120 W : a verifier (dissipation, duree).",
   "Les reservoirs de VH (C194/C195) sont a ~13,6 mm du driver U99 contre 5 a 8 mm pour les deux autres drivers : inductance plus grande (voir revue de carte)."])

c('C6', "Alimentation isolee 15 V de la charge fictive : DC-DC U100 (RECOM) et ses condensateurs.",
  ["U100 : 5 V vers DUM_VH ; C194 2,2 uF + C195 100 nF (VH), C196 4,7 uF (+5 V)."],
  ["Aucun reglage."],
  ["Demarrage et tension a faible charge non qualifies : 15 V ideal dans le modele, plafond 17 V suppose, a mesurer."],
  ["Tension de blocage d'isolement 6,4 kVDC : respecter l'espacement du PCB (regle 1,25 mm sur les nets haute tension)."])

c('C7', "Controle d'etat des interrupteurs : TRX_CUT_OK = 1 quand serie et derivation sont dans l'etat commande par Blanking (huitieme condition de CLEAR_N).",
  ["U95/U96 (74LVC1G86 XOR, correction du 13/11) comparent le retour actif bas et la commande attendue : XOR(retour_N, commande_ON) vaut 1 si l'etat est correct. U97 (ET) les combine ; R185 47 k + C189 4,7 nF filtrent ; U98 (Schmitt) produit TRX_CUT_OK.",
   "D7/D8 BZT52C18 : zener de grille 18 V sur SER_G et SHT_G ; C186..C190 decouplages."],
  ["R185 x C189 fixe le filtre (voir temps)."],
  ["Filtre : 47 k x 4,7 nF = 221 us (ce qui evite un faux defaut pendant la bascule de ~2 us)."],
  ["Les etats ON et OFF du serie et de la derivation sont controles, apres filtrage. Une perte d'alimentation n'est detectee que lorsqu'elle empeche l'etat attendu.",
   "Ce retour observe la tension de grille : il ne prouve pas l'ouverture drain-source et ne couvre pas la charge fictive, qui ne possede pas de retour d'etat."])

# ------------------------------------------------------------------ NUCLEO
c('N1', "Entree BNC J24 pour le signal TR de l'IRM, isolee par un optocoupleur, lue par le timer TIM4_CH1 de la Nucleo (PB6) et envoyee au PC.",
  ["J24 (BNC) -> R190 470 ohm -> LED de U102 (TLP291), D13 1N4148WS en antiparallele : courant LED = (5 - 1,2)/470 = 8 mA.",
   "Sortie du phototransistor : R191 2,2 k a +3,3 V ; U103 (74LVC1G14) regenere un front propre ; TR_IN vers J15 broche 18 (PB6).",
   "TP34 : point de test TR_IN ; C200 100 nF."],
  ["Aucun reglage materiel. Firmware : filtre d'entree 3,2 us, rejet des fronts < 200 us."],
  ["Retard du front montant : 0,05 a 0,12 us (cas nominal), 3,5 us dans le pire cas (niveau haut 2,4 V, CTR 0,7). Le front descendant est retarde de 5 a 26 us (sans consequence : seul le front montant est utilise)."],
  ["Isolation fonctionnelle (optocoupleur + zone sans cuivre sous le cote IRM), pas d'isolation de niveau medical.",
   "Entree : TTL 0 a 5 V ; au-dessus d'environ 23 V la LED depasse son courant max (50 mA) : prevoir une protection si la source n'est pas garantie."])

c('N2', "Supports femelles 2x19 pour la Nucleo F401RE (J14 = CN7, J15 = CN10).",
  ["J14, J15 : supports de la Nucleo posee au-dessus de la carte ; les broches utilisees sont decrites dans `support_nucleo_brochage.csv`."],
  ["Aucun reglage."], ["Aucun temps propre."],
  ["Hauteur de la Nucleo : aucun composant haut (BNC, relais) sous son contour. Les numeros de pastilles sont permutes par paires par rapport aux numeros officiels CN7/CN10 : se referer au fichier de brochage."])
