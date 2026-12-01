"""Netlist regression and bounded static calculations. Never opens the PCB."""
from pathlib import Path
import json, csv, math, hashlib, itertools, xml.etree.ElementTree as E
import numpy as np

old=E.parse('tmp/revue_schema_20261026.xml').getroot()
new=E.parse('tmp/corrections_20261026.xml').getroot()
def nets(root):
 return [frozenset((p.get('ref'),p.get('pin')) for p in n.findall('node')) for n in root.findall('./nets/net')]
on,nn=nets(old),nets(new)
oc={c.get('ref'):c for c in old.findall('./components/comp')}
nc={c.get('ref'):c for c in new.findall('./components/comp')}
assert set(oc)<=set(nc)
changed_all={'U7','U59','R128','R129'}
changed_pins={('U53','11'),('U53','10'),('U8','4'),('U9','4'),('U51','2'),('U51','5'),('C127','1'),('C128','1')}
preserved={p for n in on for p in n if p[0] not in changed_all and p not in changed_pins}
project=lambda ns:{frozenset(n&preserved) for n in ns if n&preserved}
assert project(on)==project(nn),('Unexpected rewiring',project(on)-project(nn),project(nn)-project(on))
pn={p:n for n in nn for p in n}
def connected(*pins):assert all(p in pn[pins[0]] for p in pins),pins
for p in [1,6]:connected(('U59',str(p)),('U8','11'))
connected(('U59','12'),('U59','11'))
connected(('U59','10'),('U59','2'),('U59','3'),('U59','4'),('U59','5'),('U59','7'))
connected(('U59','14'),('U62','9'),('U62','10'))
connected(('U59','8'),('U62','4'),('U61','4'))
connected(('U61','8'),('U59','14'))
connected(('U63','1'),('U64','6'),('U65','1'),('U65','6'),('U18','3'),('SW1','1'))
connected(('U18','1'),('U53','11'),('R21','2'))
connected(('U53','10'),('U66','2'))
connected(('U66','4'),('U8','4'),('U9','4'))
connected(('R21','1'),('U51','8'))
connected(('U51','7'),('U47','10'))
connected(('U51','1'),('U54','4'))
connected(('D3','3'),('U51','2'))
connected(('D3','1'),('U51','4'));connected(('D3','2'),('U51','8'))
assert pn[('U59','8')]!=pn[('U59','14')]!=pn[('U59','2')]
erc=json.loads(Path('tmp/corrections_20261026_erc.json').read_text(encoding='utf8'))
assert sum(len(s['violations']) for s in erc['sheets'])==0

def val(ref):
 v=nc[ref].findtext('value').split()[0]
 return float(v[:-1])*{'k':1e3,'M':1e6}[v[-1]] if v[-1] in 'kM' else float(v)
assert val('R40')==val('R41')==100
assert nc['U59'].findtext('value')=='AD734BNZ'
assert nc['U51'].findtext('value')=='TLV9032DR'
assert nc['U7'].findtext('value')=='TPS7A2601DRVR'
# Check the real net topology of the RC and of the post-filter pedestal.
rc=next(r for r,c in nc.items() if c.findtext('value')=='1M' and (r,'1') in pn[('U59','12')])
connected((rc,'2'),('C128','1'),('U61','5'))
assert ('U61','7') not in pn[('C128','1')]
rg=next(r for r,c in nc.items() if r.startswith('R') and (r,'2') in pn[('U61','6')] and (r,'1') in pn[('U61','1')])
rf=next(r for r,c in nc.items() if r.startswith('R') and (r,'1') in pn[('U61','6')] and (r,'2') in pn[('U61','7')])
gain=1+val(rf)/val(rg);bias=2.5*val('R129')/val('R128')*val(rf)/val(rg)
assert math.isclose(gain,1.1) and math.isclose(bias,.25)

# R tolerance envelope +/-0.2% includes initial +/-0.1% and a deliberately
# allocated 0.1% for thermal/drift effects; selected BOM parts must meet this.
tol=.002
reg=[1.24*e*(1+30300*a/(10000*b)) for e,a,b in itertools.product([.99,1.01],[1-tol,1+tol],[1-tol,1+tol])]
def window(rt,threshold,release_sign):
 trip=[];release=[]
 for t,b,e,i in itertools.product([rt*(1-tol),rt*(1+tol)],[1000*(1-tol),1000*(1+tol)],[.991,1.009],[0,1.5e-6]):
  trip.append(threshold*e*(1+t/b)+i*t)
  for hyst in [.003,.008]:release.append((threshold*e+release_sign*threshold*hyst)*(1+t/b)+i*t)
 return {'trip_V':[min(trip),max(trip)],'release_V':[min(release),max(release)]}
