"""Connectivity regression and independent-branch assertions for 29 October."""
from pathlib import Path
import xml.etree.ElementTree as E,json,re,hashlib
ROOT=Path(__file__).resolve().parents[2];O=ROOT/'output/redundancy_20261029'
a=E.parse(ROOT/'archives/before_redundancy_20261029/source_netlist.xml').getroot();b=E.parse(O/'netlist.xml').getroot();m=json.loads((O/'changes.json').read_text());refs=m['duplicates'];nm=m['net_map']
def graph(r):
 ns=[frozenset((x.get('ref'),x.get('pin')) for x in n.findall('node')) for n in r.findall('./nets/net')]
 pn={p:n.get('name') for n in r.findall('./nets/net') for p in [(x.get('ref'),x.get('pin')) for x in n.findall('node')]};return ns,pn
an,ap=graph(a);bn,bp=graph(b);ac={c.get('ref'):c for c in a.findall('./components/comp')};bc={c.get('ref'):c for c in b.findall('./components/comp')}
assert len(ac)==333 and len(bc)==385
allowed={('U59',p) for p in ['2','7','10']}|{('U51','1'),('U51','7')}
keep=set(ap)-allowed
project=lambda nets:{frozenset(n&keep) for n in nets if n&keep}
assert project(an)==project(bn),'Unexpected change to original wiring'
changed_values={'R11','R60','R111','R112','R116','R117'}
for ref,c in ac.items():
 assert ref in bc
 if ref not in changed_values:assert c.findtext('value')==bc[ref].findtext('value'),ref
for ref,new in refs.items():
 if ref not in ac:continue
 for (r,p),net in ap.items():
  if r!=ref or (ref=='U59' and p in ['2','7','10']):continue
  wanted=nm.get(net,net)
  for old,newref in sorted(refs.items(),key=lambda x:-len(x[0])):
   if old in ac:wanted=re.sub(r'(?<![A-Z0-9])'+re.escape(old)+r'(?![0-9])',newref,wanted)
  assert bp.get((new,p))==wanted,(ref,new,p,net,bp.get((new,p)),wanted)
def net(*pins):assert len({bp[x] for x in pins})==1,pins
net(('U72','1'),('U51','1'));net(('U72','2'),('U68','1'));assert bp['U72','4']=='HW_AVG_OK'
net(('U73','1'),('U51','7'));net(('U73','2'),('U68','7'));assert bp['U73','4']=='HW_AVG_RANGE_TRIP'
for u,null,z in [('U59','RMS_NULL_A','ZERO_A'),('U70','RMS_NULL_B','ZERO_B')]:
 assert bp[u,'2']==bp[u,'7']==null and bp[u,'10']==z
net(('U8','11'),('U59','1'),('U59','6'));net(('U67','11'),('U70','1'),('U70','6'))
assert bp['C128','1']!=bp['C151','1'];assert bp['U59','12']!=bp['U70','12'];net(('U60','2'),('U69','2'))
# Independent DAC outputs, shared serial control; no output short.
assert bp['U60','8']!=bp['U69','8']
assert all((ROOT/'hardware/board_safety'/f).exists() for f in ['mesures_rms.kicad_sch','interverrouillage.kicad_sch','detection_rapide.kicad_sch'])
# Complementary threshold networks have equal nominal impedance and mirror ratios.
def resistance(ref):
 s=bc[ref].findtext('value');return float(s[:-1])*1000 if s.endswith('k') else float(s)
for hi,lo in [('R109','R112'),('R110','R111'),('R114','R117'),('R115','R116')]:assert resistance(hi)==resistance(lo)
erc=json.loads((O/'erc.json').read_text());assert sum(len(x['violations']) for x in erc['sheets'])==0
out=dict(component_count=len(bc),added_count=len(bc)-len(ac),original_wiring_preserved_except_documented_pins=True,duplicate_pin_mapping_verified=True,configured_erc_violations=0,independent_detectors=True,independent_filters=True,independent_dacs_shared_bus=True,complementary_rf_networks=True,source_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'hardware/board_safety').glob('*.kicad_sch')},shared_dependencies=['RF_J1 pick-off and input node','power rails and enable','reference HW_REF2V5','SPI bus and chip-select','final blanking logic'])
(O/'verification.json').write_text(json.dumps(out,indent=2),encoding='utf8');print(json.dumps(out,indent=2))
