"""Current revision report: completed numerical runs plus explicit behavior assertions."""
from pathlib import Path
import json,hashlib,ast,numpy as np,sys
from spice_raw import read
ROOT=Path(__file__).resolve().parents[2];P=ROOT/'hardware/simulation/ltspice';O=ROOT/'output/redundancy_20261029';(O/'plots').mkdir(exist_ok=True)
# Reuse only the plotting function, without executing the historical report.
a=ast.parse((ROOT/'archives/before_redundancy_20261029/report_ltspice.py').read_text(encoding='utf8'))
exec(compile(ast.Module(body=[x for x in a.body if isinstance(x,ast.FunctionDef) and x.name=='plot'],type_ignores=[]),'plot_helper','exec'))
source=hashlib.sha256((P/'source_netlist.xml').read_bytes()).hexdigest();rows=[]
for case in json.loads((P/'cases.json').read_text()):
 n=case['name'];f=P/'results'/f'{n}.json';r=json.loads(f.read_text()) if f.exists() else {'completed':False}
 row=dict(name=n,completed=False,expected='remain_armed' if n in ['nominal','duty_1pct','rf_below'] else 'disarm')
 h=hashlib.sha256((P/'tests'/f'{n}.cir').read_bytes()).hexdigest()
 row['same_deck']=r.get('deck_sha256')==h;row['same_source']=r.get('source_sha256')==source
 if r.get('completed') and row['same_deck'] and row['same_source']:
  d=read(P/'tests'/f'{n}.raw');t=d['time'];row['simulated_until_s']=float(t[-1]);row['completed']=float(t[-1])>=case['stop_s']-1e-8
  if row['completed']:
   at=.499 if n.startswith('rf_') else .51;val=lambda k,at:float(np.interp(at,t,d['v('+k.lower()+')']))
   row['armed_before_V']=val('ARMED',at);row['armed_end_V']=val('ARMED',t[-1]);row['gate_end_V']=val('TXgateOut',t[-1]);row['avg_a_ok_end_V']=val('AVG_A_OK',t[-1]);row['avg_b_ok_end_V']=val('AVG_B_OK',t[-1])
   idx=np.where((t>at)&(d['v(armed)']<1))[0];row['disarm_s']=float(t[idx[0]]) if len(idx) else None
   row['pass']=row['armed_before_V']>2 and ((row['armed_end_V']>2 and row['gate_end_V']>2) if row['expected']=='remain_armed' else (row['armed_end_V']<.5 and row['gate_end_V']<.5))
   if n in ['mean_cap_short','detector_stuck']:row['pass']=row['pass'] and row['avg_b_ok_end_V']<.5;row['healthy_backup']='B'
   if n in ['mean_b_cap_short','detector_b_stuck']:row['pass']=row['pass'] and row['avg_a_ok_end_V']<.5;row['healthy_backup']='A'
   if n in ['mean_cw','mean_cap_short','detector_stuck','mean_b_cap_short','detector_b_stuck']:
    plot(d,n,n,[['AVG_J1_POWER_BUFFER','AVG_B_POWER_BUFFER','AVG_J1_LIMIT'],['AVG_A_OK','AVG_B_OK','HW_AVG_OK'],['ARMED','TXgateOut']])
   if n=='rf_j1':plot(d,n,n,[['PEAK_RF','V_OV_HI','V_OV_LO'],['ARMED','TXgateOut']],.499999,.50006)
 rows.append(row)
(O/'transient_validation.json').write_text(json.dumps(rows,indent=2),encoding='utf8')
cal=O/'ad734_trim_characterization.json';c=json.loads(cal.read_text()) if cal.exists() else None
ok=sum(r.get('pass',False) for r in rows);complete=sum(r['completed'] for r in rows)
lines=['# Carte corrigee â€” revision du 29 octobre 2026','',f'385 reperes, six feuilles. {complete}/{len(rows)} simulations terminees et rattachees a cette revision ; {ok}/{len(rows)} comportements attendus verifies. Les echecs/incomplets ne sont pas presentes comme valides.','',
'## Corrections appliquees','',
'- J1 A : U8 -> U59 -> R140/C128 -> U61 -> U51. J1 B : U67 -> U70 -> R162/C151 -> U71 -> U68. J2 conserve U9. Les deux filtres nominaux restent a 10 s. Il y a desormais trois detecteurs RMS.',
'- U60 et U69 sont deux DAC MCP4921 physiques distincts avec sorties distinctes. Ils recoivent le meme mot via le bus et le chip-select partages, sans nouveau protocole firmware. Leurs reseaux de seuil et leurs comparateurs sont distincts.',
'- U72 exige les deux autorisations des comparateurs de moyenne. Une panne bloquant une mesure trop bas n’est pas diagnostiquee en elle-meme : l’autre voie conserve la protection contre le depassement. U73 combine les deux surveillances du rail negatif. Les defauts rejoignent la memorisation et la coupure existantes. Aucun temporisateur de duree de tir ajoute.',
'- RV3/RV4 permettent de corriger le terme lineaire avant le carre (X2/Y2) ; RV1/RV2 corrigent le decalage de sortie (Z2). Les quatre ajustables sont des 10 kohms multitours, avec injection 10 kohms/332 ohms. Leur plage nominale non chargee est environ 0..80 mV pour X2/Y2 et +/-80 mV pour Z2. Ils doivent etre regles sur chaque carte ; les positions de simulation ne sont pas des reglages de fabrication.',
'- R11/R60 passent a 8,87 kohms : division RF nominale 2200/11070 = 0,198735. R111/R116 passent a 2 kohms et R112/R117 a 1,91 kohm pour permettre des seuils haut/bas complementaires autour du centre RF. Les anciens codes DAC/calibrations ne doivent pas etre reutilises.',
'- Six feuilles conservees ; les groupes existants sont dupliques avec leurs decouplages a proximite. Deux formats de feuille sont agrandis pour placer les nouveaux groupes. Le PCB experimental et le firmware ne sont pas modifies.','',
'## Resultats de la revision','']
for r in rows:
 line='- '+r['name']+' : '+('OK' if r.get('pass') else 'A VERIFIER / NON TERMINE')
 if r.get('completed'):
  line+=f" ; ARMED avant {r['armed_before_V']:.3f} V, fin {r['armed_end_V']:.3f} V, sortie GATE fin {r['gate_end_V']:.3f} V"
  if r.get('disarm_s') is not None:line+=f" ; coupure a t={r['disarm_s']:.9g} s"
  if r.get('healthy_backup'):line+=' ; voie saine '+r['healthy_backup']+' responsable de la coupure'
 lines.append(line+'.')
