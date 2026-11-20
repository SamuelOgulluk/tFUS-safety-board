"""Verify exported connectivity, preservation and actual J2-to-latch logic.

No analog, transient, pulse-width or RF qualification is performed.
"""
from pathlib import Path
import xml.etree.ElementTree as E
import itertools, json, sys

before=E.parse('tmp/j2_before.xml');after=E.parse('tmp/j2_after.xml')
def components(r):return {c.get('ref'):c for c in r.findall('./components/comp')}
old=components(before);new=components(after)
for ref,c in old.items():
    assert ref in new,ref
    for field in ['value','footprint']:assert c.findtext(field)==new[ref].findtext(field),(ref,field)
# Only two existing gate pins change bus: J1 trip output and CS qualification.
exceptions={('U15','4'),('U23','3')}
def partition(r):
    return {frozenset((p.get('ref'),p.get('pin')) for p in n.findall('node')
        if p.get('ref') in old and (p.get('ref'),p.get('pin')) not in exceptions)
        for n in r.findall('./nets/net')}-{frozenset()}
assert partition(before)==partition(after),'Unexpected pre-existing connectivity change'
pin={}
for n in after.findall('./nets/net'):
    for p in n.findall('node'):pin[p.get('ref'),p.get('pin')]=n.get('name').rsplit('/',1)[-1]
def net(r,p):return pin[r,str(p)]
expected={
 'C81':{1:'RF_J2'},'R60':{2:'RF2_SENSE_BIASED'},
 'R61':{1:'RF2_SENSE_BIASED',2:'VBIAS_RF'},'R62':{1:'RF2_BUF',2:'RF2_CMP'},
 'U32':{2:'RF2_BUF',3:'RF2_SENSE_BIASED',4:'GND',6:'RF2_BUF',7:'+5V'},
 'U33':{1:'RF2_CMP',2:'V_OV2_HI',3:'V_OV2_LO',4:'RF2_CMP',5:'GND',6:'OV2_NEG',7:'OV2_POS',8:'+3.3V'},
 'U34':{1:'OV2_POS',2:'OV2_NEG',3:'GND',4:'OV2_TRIP',5:'+3.3V'},
 'U35':{1:'OV1_TRIP',2:'OV2_TRIP',3:'GND',4:'OV_TRIP',5:'+3.3V'},
 'U36':{1:'+5V',2:'VREF_2V5',5:'DAC2_CS_N',6:'SPI2_SCK',7:'SPI2_MOSI',8:'GND'},
 'U37':{1:'DAC_CS_N',2:'DAC2_CS_N',3:'GND',4:'DAC_ALL_CS_N',5:'+3.3V'},
 'R63':{2:'V_OV2_HI'},'R64':{2:'V_OV2_LO'},
 'R65':{1:'DAC2_CS_N',2:'+3.3V'},'R66':{1:'V_OV2_HI',2:'V_OV2_HI_ADC'},'R67':{1:'V_OV2_LO',2:'V_OV2_LO_ADC'},
 'C91':{1:'V_OV2_HI',2:'GND'},'C92':{1:'V_OV2_LO',2:'GND'},
 'C93':{1:'V_OV2_HI_ADC',2:'GND'},'C94':{1:'V_OV2_LO_ADC',2:'GND'},
 'J16':{1:'DAC2_CS_N',2:'GND',3:'V_OV2_HI_ADC',4:'V_OV2_LO_ADC',5:'OV2_TRIP',6:'GND'},
 'U15':{4:'OV1_TRIP'},'U21':{2:'OV_TRIP'},'U23':{3:'DAC_ALL_CS_N'},'J5':{29:'OV_TRIP'},
}
for ref,pins in expected.items():
    for p,n in pins.items():assert net(ref,p)==n,(ref,p,net(ref,p),n)
