from pathlib import Path
import sys,copy,re,json,hashlib,collections,xml.etree.ElementTree as E,math
sys.path.insert(0,'hardware/tools');import kicad_edit as k
B=Path('hardware/board_safety');A=Path('archives/before_preroute_cleanup_20261103');O=Path('output/preroute_cleanup_20261103');O.mkdir(exist_ok=True)
a=E.parse('output/preroute_cleanup_20261103/before.xml').getroot();b=E.parse('output/preroute_cleanup_20261103/after.xml').getroot()
def pn(x):return {(p.attrib['ref'],p.attrib['pin']):n.attrib['name'] for n in x.find('nets') for p in n}
pa,pb=pn(a),pn(b);removed={'U5','D2','J8','J3','J17','R104','D61','D62'};raw={('U7','1'),('R138','1'),('C13','1'),('U1','3'),('C6','1'),('U80','3'),('C162','1')};cmp={(u,'8') for u in ['U13','U14','U33']}|{(c,'1') for c in ['C33','C34','C36','C37','C84','C85']};allowed=raw|cmp|{('U74','6')}
changes=[(p,n,pb.get(p)) for p,n in pa.items() if p[0] not in removed and pb.get(p)!=n];assert all(p in allowed for p,_,_ in changes),changes
for pin,name in enumerate(['PWR5_OK','HW_SUPPLY_OK','WD_OK','GAIN_J1_OK','GAIN_J2_OK','OV_OK','CONFIG_OK','CLEAR_N','GND','GND'],1):assert pb['J20',str(pin)]==name
assert pb['U74','6']=='+3.3V'
cs={c.attrib['ref']:c for c in b.find('components')};assert not removed&set(cs)
position_errors=[];i3_checked=[]
for f in A.glob('*.kicad_sch'):
 old=k.parse(f.read_text(encoding='utf8'));cur=k.parse((B/f.name).read_text(encoding='utf8'));m={str(k.get(s,'uuid')[1]):s for s in k.kids(cur,'symbol')}
 for s in k.kids(old,'symbol'):
  ref=str(k.prop(s,'Reference')[2]);u=str(k.get(s,'uuid')[1]);n=m.get(u)
  if n is not None and k.get(n,'at')!=k.get(s,'at'):position_errors.append([f.name,ref])
  if ref in ['U4','D1','J13','R39']:
   assert s==n,ref;i3_checked.append(ref)
assert not position_errors
p0=k.parse((A/'board_safety.kicad_pcb').read_text(encoding='utf8'));p1=k.parse((B/'board_safety.kicad_pcb').read_text(encoding='utf8'));oldfp={str(k.prop(s,'Reference')[2]):s for s in k.kids(p0,'footprint')}
for s in k.kids(p1,'footprint'):
 ref=str(k.prop(s,'Reference')[2])
 if ref in oldfp:assert k.get(s,'at')==k.get(oldfp[ref],'at'),ref
assert k.kids(p0,'segment')==k.kids(p1,'segment')
drc=json.loads((O/'drc.json').read_text());assert not drc['schematic_parity']
sim=[]
for fn in ['regression.json','additional.json']:sim+=json.loads((Path('hardware/simulation/ltspice/preroute_logic_20261103')/fn).read_text())
assert len(sim)==11 and all(x['pass'] for x in sim)
# Operating tolerance envelopes, distinct from initial resistor tolerance.
def uv(t):return [3.234*.991*(1+.487*(1-t)/(1+t))-.0000015*487,3.234*1.009*(1+.487*(1+t)/(1-t))+.0000015*487]
v5min=1.228*(1+30900*.998/(10200*1.002))-.006*(1.24*(1+30900/10200))-.00000005*30900-.131*.25
assert v5min>uv(.0035)[1],(v5min,uv(.0035))
proof=dict(date='2026-11-03',components=len(cs),removed=sorted(removed),diagnostic_header='J20 1x10',pin_net_changes=changes,retained_schematic_positions_unchanged=True,retained_PCB_positions_unchanged=True,I03_symbols_unchanged=i3_checked,PCB_schematic_parity_issues=len(drc['schematic_parity']),PCB_unrouted=len(drc['unconnected_items']),logic_tests_passed=len(sim),logic_test_scope='eFuse stages bypassed; not a power-stage validation',new_power_model_status='Nonconvergent full-card behavioural simulation; no PASS claimed',uv5_initial_with_input_bias=uv(.001),uv5_total_0_35pct_with_input_bias=uv(.0035),rail5_min_at_250mA_total_feedback_0_2pct=v5min,physical_tests_performed=False,ready_for_medical_use=False,native_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in B.iterdir() if p.suffix in ['.kicad_sch','.kicad_pcb']})
(O/'verification.json').write_text(json.dumps(proof,indent=2,ensure_ascii=False),encoding='utf8')
(O/'power_simulation_limitations.json').write_text(json.dumps(dict(status='not validated',reason='Custom eFuse behavioural model does not converge through startup; interrupted runs are not passed tests',supplied_by_manufacturer=False,requires='Manufacturer model or physical startup, overload, overvoltage and power-order tests'),indent=2),encoding='utf8')
print(json.dumps({z:proof[z] for z in ['components','retained_schematic_positions_unchanged','PCB_schematic_parity_issues','logic_tests_passed','uv5_total_0_35pct_with_input_bias','rail5_min_at_250mA_total_feedback_0_2pct']},indent=2))
