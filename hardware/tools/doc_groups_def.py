"""Definition finale des groupes de la documentation (id, feuille, titre, liste de reperes)."""
G = []
def g(i, sheet, title, refs, sub=''):
    G.append(dict(id=i, sheet=sheet, title=title, refs=refs.split(), sub=sub))
R = 'board_safety'
g('P1', R, "Entree 12 V et protections", "J4 F1 D9 Q6 R186 D10 C1 C2")
g('P2', R, "Pre-regulateur 12 V vers 6,5 V", "U80 C161 C162")
g('P3', R, "Protection eFuse +6,5 V (U83)", "U83 R165 R166 R167 C167 C168")
g('P4', R, "Regulateur 5 V (TPS7A2601)", "U7 R138 R139 C5 C12 C13")
g('P5', R, "Protection eFuse +5 V (U84)", "U84 R168 R169 R170 C169 C170 C16 C17")
g('P6', R, "Regulateur 3,3 V et protection eFuse (U1, U85)", "U1 C6 U85 R171 R172 R173 C171 C172")
g('P7', R, "Interfaces Nucleo / STM32 (J5, J9)", "J5 J9 R3 R4 R5")
L = 'interverrouillage'
g('L1', L, "Arret 5 V / STOP", "U18 R19 R20 R21 R25 C51 C52 C53 SW1")
g('L2', L, "Fenetre d'alimentation 5 V", "U63 U64 R146 R147 R148 R149 C134 C135")
g('L3', L, "Alimentation logique et reference 2,5 V", "U44 U45 R83 R84 R85 R86 R87 C103 C104 C105 C106 C107 C108")
g('L4', L, "Fenetre d'alimentation 12 V", "U65 R150 R151 R152 R153 C136")
g('L5', L, "Arret d'urgence externe, voie 1", "J18 U81 R162 R163 C163 C164")
g('L6', L, "Watchdog", "U43 R80 R81 R82 R122 C102")
g('L7', L, "Presence RF et controle de repos avant armement", "U46 U47 R88 R123 C109 TP8")
g('L8', L, "Armement manuel", "SW2 R105 R124 C126 U53")
g('L9', L, "Validation / CLEAR", "U74 D3 R164 C165 TP9")
g('L10', L, "Verrou d'armement et autorisation de GATE", "U58 U75 R32 R125 R127 C123 TP7 TP10")
g('L11', L, "Configuration et interverrouillage", "R27")
g('L12', L, "Diagnostics de securite (J20), decouplages et portes inutilisees", "J20 C110 C118 C156 C157 C192")
D = 'detection_rapide'
g('D1', D, "Chaine J1 incident : tampon RF", "U12 R10 R11 R12 R154 R155 R158 C32 C35 C40 C158 TP13")
g('D2', D, "Chaine J2 reflechi : tampon RF", "U32 R60 R61 R62 R156 R157 R159 C81 C82 C83 TP29 U77")
g('D3', D, "Reference 2,5 V, polarisation RF et sortie RF_EVENTS", "U38 U14 R13 R14 R113 C34 C37 C39 C41 C42 C96 C97 TP6 TP14")
g('D4', D, "DAC80504 : quatre seuils J1/J2", "U17 R28 R29 R30 R31 C43 C44 C45 C46 C191 C193 TP5")
g('D5', D, "Detection de surlimite J1", "U13 R15 R16 R76 R77 R78 R79 RV1 R109 R110 R111 R112 C33 C36 C38 C47 C48 C49 C50 TP1 TP2 TP3 TP4")
g('D6', D, "Detection de surlimite J2", "U33 R17 R18 R114 R115 R116 R117 R118 C84 C85 C86 C91 C92 TP27 TP28 TP30")
g('D7', D, "Defaut combine, verrous de gamme et OV_TRIP", "U76 U78 U79 U82 R119 R160 R161 C87 C159 C160 C166 J16 TP15")
M = 'mesures_rms'
g('M1', M, "Mesure RMS J1 (ADL5511 U8)", "J1 R6 C18 C19 C22 C24 C26 U8 C3 R1 R8 J10 TP11 C28 C30")
g('M2', M, "Mesure RMS J2 (ADL5511 U9)", "J2 R7 C20 C21 C23 C25 C27 U9 C4 R2 R9 J11 TP12 C29 C31")
g('M3', M, "Commande d'activation des detecteurs RMS", "U66 C130")
A = 'monitoring_adc'
g('A1', A, "ADC MCP3208 et reference 3,0 V", "U28 U30 R52 R53 C74 C75 C76 C77 C78 C79 C80 TP16")
g('A2', A, "Voies CH0 / CH1 : RMS J1 / J2 (tampons U29A/B)", "U29 R40 R41 R136 R137 C66 C67 TP17 TP18")
g('A3', A, "Voies CH2 a CH5 : relecture des seuils", "R42 R43 R44 R45 C68 C69 C70 C71 TP19 TP20 TP21 TP22")
g('A4', A, "Voies CH6 / CH7 : surveillance 5 V et 3,3 V", "R46 R47 R48 R49 R50 R51 C72 C73 TP23 TP24")
g('A5', A, "Retours GATE entree / sortie", "U31 R54 R55 R56 R57 R58 R59 TP25 TP26")
T = 'interface_tomco'
g('T1', T, "Interface amplificateur : GATE, J6/J7", "U27 J6 J7 R35 R36 R37 R38 C65")
g('T2', T, "Arret d'urgence voie 2 et SHUTDOWN (relais statique U4)", "U4 Q1 D1 J13 J19 R39 R33 R34 C14 C15")
C = 'coupure_transducteur'
g('C1', C, "Chemin RF : interrupteur serie et derivation amortie", "J21 J22 Q2 Q3 Q4 Q5 R174 D4")
g('C2', C, "Temporisation des commandes depuis Blanking", "U92 U93 U94 D5 D6 R183 R184 C181 C182 C183 C184 C185 TP31 TP32")
g('C3', C, "Pilote isole de l'interrupteur serie", "U86 U87 U88 R175 R176 R177 R178 C173 C174 C175 C176")
g('C4', C, "Pilote isole de la derivation amortie", "U89 U90 U91 R179 R180 R181 R182 C177 C178 C179 C180")
g('C5', C, "Charge fictive : commande, interrupteur et pilote", "U101 D12 R189 C198 C199 Q7 Q8 D11 R188 J23 U99 R187 C197")
g('C6', C, "Charge fictive : alimentation isolee 15 V", "U100 C194 C195 C196")
g('C7', C, "Controle d'etat vers TRX_CUT_OK", "U95 U96 U97 U98 D7 D8 R185 C186 C187 C188 C189 C190 TP33")
N = 'support_nucleo'
g('N1', N, "Entree TR de l'IRM (BNC J24)", "J24 R190 D13 U102 R191 U103 C200 TP34")
g('N2', N, "Supports Nucleo F401RE (J14, J15)", "J14 J15")