assert net('U36',4)==net('R63',1) and net('U36',3)==net('R64',1)
assert net('C81',2)==net('R60',1)
for ref,rail in [('C82','+5V'),('C83','+5V'),('C84','+3.3V'),('C85','+3.3V'),('C86','+3.3V'),('C87','+3.3V'),('C88','+5V'),('C89','+5V'),('C90','VREF_2V5'),('C95','+3.3V')]:
    assert net(ref,1)==rail and net(ref,2)=='GND',ref
fps=Path('C:/Program Files/KiCad/10.0/share/kicad/footprints')
for ref in new.keys()-old.keys():
    lib,name=new[ref].findtext('footprint').split(':')
    assert (fps/(lib+'.pretty')/(name+'.kicad_mod')).exists(),ref
# Drive the comparator outputs and evaluate the gates from the actual netlist.
gates=[]
for ref in ['U3','U15','U21','U22','U23','U24','U26','U27','U34','U35','U37']:
    value=new[ref].findtext('value')
    if '1G11' in value:ins=[1,3,6];out=4;op=all
    elif '1G04' in value:ins=[2];out=4;op=lambda xs:not xs[0]
    elif '1G08' in value:ins=[1,2];out=4;op=all
    elif '1G32' in value:ins=[1,2];out=4;op=any
    else:raise AssertionError(value)
    gates.append(([net(ref,p) for p in ins],net(ref,out),op))
def comb(inputs,q):
    d={'GND':False,'+3.3V':True,'+5V':True,'ARMED':q,**inputs}
    for _ in range(12):
        for ins,out,op in gates:
            if all(n in d for n in ins):d[out]=bool(op([d[n] for n in ins]))
    return d
names=['PWR5_OK','REF_OK','WD_OK','CONFIG_VALID','DAC_CS_N','DAC2_CS_N','DAC_LDAC_N','Out','TXgateIn',net('U13',7),net('U13',6),'OV2_POS','OV2_NEG']
cases=0
for bits in itertools.product([False,True],repeat=len(names)):
    d=dict(zip(names,bits));o=comb(d,True)
    allowed=all(bits[:7]) and not any(bits[9:])
    assert o['CLEAR_N']==allowed,(d,o)
    assert comb(d,allowed)['TOMCO_GATE_DRV']==bool(allowed and d['Out'] and d['TXgateIn'])
    cases+=1
# A pulse in either polarity on either port clears the latch; recovery alone
# must not create a new ARM edge. The real latch is asynchronous clear, D=1.
assert net('U25',6)=='CLEAR_N' and net('U25',1)=='Reset' and net('U25',5)=='+3.3V'
healthy={n:True for n in names[:9]};healthy.update({n:False for n in names[9:]})
for fault in names[9:]+['DAC_CS_N','DAC2_CS_N']:
    bad={**healthy,fault:not healthy[fault]};assert not comb(bad,True)['CLEAR_N']
    q=False # asynchronous clear asserted by the netlist output
    assert comb(healthy,q)['CLEAR_N'] and not comb(healthy,q)['TOMCO_GATE_DRV']
def violations(path):
    r=json.loads(Path(path).read_text())
    return {(s['uuid_path'],v['type'],v['severity'],tuple(i['uuid'] for i in v['items'])) for s in r['sheets'] for v in s['violations']}
assert violations('tmp/j2_after_erc.json')==violations('tmp/j2_before_erc.json'),'New ERC violation'
sys.path.insert(0,str(Path(__file__).parent))
import log_monitoring as logger
line=json.dumps({'seq':0,'start_us':0,'sample_us':[0]*8,'raw':[0]*8,'gpio_flags':128})
# Logger's public decoder must accept and preserve the added diagnostic flag.
row=logger.decode(line,3.0)
assert row['ov2_trip']==1 and row['ov_trip']==0
print(f'PASS: {len(old)} existing components preserved; {len(new)-len(old)} added; {cases} actual-netlist logic combinations; no added ERC violations; J2 logger flag decoded.')
print('Limits: no analog/timing/RF bench qualification, PCB update or STM32 target build.')