lines+=['','Le depassement moyen applique 0,3 V crete equivalent a t=0,5 s, avec seuil au code DAC 555. Le signal reste sous la limite RF programmee. Les calculs de moyenne conservent le signal watchdog 4 ms par defaut (HOLD_WD_GOOD=0). Le mode optionnel LTSPICE_FULL_CLOCK=0 peut reduire les evenements numeriques en supposant le watchdog valide ; il ne doit pas etre utilise pour qualifier ce dernier. Les modeles de detecteurs RMS, logique et superviseurs restent fonctionnels, comme dans la version precedente. Les essais rapides complets utilisent le pic equivalent ; la porteuse est verifiee separement avec les macros TI. Les temps numeriques de blank ne sont pas des maxima garantis du materiel.','',
'Les deux DAC recevant le meme code, retenir un code commun conservateur qui respecte la limite pour CHACUNE des deux calibrations, avec ses erreurs et derives. Prendre simplement la calibration moyenne des deux voies laisserait une voie moins sensible couper trop tard.', '', '## Caracterisation du reglage AD734','']
if c:
 lines += [f"Le macro-modele ADI et les reseaux resistifs reels permettent ici de ramener le terme constant a {c['final_coefficients'][2]:.6g} V et le terme lineaire a {c['final_coefficients'][1]:.6g} V/V. Le coefficient quadratique obtenu est {c['final_coefficients'][0]:.9g} /V, qui doit etre integre a la calibration du gain/seuil.", 'Cette verification porte sur le modele a conditions nominales, avec initialisation de son denominateur interne. Elle ne garantit ni les reglages de composants reels, ni le demarrage, ni les erreurs thermiques du grade AD734BNZ.']
else:lines+=['Caracterisation fabricant en attente : aucun resultat de precision attribue.']
lines+=['','Procedure de banc : injecter trois niveaux connus (repos, niveau intermediaire, niveau haut), mesurer TP31 et TP33, ajuster le terme lineaire puis le zero, repeter si necessaire, et determiner le gain/seuil a partir des mesures. Verifier ensuite TP32/TP34, les rafales prevues et la temperature. Un simple reglage au repos ne suffit pas.','',
'## Limites et fabrication','',
'La redondance porte sur les chaines de mesure. Le prelevement RF_J1, les rails, RF_RMS_EN5V, HW_REF2V5, le bus SPI et la logique finale restent communs. Une panne commune, notamment un court-circuit du noeud RF commun, nâ€™est pas declaree couverte. Cela ne constitue pas une tolerance a toute panne unique.',
'Le coupleur C10067-13 et les deux HAT-6A+ constituent le prelevement externe propose, pas des composants ajoutes sur le PCB. Les niveaux de -46 dB supposent des ports 50 ohms ; la carte conserve ses resistances 75 ohms et la charge des detecteurs doit etre mesuree. La tenue en reflexion totale du coupleur reste a confirmer. Les seuils physiques en watts exigent une calibration de lâ€™ensemble.',
'Les trois ADL5511 et les amplificateurs de precision ajoutent de la consommation. Le budget thermique, les alimentations partielles, les tolerances/derives, la validite impulsionnelle et la coupure RF effective doivent etre verifies sur le futur PCB et au banc. Le PCB experimental est exclu. Cette revision nâ€™est pas liberee pour fabrication medicale.','',
'## Fichiers','',
'- Schemas : [PDF actuel](../../output/redundancy_20261029/schemas.pdf) et sources dans hardware/board_safety/.',
'- Preuves de connexions et ERC : output/redundancy_20261029/verification.json et erc.json.',
'- Resultats : output/redundancy_20261029/transient_validation.json ; fichiers .raw/.log dans hardware/simulation/ltspice/tests/.',
'- Sources fabricant : [AD734](https://www.analog.com/media/en/technical-documentation/data-sheets/AD734.pdf), [ajustable Bourns 3296](https://www.bourns.com/PDFs/3296.pdf). Les autres modeles conservent leur provenance dans models/sources.json.',
'- Les anciens rapports du 27 octobre sont historiques ; les anciens prix ne constituent pas un budget actualise des 385 reperes.','',
'![Condensateur A court-circuite](../../output/redundancy_20261029/plots/mean_cap_short.svg)','',
'![Detecteur B bloque](../../output/redundancy_20261029/plots/detector_b_stuck.svg)']
(P/'RAPPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
(O/'RAPPORT.md').write_text('\n'.join(lines).replace('../../output/redundancy_20261029/','')+'\n',encoding='utf8')
print(json.dumps({'revision':'2026-10-29','completed':complete,'behavior_ok':ok,'total':len(rows),'calibration_model_checked':bool(c)},ensure_ascii=False))
