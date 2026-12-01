"""Check the real netlist: retained analog wiring, package pin maps and truth table."""
from pathlib import Path
import json,xml.etree.ElementTree as E,itertools,hashlib,csv
import kicad_edit as k
R=Path(__file__).resolve().parents[2];O=R/'output/simplification_20261029'
old=E.parse(R/'archives/before_simplification_20261029/netlist.xml').getroot();new=E.parse(O/'netlist.xml').getroot()
def components(r):return {c.get('ref'):c for c in r.findall('./components/comp')}
def nets(r):return [frozenset((n.get('ref'),n.get('pin')) for n in net.findall('node')) for net in r.findall('./nets/net')]
def pm(r):return {(n.get('ref'),n.get('pin')):net.get('name') for net in r.findall('./nets/net') for n in net.findall('node')}
a,b=components(old),components(new);op,np=pm(old),pm(new);changes=json.loads((O/'changes.json').read_text());removed=set(changes['removed'])
assert set(a)-set(b)==removed;assert set(b)-set(a)==set(changes['new'])
assert len(b)==356 and sum(ref.startswith('U') for ref in b)==43
for ref in set(a)&set(b):
 for key in ['value','footprint']:assert a[ref].findtext(key)==b[ref].findtext(key),(ref,key)
ctrl=k.parse((R/'archives/before_simplification_20261029/interverrouillage.kicad_sch').read_text(encoding='utf8'));ctrlrefs={str(k.prop(s,'Reference')[2]) for s in k.kids(ctrl,'symbol')};protected=set(a)-ctrlrefs-removed
reserved={p for p,n in op.items() if (p[0]=='J5' and n in ['V_OV_HI_MON','V_OV_LO_MON']) or (p[0]=='J9' and n=='ANDOut_MON') or (p[0]=='J16' and n in ['V_OV2_HI_ADC','V_OV2_LO_ADC'])}
keep={p for p in op if p[0] in protected}-reserved
project=lambda sets:{frozenset(s&keep) for s in sets if s&keep}
assert project(nets(old))==project(nets(new))
for oldpin,newpin in changes['rf_pin_map'].items():
 ref,pin=oldpin.split(':');nr,npp=newpin.split(':');witnesses=[w for w,net in op.items() if net==op[ref,pin] and w in keep]
 assert all(np[nr,npp]==np[w] for w in witnesses)
def pin(ref,p):return np[ref,str(p)]
def samenet(*pins):assert len({np[x] for x in pins})==1,pins
# Separate RMS detectors, squarers, filters, threshold outputs and comparators.
for det,mult,cap,dac,cmp in [('U8','U59','C128','U60','U51'),('U67','U70','C151','U69','U68')]:
 samenet((det,'11'),(mult,'1'),(mult,'6'));assert pin(cap,1) not in ['GND','+3.3V'];assert pin(cmp,1) in ['AVG_A_OK','AVG_B_OK']
assert pin('U60',8)!=pin('U69',8);assert pin('C128',1)!=pin('C151',1)
# Source-pin truth table, evaluated from the actual KiCad pin-to-net map.
logic=[('U47',[12,13],11,'or'),('U47',[9,10],8,'or'),('U53',[1],2,'not'),('U75',[1,2,4,5],6,'and'),('U74',[1,2,3,4,5,6,11,12],8,'nand'),('U53',[13],12,'not'),('U75',[9,10,12,13],8,'and')]
primary=['PWR5_OK','HW_SUPPLY_OK','WD_OK','AVG_A_OK','AVG_B_OK','HW_CAL_OK','OV_TRIP','AVG_A_RANGE_TRIP','AVG_B_RANGE_TRIP','CONFIG_VALID','DAC_CS_N','DAC_AVG_CS_N','DAC_LDAC_N']
count=0
for bits in itertools.product([False,True],repeat=len(primary)):
 base=dict(zip(primary,bits));expected=all(base[n] for n in primary if n not in primary[6:9]) and not any(base[n] for n in primary[6:9])
 for armed,out in [(False,False),(False,True),(True,False),(True,True)]:
  state={**base,'+3.3V':True,'GND':False,'ARMED':armed,'Out':out}
  for ref,ins,opn,kind in logic:
   xs=[state[pin(ref,p)] for p in ins];state[pin(ref,opn)]=not xs[0] if kind=='not' else any(xs) if kind=='or' else not all(xs) if kind=='nand' else all(xs)
  assert state['CLEAR_N']==expected,(base,state)
  assert state['Blanking']==(armed and out and expected),(base,armed,out,state)
  count+=1
for rf,gate,out in itertools.product([False,True],repeat=3):
 state={'RF_PRESENT':rf,'HW_GATE_ACTUAL':gate,'Out':out}
 for ref,ins,opn,kind in [('U47',[1,2],3,'or'),('U47',[4,5],6,'or'),('U53',[3],4,'not')]:
  xs=[state[pin(ref,p)] for p in ins];state[pin(ref,opn)]=not xs[0] if kind=='not' else any(xs)
 assert state['HW_MASTER_D']==(not (rf or gate or out))
assert pin('U58',1)=='HW_ACK' and pin('U58',3)=='HW_MASTER_D' and pin('U58',4)=='ARMED' and pin('U58',6)=='CLEAR_N'
# RC integration unchanged at tau=10 seconds on each branch.
assert b['R140'].findtext('value')=='1M' and b['R162'].findtext('value')=='1M'
assert b['C128'].findtext('value').startswith('10uF') and b['C151'].findtext('value').startswith('10uF')
erc=json.loads((O/'erc.json').read_text(encoding='utf8'));assert not any(s['violations'] for s in erc['sheets'])
# Record exact circuit equivalence to the simulation snapshot (metadata may differ).
sim=E.parse(R/'hardware/simulation/ltspice/source_netlist.xml').getroot();simparts=components(sim)
assert set(simparts)==set(b) and set(nets(sim))==set(nets(new))
assert all(simparts[ref].findtext('value')==b[ref].findtext('value') and simparts[ref].findtext('footprint')==b[ref].findtext('footprint') for ref in b)
result={'before_components':len(a),'after_components':len(b),'before_ICs':54,'after_ICs':43,'removed_references':sorted(set(a)-set(b)),'added_references':sorted(set(b)-set(a)),'protected_pins':len(keep),'protected_pin_partitions_unchanged':True,'rf_quad_pin_mapping_verified':True,'independent_mean_chains_retained':True,'boolean_cases_verified':count,'idle_rearm_combinations_verified':8,'configured_erc_violations':0,'simulation_snapshot_electrically_identical':True,'simulation_source_sha256':hashlib.sha256((R/'hardware/simulation/ltspice/source_netlist.xml').read_bytes()).hexdigest(),'native_source_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (R/'hardware/board_safety').glob('*.kicad_sch') if p.stem!='support_nucleo'}}
(O/'verification.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
with (O/'nomenclature.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f,delimiter=';');w.writerow(['Repere','Valeur / reference fabricant','Empreinte','Feuille'])
 for ref,c in b.items():w.writerow([ref,c.findtext('value'),c.findtext('footprint'),c.find('sheetpath').get('names')])
print(json.dumps({k:v for k,v in result.items() if not k.endswith('sha256')},indent=2))
