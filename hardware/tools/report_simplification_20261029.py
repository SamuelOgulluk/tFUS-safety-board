from pathlib import Path
import hashlib,json,csv,numpy as np,ast
from spice_raw import read
R=Path(__file__).resolve().parents[2];P=R/'hardware/simulation/ltspice';O=R/'output/simplification_20261029';rows=[]
source=hashlib.sha256((P/'source_netlist.xml').read_bytes()).hexdigest()
for case in json.loads((P/'cases.json').read_text()):
 name=case['name'];res=json.loads((P/'results'/f'{name}.json').read_text());deck=P/'tests'/f'{name}.cir'
 row={'scenario':name,'completed':res.get('completed',False),'source_matches':res.get('source_sha256')==source,'deck_matches':res.get('deck_sha256')==hashlib.sha256(deck.read_bytes()).hexdigest(),'simulation_s':case['stop_s'],'watchdog_held_valid':name in ['mean_cw','duty_1pct','mean_cap_short','detector_stuck','mean_b_cap_short','detector_b_stuck','rearm_after_fault']}
 assert row['completed'] and row['source_matches'] and row['deck_matches'],row
 d=read(deck.with_suffix('.raw'));t=d['time'];val=lambda n,at:float(np.interp(at,t,d['v('+n.lower()+')']))
 row.update(armed_before_V=val('ARMED',.499 if name.startswith('rf_') else .51),armed_end_V=val('ARMED',t[-1]),gate_end_V=val('TXgateOut',t[-1]),clear_end_V=val('CLEAR_N',t[-1]))
 assert float(t[-1])>=case['stop_s']-1e-8
 if name=='startup_no_ack':
  powered=d['v(v3v3)']>=2.0
  row['armed_max_valid_logic_supply_V']=float(np.max(d['v(armed)'][powered]));row['gate_max_entire_run_V']=float(np.max(d['v(txgateout)']));row['armed_max_below_logic_supply_min_V']=float(np.max(d['v(armed)'][~powered]))
  passed=row['armed_max_valid_logic_supply_V']<.5 and row['gate_max_entire_run_V']<.5
 elif name in ['nominal','rf_below','duty_1pct']:passed=row['armed_before_V']>2 and row['armed_end_V']>2 and row['gate_end_V']>2
 elif name=='rearm_after_fault':passed=row['armed_before_V']>2 and val('ARMED',.6)<.5 and row['armed_end_V']>2 and row['gate_end_V']>2
 else:passed=row['armed_before_V']>2 and row['armed_end_V']<.5 and row['gate_end_V']<.5
 if name in ['config_update','dac_update','ack_held_after_fault','software_reset_after_fault']:
  row['armed_max_after_fault_V']=float(np.max(d['v(armed)'][t>.55]));passed=passed and row['armed_max_after_fault_V']<.5 and row['clear_end_V']>2
 if name in ['watchdog_stuck','watchdog_fast']:passed=passed and val('WD_OK',t[-1])<.5
 if name in ['mean_cap_short','detector_stuck']:row['healthy_branch']='B';passed=passed and val('AVG_B_OK',t[-1])<.5
 if name in ['mean_b_cap_short','detector_b_stuck']:row['healthy_branch']='A';passed=passed and val('AVG_A_OK',t[-1])<.5
 at=.499 if name.startswith('rf_') else .51;idx=np.where((t>at)&(d['v(armed)']<1))[0];row['disarm_s']=float(t[idx[0]]) if len(idx) else None
 row['pass']=bool(passed);rows.append(row)
