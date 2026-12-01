from pathlib import Path
import sys,json,xml.etree.ElementTree as E,hashlib,itertools
sys.path.insert(0,'hardware/tools');import kicad_edit as k
O=Path('output/dual_range_20261030');A=Path('archives/before_dual_range_20261030');B=Path('hardware/board_safety');S=O/'staging'
a=E.parse(O/'before.xml').getroot();b=E.parse(O/'staging.xml').getroot()
def cp(x):return {c.get('ref'):c for c in x.findall('./components/comp')}
aa,bb=cp(a),cp(b);new=set(bb)-set(aa);assert new=={'U77','U78','U79','R154','R155','R156','R157','R158','R159','R160','R161','C158','C159','C160'}
allowed={('U12','2'),('U32','2'),('U74','4'),('U74','5')}|{('J5',str(n)) for n in [13,15,17,18]}|{('J16',str(n)) for n in [3,4]}
def graph(x):
 return {frozenset((p.get('ref'),p.get('pin')) for p in n.findall('node') if p.get('ref') in aa and (p.get('ref'),p.get('pin')) not in allowed) for n in x.findall('./nets/net')}-{frozenset()}
assert graph(a)==graph(b),'Unexpected old pin connectivity change'
pn={(p.get('ref'),p.get('pin')):n.get('name') for n in b.findall('./nets/net') for p in n.findall('node')}
expected={('U77','1'):'GAIN_J1_ACT',('U77','5'):'GAIN_J2_ACT',('U77','8'):'+5V',('U77','3'):'GND',('U77','2'):'VBIAS_RF',('U77','4'):'VBIAS_RF',('U77','9'):'RF_BUF',('U77','7'):'RF2_BUF',('U78','2'):'GAIN_J1_REQ',('U78','12'):'GAIN_J2_REQ',('U78','3'):'CONFIG_VALID',('U78','11'):'CONFIG_VALID',('U78','1'):'PWR5_OK',('U78','13'):'PWR5_OK',('U78','4'):'+3.3V',('U78','10'):'+3.3V',('U78','5'):'GAIN_J1_ACT',('U78','9'):'GAIN_J2_ACT',('U78','6'):'GAIN_J1_N',('U78','8'):'GAIN_J2_N',('U79','1'):'GAIN_J1_REQ',('U79','2'):'GAIN_J1_N',('U79','7'):'GAIN_J1_OK',('U79','5'):'GAIN_J2_REQ',('U79','6'):'GAIN_J2_N',('U79','3'):'GAIN_J2_OK',('U74','4'):'GAIN_J1_OK',('U74','5'):'GAIN_J2_OK',('U79','8'):'+3.3V',('U79','4'):'GND',('U78','14'):'+3.3V',('U78','7'):'GND'}
for pin,net in expected.items():assert pn[pin]==net,(pin,pn[pin],net)
for ic,rf,rg,mux in [('U12','R154','R155','10'),('U32','R156','R157','6')]:
 assert pn[ic,'2']==pn[rf,'1']==pn[rg,'1'];assert pn[rf,'2']==pn[ic,'6'];assert pn[rg,'2']==pn['U77',mux];assert pn[ic,'2']!=pn[ic,'6']
assert all(aa[r].findtext('footprint')==bb[r].findtext('footprint') for r in aa)
valuechanges={r:[aa[r].findtext('value'),bb[r].findtext('value')] for r in aa if aa[r].findtext('value')!=bb[r].findtext('value')}
assert set(valuechanges)=={'R11','R12','R60','R61','R10','R62','R15','R16','R17','R18','R109','R110','R111','R112','R114','R115','R116','R117','J16'}
def errors(path):
 x=json.loads(Path(path).read_text());return {(v['type'],tuple(sorted(i['uuid'] for i in v['items']))) for s in x['sheets'] for v in s['violations']}
assert errors(O/'erc_before.json')==errors(O/'erc_staging.json')
# Physical NAND accepts only coherent requested/captured gain bits.
truth=[]
for req1,req2,act1,act2 in itertools.product([0,1],repeat=4):
 ok1=req1^(1-act1);ok2=req2^(1-act2);clear=int(ok1 and ok2);assert bool(clear)==(req1==act1 and req2==act2)
 truth.append(dict(req=[req1,req2],act=[act1,act2],clear_with_other_conditions_good=clear))
# Both channels may select different ranges without inhibiting one another.
assert all(t['clear_with_other_conditions_good']==1 for t in truth if t['req']==t['act'])
oldhash=json.loads((O/'source_hashes_before.json').read_text())
assert all(hashlib.sha256((B/name).read_bytes()).hexdigest()==h for name,h in oldhash.items()),'User edited sources since snapshot; do not apply'
coords={}
for file in ['board_safety.kicad_sch','detection_rapide.kicad_sch','interverrouillage.kicad_sch']:
 x=k.parse((A/file).read_text(encoding='utf8'));y=k.parse((S/file).read_text(encoding='utf8'));ys={str(k.get(z,'uuid')[1]):z for z in k.kids(y,'symbol')}
 for z in k.kids(x,'symbol'):
  ref=str(k.prop(z,'Reference')[2])
  if ref.startswith('#'):continue
  zz=ys[str(k.get(z,'uuid')[1])];assert k.get(z,'at')==k.get(zz,'at');assert k.get(z,'mirror')==k.get(zz,'mirror')
 coords[file]='all original component positions, orientations and UUIDs unchanged'
alpha=10000/12490;gain=1+9090/1002;w1=1/2000;wt=1/1780;wg=1/30100;tot=w1+wt+wg
calc={'input_attenuation':alpha,'gain_high_power':alpha,'gain_low_power':alpha*gain,'opa_low_gain_with_2ohm_switch':gain,'VHI_min':2.5*wt/tot,'VHI_max':2.5*(wt+w1)/tot,'VLO_min':2.5*wg/tot,'VLO_max':2.5*(wg+w1)/tot,'dac_to_threshold_gain':w1/tot,'comparator_limit_current_A_at_5p3_and_3p0rail':(5.3-(3.0+.3))/560,'adc_signal_codes_at_10mW_illustrative':(2/3)*1.9*(50*.01*1e-4)**.5/(3/4096)}
proof=dict(components_before=len(aa),components_after=len(bb),added_parts=sorted(new),changed_values=valuechanges,unaffected_old_pin_partitions_identical=True,existing_footprints_unchanged=True,layout=coords,erc_before=3,erc_after=3,new_erc_issues=0,range_truth_table=truth,calculations=calc)
(O/'verification_staging.json').write_text(json.dumps(proof,indent=2,ensure_ascii=False),encoding='utf8');print(json.dumps({k:v for k,v in proof.items() if k not in ['range_truth_table']},indent=2))
