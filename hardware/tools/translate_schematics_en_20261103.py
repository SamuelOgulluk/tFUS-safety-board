from pathlib import Path
import sys,copy,re,json,shutil,hashlib
sys.path.insert(0,'hardware/tools');import kicad_edit as k
src=Path('hardware/tools/preroute_cleanup_20261103.py').read_text(encoding='utf8');exec(src[src.index('def spans'):src.index('roots=')])
B=Path('hardware/board_safety');A=Path('archives/before_english_schematics_20261103');assert not A.exists(),'Backup already exists; do not rerun translation blindly'
A.mkdir()
for p in B.iterdir():
 if p.suffix in ['.kicad_sch','.kicad_pcb','.kicad_pro','.kicad_sym']:shutil.copy2(p,A/p.name)
shutil.copy2('output/guide_actuel/netlist.xml',A/'before.xml')
T={
'ALIMENTATIONS ET INTERFACE STM32':'POWER SUPPLIES AND STM32 INTERFACE',
'PROTECTION +5V : OVLO + COURANT':'+5V PROTECTION: OVLO + CURRENT LIMIT',
'PROTECTION +6V5 : OVLO + COURANT':'+6V5 PROTECTION: OVLO + CURRENT LIMIT',
'PROTECTION +3.3V : OVLO + COURANT':'+3.3V PROTECTION: OVLO + CURRENT LIMIT',
'PRE-REGULATEUR 12 V -> 6,5 V (decharge thermique de U7)':'12 V -> 6.5 V PRE-REGULATOR (reduces U7 power dissipation)',
'DETECTION RAPIDE RF - UN DAC / SEUILS BORNES / PRESENCE COMMUNE':'FAST RF DETECTION - ONE DAC / BOUNDED THRESHOLDS / SHARED RF PRESENCE',
'J2 - DEPASSEMENT':'J2 - OVERLIMIT DETECTION',
'DEFAUT COMMUN':'COMBINED FAULT',
'DAC80504 - QUATRE SEUILS J1/J2':'DAC80504 - FOUR J1/J2 THRESHOLDS',
'REFERENCE FIXE ET BIAIS RF':'FIXED REFERENCE AND RF BIAS',
'J2 REFLECHI':'J2 REFLECTED',
'J1 INCIDENT':'J1 FORWARD',
'J1 - DEPASSEMENT':'J1 - OVERLIMIT DETECTION',
'AUTORISATION DES CONTACTS ET INTERFACE ISOLEE':'RELAY ENABLE AND ISOLATED INTERFACE',
"ARRET D'URGENCE - CANAL 2 : contact NC en serie avec l'interlock Tomco":'EMERGENCY STOP - CHANNEL 2: NC contact in series with the Tomco interlock',
'INTERFACE AMPLI - GATE / SHUTDOWN / STATUS':'AMPLIFIER INTERFACE - GATE / SHUTDOWN / STATUS',
'DIAGNOSTIC SECURITE - LOGIQUE 3,3 V':'SAFETY DIAGNOSTICS - 3.3 V LOGIC',
'CONFIGURATION ET INTERLOCK':'CONFIGURATION AND INTERLOCK',
'5V / ARRET':'5V / STOP',
'PORTES NON UTILISEES':'UNUSED GATES',
'ALIMENTATIONS DES BOITIERS LOGIQUES':'LOGIC IC POWER SUPPLIES',
'VALIDATION / EFFACEMENT':'VALIDATION / CLEAR',
'MEMOIRE ET AUTORISATION GATE':'ARMING LATCH AND GATE ENABLE',
'ACQUITTEMENT PHYSIQUE':'MANUAL ARMING',
'FENETRE 12V':'12V SUPPLY WINDOW',
'PRESENCE RF ET REPOS AVANT ARMEMENT':'RF PRESENCE AND IDLE CHECK BEFORE ARMING',
'LOGIQUE / REFERENCE':'LOGIC SUPPLY / REFERENCE',
'FENETRE 5V':'5V SUPPLY WINDOW',
"ARRET D'URGENCE EXTERNE - CANAL 1 (boucle NC : fil coupe = arret)":'EXTERNAL EMERGENCY STOP - CHANNEL 1 (NC loop: broken wire = stop)',
'ETIREMENT OV_TRIP : impulsions de quelques ns -> ~1 us avant la logique HC':'OV_TRIP PULSE STRETCHING: few-ns pulses -> ~1 us before HC logic',
'DEUX MESURES RMS - J1 INCIDENT / J2 REFLECHI':'TWO RMS MEASUREMENTS - J1 FORWARD / J2 REFLECTED',
'ACQUISITION - HUIT VOIES VERS LE STM32':'DATA ACQUISITION - EIGHT CHANNELS TO STM32',
'CN7/5 VDD et CN7/16 3V3 ne sont PAS relies au 3.3V SAR. CN7/6 E5V recoit le +5V SAR.':'CN7/5 VDD and CN7/16 3V3 are NOT tied to SAR 3.3V. CN7/6 E5V receives SAR +5V.',
'PCB : entraxe entre centres des supports = 60.96 mm ; lignes exterieures = 63.50 mm. USB oriente vers le haut.':'PCB: socket centre spacing = 60.96 mm; outer rows = 63.50 mm. USB faces upwards.',
'Configurer JP5 sur E5V (2-3), JP1 retire. Verifier le bilan de courant et la dissipation du 5V avant alimentation.':'Set JP5 to E5V (2-3); remove JP1. Check the 5V current budget and power dissipation before power-up.',
'Source : ST UM1724, plan mecanique fig.5 et brochage F401RE table 29. Implantation mecanique avant placement/routage.':'Source: ST UM1724, mechanical drawing Fig. 5 and F401RE pinout Table 29. Check mechanical fit before layout.',
'NUMEROTATION : empreinte femelle KiCad vue PCB. Pad 1 = CNx/2 ; pad 2 = CNx/1, puis paires successives.':'NUMBERING: KiCad female footprint, PCB view. Pad 1 = CNx/2; pad 2 = CNx/1, then successive pairs.',
'H1 / H2 / H3 : trois fixations M2 isolantes. Hauteur illustree 12 mm, a ajuster aux connecteurs et aux queues de broches.':'H1 / H2 / H3: three insulated M2 mounts. Shown height: 12 mm; adjust for connectors and pin tails.',
'J14 / J15 : supports femelles traversants 2 x 19, pas 2.54 mm. Carte Nucleo conservee complete avec ST-LINK.':'J14 / J15: through-hole 2 x 19 female sockets, 2.54 mm pitch. Keep the complete Nucleo board with ST-LINK.',
'NUCLEO-F401RE AU-DESSUS DU PCB - CONNECTEURS ST MORPHO':'NUCLEO-F401RE ABOVE THE PCB - ST MORPHO CONNECTORS',
'J5 conserve uniquement comme acces de service DNP. Aucune bibliotheque supplementaire a installer.':'J5 retained as a DNP service header only. No additional library installation required.',
'DETECTION RAPIDE RF':'FAST RF DETECTION',
'SUPPORT NUCLEO F401RE':'NUCLEO F401RE SUPPORT',
'LOGIQUE SECURITE / COUPURE':'SAFETY LOGIC / SHUTDOWN',
'MONITORING ADC / LOG':'ADC MONITORING / LOGGING',
'ANALOGIQUE / J1 A+B / J2':'ANALOG / J1 A+B / J2',
'INTERFACE TOMCO':'TOMCO INTERFACE',
'ARRET URGENCE CH1':'EMERGENCY STOP CH1',
'ARRET URGENCE CH2':'EMERGENCY STOP CH2',
'ACK PHYSIQUE':'MANUAL ARM',
'STOP / DESARMEMENT':'STOP / DISARM',
'SUPPORT_M2_NYLON':'M2_NYLON_STANDOFF',
'25 tours; regler RF coupee; controler TP3/TP4':'25 turns; adjust with RF off; check TP3/TP4',
'Reglage symetrique largeur presence RF F07; curseur lie a la borne 3':'F07 symmetric RF presence window adjustment; wiper tied to terminal 3',
'ADC deselection au demarrage':'ADC deselected at startup',
'ADC monitoring 8 voies 12 bits SPI 3.3 V':'8-channel 12-bit SPI monitoring ADC, 3.3 V',
'Amortissement sortie GATE':'GATE output damping',
'Arret local normalement ouvert':'Normally open local stop',
'Buffers acquisition RMS et alimentations':'RMS and supply measurement buffers',
'Commande basse des SSR 5 V':'5 V SSR low-side driver',
'Coupure rapide GATE Tomco':'Fast Tomco GATE cutoff',
'Delai de stabilisation':'Settling delay',
'Diagnostic des autorisations et CLEAR_N':'Enable conditions and CLEAR_N diagnostics',
'Diviseur rail /2':'Supply divider /2',
'Entree TTL de securite au repos':'Safety TTL input default low',
'Faisceau interverrouillage Tomco':'Tomco interlock harness',
'Filtre sense':'Sense input filter',
'Fixation Nucleo, entretoise isolante diametre externe <=4 mm':'Nucleo mount, insulating standoff outside diameter <=4 mm',
'Gate externe absent = arret':'No external GATE signal = stop',
'Isolation MISO ADC':'ADC MISO isolation',
'Isolation grille SSR':'SSR gate isolation',
'Isolation prise de mesure GATE':'GATE sense input isolation',
'Isolation retour logique':'Logic feedback isolation',
'Pont surveillance +5V':'+5V monitoring divider',
'Pullup reset superviseur':'Supervisor reset pull-up',
'Quatre seuils programmables STM32':'Four STM32-programmable thresholds',
'Rappel arret local':'Local stop pull-up',
'Reference ADC 3.000 V':'3.000 V ADC reference',
'Reference ADC reservoir':'ADC reference reservoir',
'Reference U17 REF':'U17 REF decoupling',
'Reserve U17':'U17 local reservoir',
'Retour GATE 5 V vers STM32 3.3 V':'5 V GATE feedback to 3.3 V STM32',
'Retour bas si buffer hors tension':'Feedback pulled low when buffer is unpowered',
'SHUTDOWN actif si SSR ouvert':'SHUTDOWN asserted when SSR is open',
'SSR eteints hors tension':'SSRs off when unpowered',
'Sortie GATE au repos':'GATE output default low',
'Support femelle 2x19 pour CN10':'2x19 female socket for CN10',
'Support femelle 2x19 pour CN7':'2x19 female socket for CN7',
'Surveillance +5V':'+5V monitoring',
}
P=[('Decouplage reference ','Reference decoupling '),('Decouplage local ','Local decoupling '),('Decouplage ','Decoupling '),('Point de test ','Test point '),('Etat par defaut ','Default state '),('Filtre seuil ','Threshold filter '),('Isolation sortie DAC ','DAC output isolation '),('Isolation acquisition ','Acquisition isolation '),('Reservoir / lissage ADC ','ADC reservoir / smoothing ')]
def translate(v):
 if v in T:return T[v]
 for a,b in P:
  if v.startswith(a):return b+v[len(a):]
 if v.startswith('Protection ') and v.endswith(' OVLO courant'):return v.replace('Protection ','Protection ').replace(' OVLO courant',' OVLO / current limit')
 return v
