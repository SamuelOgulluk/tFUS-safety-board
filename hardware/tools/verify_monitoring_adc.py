"""Check the exported hardware, including preservation of the pre-monitoring circuit."""
import sys,xml.etree.ElementTree as E
from pathlib import Path
before=E.parse(sys.argv[1] if len(sys.argv)>1 else 'tmp/before-adc.xml')
after=E.parse(sys.argv[2] if len(sys.argv)>2 else 'tmp/adc.xml')
old={c.get('ref'):c for c in before.findall('.//components/comp')};new={c.get('ref'):c for c in after.findall('.//components/comp')}
for ref,c in old.items():
 assert ref in new,ref
 for key in ['value','footprint']:assert c.findtext(key)==new[ref].findtext(key),(ref,key)
reserved={('J5','19'),('J5','20'),('J5','27')}
def parts(tree):
 return {frozenset((p.get('ref'),p.get('pin')) for p in n.findall('node') if p.get('ref') in old and (p.get('ref'),p.get('pin')) not in reserved) for n in tree.findall('.//nets/net')}-{frozenset()}
assert parts(before)==parts(after),'Pre-existing circuit connectivity changed'
pin={};members={}
for n in after.findall('.//nets/net'):
 name=n.get('name').rsplit('/',1)[-1];ps={(p.get('ref'),p.get('pin')) for p in n.findall('node')};members[name]=ps
 for p in ps:pin[p]=name
def net(r,p):return pin[(r,str(p))]
def expect(r,p,n):assert net(r,p)==n,(r,p,net(r,p),n)
for p,n in {9:'GND',14:'GND',16:'+3.3V',15:'ADC_REF_3V',10:'ADC_CS_N',11:'SPI2_MOSI',13:'SPI2_SCK'}.items():expect('U28',p,n)
assert net('U28',12)==net('R53',1);expect('R53',2,'SPI2_MISO')
for ch in range(8):
 expect('U28',ch+1,'ADC_CH'+str(ch));expect('R'+str(40+ch),2,'ADC_CH'+str(ch));expect('C'+str(66+ch),1,'ADC_CH'+str(ch));expect('C'+str(66+ch),2,'GND')
assert net('U29',1)==net('U29',2)==net('R40',1);expect('U29',3,'Analog1')
assert net('U29',7)==net('U29',6)==net('R41',1);expect('U29',5,'Analog2')
for ch,n in enumerate(['V_OV_HI','V_OV_LO','V_DET_HI','V_DET_LO'],2):expect('R'+str(40+ch),1,n)
for a,b,c,plus,minus,out,ch,rail in [('R48','R49','U29',10,9,8,6,'+5V'),('R50','R51','U29',12,13,14,7,'+3.3V')]:
 expect(a,1,rail);expect(b,2,'GND');assert net(a,2)==net(b,1)==net(c,plus);assert net(c,out)==net(c,minus)==net('R'+str(40+ch),1)
 assert new[a].findtext('value')==new[b].findtext('value')=='10k'
for r,p,n in [('U29',4,'+3.3V'),('U29',11,'GND'),('U30',1,'+3.3V'),('U30',2,'ADC_REF_3V'),('U30',3,'GND'),('U31',5,'+3.3V'),('U31',2,'GND'),('J5',19,'GATE_OUT_MON'),('J5',20,'GATE_IN_MON'),('J5',27,'ADC_CS_N'),('R54',1,'TXgateIn'),('R55',1,'TXgateOut')]:expect(r,p,n)
for p,ri,out,ro,n in [(1,'R54',6,'R56','GATE_IN_MON'),(3,'R55',4,'R57','GATE_OUT_MON')]:
 assert net('U31',p)==net(ri,2);assert net('U31',out)==net(ro,1);expect(ro,2,n)
for n,rails in [('ADC_REF_3V',['+3.3V','+5V','VREF_2V5','GND']),('GATE_IN_MON',['TXgateIn','TXgateOut']),('GATE_OUT_MON',['TXgateIn','TXgateOut'])]:
 for other in rails:assert members[n].isdisjoint(members[other]),(n,other)
# Every assigned package must exist in the installed KiCad footprint libraries.
fp_root=Path('C:/Program Files/KiCad/10.0/share/kicad/footprints')
for ref in new.keys()-old.keys():
 fp=new[ref].findtext('footprint');assert fp,(ref,'missing footprint');lib,name=fp.split(':');assert (fp_root/(lib+'.pretty')/(name+'.kicad_mod')).exists(),(ref,fp)
print(f'PASS: {len(old)} previous components preserved; {len(new)-len(old)} added; eight ADC channels, shared SPI and gate return paths verified.')
print('Limits: no hardware acquisition, analog accuracy, pulse fidelity or timing validation.')