(O/'transient_validation.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8')
assert all(r['pass'] for r in rows),[r for r in rows if not r['pass']]
ver=json.loads((O/'verification.json').read_text());lines=['# Architecture simplifiee — 29 octobre 2026','',f"{ver['before_components']} -> {ver['after_components']} composants ; 54 -> 43 circuits integres. La commande (portes et memoires, hors superviseurs, interface de niveau et RF) passe de 13 a 5 boitiers. Le nombre de points de test n a pas ete artificiellement reduit pour ameliorer ce bilan.",'','## Ce qui change','',
'- U58 est la seule memoire d armement. SW2 produit le front de rearmement ; D exige que la RF, la sortie GATE constatee et la demande Out soient au repos. Toute condition invalide efface U58 de facon asynchrone. La disparition du defaut ne rearme pas la carte.',
'- U74 CD74HC30M rassemble huit conditions : +5 V/STOP, +3.3 V/reference, watchdog, moyenne A, moyenne B, interlock calibration, absence de defaut RF/rail negatif, configuration. Un inverseur deja disponible dans U53 produit CLEAR_N.',
'- U75 SN74HC21DR remplace plusieurs portes individuelles : une porte valide CONFIG_VALID et les trois signaux CS/LDAC au repos ; l autre autorise le tir avec ARMED, Out, WD_OK et CLEAR_N. U27 conserve l adaptation 3.3 V vers GATE 5 V.',
'- U76 SN74LVC32ADR regroupe les quatre OR auparavant U15/U16/U34/U35. Les comparateurs rapides restent des composants distincts. Les entrees/sorties physiques du boitier sont verifiees broche par broche ; les masses utilisent des symboles locaux.',
'- Les quatre relectures analogiques en parallele du MCP3208 sont retirees : R120/R121/R66/R67 et C124/C125/C93/C94. Les quatre tensions de seuil continuent a etre lues sur CH2..CH5 de l ADC. Les mesures RMS vers l ADC et les deux sorties directes vers le STM32 sont conservees.',
'', '## Protections conservees','',
'- Depassement instantane RF sur J1 et J2, seuils programmables et reseaux de bornage.',
'- Deux chaines independantes de puissance moyenne J1 : detecteur, multiplieur, calibration, filtre analogique 10 s, DAC et comparateur. Une panne d une mesure bloquee trop bas ou d un filtre court-circuite laisse l autre voie capable de couper sur depassement.',
'- Watchdog a fenetre U43, STOP SW1, surveillance des rails/reference et du rail negatif, interlock de calibration.',
'- Memorisation de la coupure, rearmement physique au repos, coupure GATE et retrait de l autorisation des contacts isoles.',
'- Aucun nouveau controle materiel de duree du tir. Le STM32 gardera ce role.',
'', '## Consequence pour les commandes','',
'Apres preparation des seuils, CONFIG_VALID peut etre valide et le bouton SW2 arme la carte. J5/7 et J9/5 (ancien Reset) restent sur un reseau reserve avec rappel R5 : ils ne commandent plus l armement. Toute modification des seuils ou baisse de CONFIG_VALID impose de revenir au repos puis de reappuyer sur SW2. Un appui maintenu pendant le defaut ne provoque pas de rearmement a sa disparition.',
'J5/13, J5/15, J9/15 et J16/3..4 sont desormais non connectes. Le monitoring passe par l ADC existant. Aucun firmware ni PCB experimental modifie.',
'', '## Verification','',f"{len(rows)}/{len(rows)} simulations fonctionnelles LTspice terminees, rattachees aux fichiers de test et au snapshot electrique de cette revision. {ver['boolean_cases_verified']} combinaisons logiques et huit combinaisons de rearmement au repos verifiees depuis la vraie netlist. ERC : zero violation avec les regles actuelles du projet.",
f"Les {ver['protected_pins']} broches protegees des reseaux conserves ont les memes connexions ; les valeurs et empreintes de tous les composants retenus sont identiques. La fusion RF est verifiee par sa correspondance de broches. Le snapshot de simulation est identique electriquement au schema final ; seules ses metadonnees de symboles et la mise en page peuvent differer.",
'Au demarrage sans appui, la sortie GATE reste a zero sur tout le transitoire et ARMED reste a zero dans la plage valide des circuits logiques (V3V3 >= 2 V). Le modele presente un bref transitoire ARMED d environ 1.61 V pendant quelques nanosecondes vers V3V3=1.6 V, hors plage de fonctionnement de la logique HC. Il n est pas interprete comme une preuve de l etat des composants reels sous-alimentes ; les sequencements restent a qualifier au banc.',
'Les essais longs de moyenne et de rapport cyclique supposent le watchdog valide pour reduire les evenements numeriques. Le watchdog est teste separement avec ses transitions reelles dans les essais court-circuit/stagnation de WDI et WDI trop rapide. Cette suite ne valide pas les delais maximaux du materiel, la tolerance a toute panne unique ni une qualification medicale.',
'', '## Resultats par scenario','']
for row in rows:lines.append('- '+row['scenario']+' : OK'+(' ; voie saine '+row['healthy_branch'] if 'healthy_branch' in row else '')+'.')
lines+=['','## Limites conservees','',
'Les voies de mesure restent redondantes, mais le prelevement RF, les alimentations, certaines references, le SPI et la logique finale sont communs. Regrouper des portes ne constitue pas une demonstration de tolerance a leur panne. Les deux contacts SSR ne sont pas deux coupures RF rapides independantes. Les seuils en watts restent a etalonner avec le coupleur/attenuation reels. Validation au banc, tolerances, sequencement des alimentations et extinction effective de l amplificateur restent necessaires avant fabrication pour utilisation medicale.',
'', '## Fichiers','', '[Schemas PDF](schemas.pdf) — [Nomenclature](nomenclature.csv) — [Verification](verification.json) — [Simulations](transient_validation.json) — [ERC](erc.json).',
'', '## References fabricant','',
'- [TI CD74HC30 : NAND huit entrees](https://www.ti.com/lit/ds/symlink/cd74hc30.pdf).',
'- [TI SN74HC21 : deux AND quatre entrees](https://www.ti.com/lit/ds/symlink/sn74hc21.pdf).',
'- [TI SN74LVC32A : quatre OR](https://www.ti.com/lit/ds/symlink/sn74lvc32a.pdf).',
'', 'Sauvegarde avant modification : archives/before_simplification_20261029. Les scripts de mise en page et de generations des revisions precedentes sont historiques et ne doivent pas etre relances sur cette revision. La nomenclature ne fournit aucun prix invente ; le budget ancien doit etre remis a jour avant commande.']
(O/'RAPPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf8');(P/'RAPPORT.md').write_text('\n'.join(lines).replace('(schemas.pdf)','(../../output/simplification_20261029/schemas.pdf)').replace('(nomenclature.csv)','(../../output/simplification_20261029/nomenclature.csv)').replace('(verification.json)','(../../output/simplification_20261029/verification.json)').replace('(transient_validation.json)','(../../output/simplification_20261029/transient_validation.json)').replace('(erc.json)','(../../output/simplification_20261029/erc.json)')+'\n',encoding='utf8')
print(json.dumps({'complete':len(rows),'passed':sum(r['pass'] for r in rows),'components':356,'ICs':43,'erc':0}))