changes=[];visible_unmapped=[]
for p in B.glob('*.kicad_sch'):
 r=k.parse(p.read_text(encoding='utf8'));old=copy.deepcopy(r)
 for n in r[1:]:
  if not isinstance(n,list):continue
  if n[0] in ['text','text_box']:
   v=str(n[1]);w=translate(v)
   if v!=w:n[1]=k.Q(w);changes.append([p.name,'text',v,w])
   elif not re.fullmatch(r'CH\d|WATCHDOG',v):visible_unmapped.append([p.name,v])
  if n[0]=='sheet':
   for pr in k.kids(n,'property'):
    if pr[1]=='Sheetname':
     v=str(pr[2]);w=translate(v)
     if v!=w:pr[2]=k.Q(w);changes.append([p.name,'Sheetname',v,w])
  if n[0]=='symbol':
   for pr in k.kids(n,'property'):
    if pr[1] in ['Value','Role','Adjustment','Description']:
     v=str(pr[2]);w=translate(v)
     if v!=w:pr[2]=k.Q(w);changes.append([p.name,str(pr[1]),v,w])
 if r!=old:save(p,old,r)
# Synchronize only translated display values and descriptions on existing PCB footprints.
p=B/'board_safety.kicad_pcb';r=k.parse(p.read_text(encoding='utf8'));old=copy.deepcopy(r)
for f in k.kids(r,'footprint'):
 for pr in k.kids(f,'property'):
  if pr[1] in ['Value','Role','Adjustment','Description']:pr[2]=k.Q(translate(str(pr[2])))
if r!=old:save(p,old,r)
O=Path('output/english_schematics_20261103');O.mkdir(exist_ok=True);(O/'translations.json').write_text(json.dumps(dict(changes=changes,unmapped_notes=visible_unmapped),ensure_ascii=False,indent=2),encoding='utf8')
print('Translated items',len(changes),'unmapped notes',visible_unmapped)
assert not visible_unmapped
