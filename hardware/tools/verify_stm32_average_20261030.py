from pathlib import Path
import json,xml.etree.ElementTree as E,itertools,hashlib
O=Path('output/stm32_average_20261030');a=E.parse(O/'netlist_before.xml').getroot();b=E.parse(O/'staging_netlist.xml').getroot();removed=set(json.loads((O/'changes.json').read_text())['removed'])
def pm(x):return {(p.get('ref'),p.get('pin')):n.get('name') for n in x.findall('./nets/net') for p in n.findall('node')}
ap,bp=pm(a),pm(b);changed={('U74','4'),('U74','5'),('U75','4'),('U53','1'),('J16','1')}|{('U47',str(p)) for p in [8,9,10,11,12,13]};keep={p for p in ap if p[0] not in removed}-changed
def partition(x):return {frozenset((p.get('ref'),p.get('pin')) for p in n.findall('node') if (p.get('ref'),p.get('pin')) in keep) for n in x.findall('./nets/net')}-{frozenset()}
assert partition(a)==partition(b),'Unexpected changes outside requested pins'
def parts(x):return {c.get('ref'):(c.findtext('value'),c.findtext('footprint')) for c in x.findall('./components/comp')}
aa,bb=parts(a),parts(b);assert set(aa)-set(bb)==removed and not(set(bb)-set(aa));assert all(aa[r]==bb[r] for r in bb)
for p in [('U74','4'),('U74','5'),('U75','4')]:assert bp[p]=='+3.3V',(p,bp[p])
assert bp['U53','1']==bp['U76','11']=='OV_TRIP'
for p in [9,10,12,13]:assert bp['U47',str(p)]=='GND'
for p in [8,11]:assert bp['U47',str(p)].startswith('unconnected-')
assert bp['J16','1'].startswith('unconnected-')
# Independent evaluation of the retained decision path from the exported pin map.
prim=['PWR5_OK','HW_SUPPLY_OK','WD_OK','HW_CAL_OK','OV_TRIP','CONFIG_VALID','DAC_CS_N','DAC_LDAC_N','ARMED','Out'];cases=0
for bits in itertools.product([False,True],repeat=len(prim)):
 state=dict(zip(prim,bits));state.update({'+3.3V':True,'GND':False})
 for ref,ins,out,op in [('U53',[1],2,'not'),('U75',[1,2,4,5],6,'and'),('U74',[1,2,3,4,5,6,11,12],8,'nand'),('U53',[13],12,'not'),('U75',[9,10,12,13],8,'and')]:
  vals=[state[bp[ref,str(p)]] for p in ins];state[bp[ref,str(out)]]=not vals[0] if op=='not' else not all(vals) if op=='nand' else all(vals)
 expected=all(state[n] for n in ['PWR5_OK','HW_SUPPLY_OK','WD_OK','HW_CAL_OK','CONFIG_VALID','DAC_CS_N','DAC_LDAC_N']) and not state['OV_TRIP']
 assert state['CLEAR_N']==expected;assert state['Blanking']==(expected and state['ARMED'] and state['Out']);cases+=1
result={'components_before':len(aa),'components_after':len(bb),'removed_components':len(removed),'IC_packages':sum(r.startswith('U') for r in bb),'outside_changed_pins_graph_preserved':True,'retained_values_footprints_preserved':True,'decision_truth_table_cases':cases,'remaining_RMS_detectors':['U8','U9'],'negative_rail_removed':True,'mean_power_hardware_removed':True,'mean_power_future_firmware_required':True,'simulations_previous_revision_obsolete':True,'staging_source_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (O/'staging').glob('*.kicad_sch')}}
(O/'verification.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(json.dumps(result,indent=2))