uv=window(493,3.3*.98,1);ov=window(536,3.3*1.02,-1)
assert uv['trip_V'][0]>4.75 and ov['trip_V'][1]<5.25
assert uv['release_V'][1]<min(reg) and ov['release_V'][0]>max(reg)
# Independent input rail window: TPS3700 VIT- is 387..400mV, NOT +/-1% of 394.5mV.
rawuv=[v*(1+237000*a/(10000*b))+i*237000*a for v,a,b,i in itertools.product([.387,.4],[1-tol,1+tol],[1-tol,1+tol],[-25e-9,25e-9])]
rawov=[v*(1+352000*a/(10000*b))+i*352000*a for v,a,b,i in itertools.product([.396,.404],[1-tol,1+tol],[1-tol,1+tol],[-15e-9,15e-9])]
assert min(rawuv)>8 and max(rawov)<16.5
# U51B uses the same reference on both input networks; preserve correlation.
neg=[]
for ref,at,ab,ap,an,vos in itertools.product([2.5*.985,2.5*1.015],[1-tol,1+tol],[1-tol,1+tol],[1-tol,1+tol],[1-tol,1+tol],[-.002,.002]):
 limit=ref*(10000*ab)/(21500*at+10000*ab)
 neg.append((ref-limit-vos)*(60400*an)/(10000*ap)-limit-vos)
assert min(neg)>8
tau=[val(rc)*a*10e-6*b for a,b in itertools.product([1-tol,1+tol],[.95,1.05])]
g=1/val('R133')+1/val('R134')+1/val('R135')
threshold=lambda dac:((dac/val('R133'))+(2.5/val('R134')))/g
# Recompute the illustrative SAR charge-settling model analytically by eigendecomposition.
def sar(r,t):
 c=1.007e-9;cs=20e-12;sw=1000.
 a=np.array([[-(1/r+1/sw)/c,1/(sw*c)],[1/(sw*cs),-1/(sw*cs)]])
 ev,q=np.linalg.eig(a);v=q@np.diag(np.exp(ev*t))@np.linalg.inv(q)@np.array([0.,-3.])
 return abs(float(v[1]))
calcs={
 'component_count':len(nc),'preserved_partition_check':'PASS','erc_violations':0,
 'new_references':sorted(set(nc)-set(oc)),
 'reg5_nominal_V':1.24*(1+30300/10000),'reg5_envelope_V':[min(reg),max(reg)],
 'uv5':uv,'ov5':ov,'raw12_UV_V':[min(rawuv),max(rawuv)],'raw12_OV_V':[min(rawov),max(rawov)],
 'negative_rail_loss_magnitude_V':[min(neg),max(neg)],
 'mean':{'RC_R':rc,'feedback_R':rf,'bias_R':rg,'nominal_tau_s':10.,'RC_tolerance_tau_s':[min(tau),max(tau)],
 'formula':'Vmon = 0.25 V + 0.11/V * LPF_tau=10s(VRMS_J1_RAW^2)',
 'pedestal_added_after_RC':True,'threshold_nominal_V':[threshold(0),threshold(2.5)],'threshold_at_DAC_3V3_V':threshold(3.3),
 'constant_input_response_10s':1-math.exp(-1),'tolerance_excludes':'capacitor leakage, op-amp bias, squarer error and dynamics; no calibrated watts yet'},
 'sar_illustration':{'old_1k_at_656250Hz_error_V':sar(1000,1.5/656250),'new_100ohm_at_1MHz_error_V':sar(100,1.5/1e6),
 'assumptions':'ideal driver; C=1nF+7pF, Csample=20pF, Rsw=1k, initial 3V sample mismatch; not a buffer stability or ADC accuracy guarantee'},
 'sources':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('hardware/board_safety').glob('*.kicad_sch') if p.name!='support_nucleo.kicad_sch'}
}
Path('documentation/corrections_20261026_calculs.json').write_text(json.dumps(calcs,indent=2,ensure_ascii=False),encoding='utf8')
# Current procurement input, including all physical references and no orphan sheet.
with Path('documentation/bom_schematic_live.csv').open('w',newline='',encoding='utf8') as f:
 w=csv.DictWriter(f,fieldnames=['Reference','Value','Footprint','Tolerance','Role','Sheet']);w.writeheader()
 for ref,c in sorted(nc.items(),key=lambda z:(z[0].rstrip('0123456789'),int(''.join(filter(str.isdigit,z[0])) or 0))):
  props={p.get('name'):p.get('value') for p in c.findall('property')}
  w.writerow(dict(Reference=ref,Value=c.findtext('value'),Footprint=c.findtext('footprint') or '',Tolerance=props.get('Tolerance',''),Role=props.get('Role',''),Sheet=props['Sheetfile']))
print(json.dumps(calcs,indent=2,ensure_ascii=False))
