"""Verify exported KiCad connectivity and static/latched digital logic, not analog timing."""
from pathlib import Path
import xml.etree.ElementTree as E
import itertools,json,sys

path=Path(sys.argv[1] if len(sys.argv)>1 else 'tmp/j2_after.xml')
r=E.parse(path).getroot();nets={};members={};values={c.get('ref'):c.findtext('value') for c in r.findall('./components/comp')}
for n in r.findall('./nets/net'):
 # Internal logic labels are now local to their sheet; normalize KiCad's path prefix.
 name=n.get('name').rsplit('/',1)[-1]
 ps={(p.get('ref'),p.get('pin')) for p in n.findall('node')};members[name]=ps
 for p in ps:nets[p]=name
def net(ref,pin):return nets[(ref,str(pin))]
def expect(ref,pin,name):assert net(ref,pin)==name,(ref,pin,net(ref,pin),name)
j5={1:'GND',2:'Analog1',3:'GND',4:'Analog2',5:'WD',6:'Out',7:'Reset',8:'CONFIG_VALID',9:'TX',10:'RX',11:'+5V',12:'GND',13:'V_OV_HI',14:'GND',15:'V_OV_LO',16:'GND',17:'V_DET_HI',18:'V_DET_LO',21:'SPI2_SCK',22:'SPI2_MISO',23:'SPI2_MOSI',24:'DAC_CS_N',25:'RF_EVENTS',26:'RF_PRESENT',28:'DAC_LDAC_N',29:'OV_TRIP',30:'ARMED',32:'GND'}
for p,n in j5.items():expect('J5',p,n)
expected={'U17':{1:'VREF_2V5',6:'GND',7:'+5V',8:'+3.3V',9:'GND',10:'+3.3V',11:'DAC_LDAC_N',12:'DAC_CS_N',13:'SPI2_SCK',14:'SPI2_MOSI',15:'SPI2_MISO',16:'+3.3V',17:'GND'},'U12':{2:'RF_BUF',3:'RF_SENSE_BIASED',4:'GND',6:'RF_BUF',7:'+5V'},'U13':{1:'RF_CMP',2:'V_OV_HI',3:'V_OV_LO',4:'RF_CMP',5:'GND',8:'+3.3V'},'U14':{1:'RF_CMP',2:'V_DET_HI',3:'V_DET_LO',4:'RF_CMP',5:'GND',8:'+3.3V'},'R12':{2:'VBIAS_RF'},'R13':{1:'VBIAS_RF',2:'VREF_2V5'},'R14':{1:'GND',2:'VBIAS_RF'},'C41':{1:'VBIAS_RF',2:'GND'},'C42':{1:'VBIAS_RF',2:'GND'},'R6':{2:'GND'},'R7':{2:'GND'},'C19':{1:'GND'},'C21':{1:'GND'},'U20':{1:'GND',2:'RF_EVENTS',3:'HEALTH_OK',4:'GND',5:'RF_PRESENT',6:'PRES_CEXT',7:'PRES_RCEXT',8:'+3.3V'},'U25':{1:'Reset',2:'GND',3:'+3.3V',4:'ARMED',5:'+3.3V',6:'CLEAR_N'},'U27':{1:'TXgateIn',2:'Blanking',3:'GND',4:'TOMCO_GATE_DRV',5:'+5V'},'Q1':{1:'SSR_GATE',2:'GND',3:'SSR_RETURN'},'U4':{'A1':'+5V','A2':'SSR_RETURN',11:'TOMCO_AUX5',14:'TOMCO_SHUTDOWN_N'},'U5':{'A1':'+5V','A2':'SSR_RETURN',11:'StatusIn',14:'StatusOut'},'J13':{1:'TOMCO_AUX5',2:'TOMCO_SHUTDOWN_N',3:'TOMCO_GND'},'R39':{1:'TOMCO_SHUTDOWN_N',2:'TOMCO_GND'}}
expected['U2']={1:'WD_OK',2:'GND',3:'+3.3V',4:'WD',5:'+3.3V'}
expected['R3']={1:'WD',2:'GND'}
assert values['U2']=='ADM8316WAY27ARJZR7'
for ref,ps in expected.items():
 for p,n in ps.items():expect(ref,p,n)
assert net('R35',1)=='TOMCO_GATE_DRV' and net('R35',2)=='TXgateOut'
assert net('U17',2)==net('R15',1) and net('R15',2)=='V_OV_HI'
assert net('U17',3)==net('R16',1) and net('R16',2)=='V_OV_LO'
assert net('U17',4)==net('R17',1) and net('R17',2)=='V_DET_HI'
assert net('U17',5)==net('R18',1) and net('R18',2)=='V_DET_LO'
for n in ['V_OV_HI','V_OV_LO','V_DET_HI','V_DET_LO','VBIAS_RF','VREF_2V5']:
 assert n in members and not any(p in members[n] for p in members['GND'])
assert 'U6' not in values

# Evaluate the actual gate pins from the exported netlist, not only a parallel equation.
gates=[]
for ref in ['U3','U21','U22','U23','U24','U26','U27','U37']:
 value=values[ref]
 if '1G11' in value:ins=[1,3,6];out=4;op=all
 elif '1G04' in value:ins=[2];out=4;op=lambda xs:not xs[0]
 elif '1G08' in value:ins=[1,2];out=4;op=all
 else:raise AssertionError((ref,value))
 gates.append(([net(ref,p) for p in ins],net(ref,out),op))
def comb(inputs,q):
 d={'GND':False,'+3.3V':True,'+5V':True,'ARMED':q,**inputs}
 for _ in range(8):
  for ins,out,op in gates:
   if all(i in d for i in ins):d[out]=bool(op([d[i] for i in ins]))
 return d
def step(inputs,q,oldclk):
 d=comb(inputs,q);clk=inputs['Reset']
 if not d['CLEAR_N']:q=False
 elif clk and not oldclk:q=True
 return q,clk,comb(inputs,q)
names=['PWR5_OK','REF_OK','WD_OK','OV_TRIP','CONFIG_VALID','DAC_CS_N','DAC_LDAC_N','DAC2_CS_N','Out','TXgateIn']
checks=0
for bits in itertools.product([False,True],repeat=len(names)):
 d=dict(zip(names,bits));d['Reset']=False
 q,clk,_=step(d,False,False);d['Reset']=True;q,clk,o=step(d,q,clk)
 valid=d['PWR5_OK'] and d['REF_OK'] and d['WD_OK'] and not d['OV_TRIP'] and d['CONFIG_VALID'] and d['DAC_CS_N'] and d['DAC_LDAC_N'] and d['DAC2_CS_N']
 assert q==valid,(d,q)
 assert o['TOMCO_GATE_DRV']==bool(valid and d['Out'] and d['TXgateIn'])
 checks+=1
# Every fault clears an armed latch; return to healthy cannot rearm while ARM is held.
healthy={n:True for n in names};healthy['OV_TRIP']=False;healthy['Reset']=False
q,clk,_=step(healthy,False,False);healthy['Reset']=True;q,clk,_=step(healthy,q,clk);assert q
for field in names[:8]:
 bad=dict(healthy);bad[field]=not healthy[field]
 fq,fc,fo=step(bad,q,clk);assert not fq and not fo['TOMCO_GATE_DRV']
 fq,fc,fo=step(healthy,fq,fc);assert not fq and not fo['TOMCO_GATE_DRV']
 checks+=1
print(f'PASS: {sum(map(len,expected.values()))+len(j5)} pin/net assignments; {checks} digital scenarios.')
print('Limits: no analog, timing, RF, power-loss transient or physical amplifier validation.')
