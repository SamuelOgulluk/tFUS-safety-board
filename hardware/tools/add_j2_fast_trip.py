"""One-shot addition of J2 fast amplitude protection to the saved live schematic.

Run from the project root. The snapshot is never overwritten.
"""
from pathlib import Path
import copy, shutil, json, uuid
import kicad_edit as k

base=k.BASE
snapshot=Path('tmp/before_j2_fast_trip_20261023')
assert not snapshot.exists(), 'Already applied: inspect the snapshot before rerunning'
snapshot.mkdir()
for p in base.glob('*.kicad_*'):
    if p.is_file(): shutil.copy2(p,snapshot/p.name)
root=k.parse((base/'board_safety.kicad_sch').read_text(encoding='utf8'))
rid=str(k.get(root,'uuid')[1]); sid=str(uuid.uuid4())
page=k.newroot('A3')
sch=k.Sch(page,'/'+rid+'/'+sid,'protection_j2.kicad_sch')
old=k.parse((base/'detection_rapide.kicad_sch').read_text(encoding='utf8'))
for lib in k.kids(k.get(old,'lib_symbols'),'symbol'):
    if str(lib[1]) in ['RF_Verified:TLV3502AIDR','Amplifier_Operational:OPA810xD','74xGxx:74LVC1G32']:
        sch.libs.append(copy.deepcopy(lib))

sch.text('J2 FAST REFLECTED AMPLITUDE LIMIT - HARDWARE TRIP',15.24,15.24,1.8)
sch.text('J2 must receive the calibrated reverse sample. J1 remains the forward sample.',15.24,22.86,1)
sch.text('RF path: sampled carrier -> bias/buffer -> upper/lower comparators -> latched stop.',15.24,29.21,1)
sch.passive('C','100nF',30.48,60.96,'RF_J2','J2_AC','AC coupling, >=25 V',horizontal=True,tol='10% X7R 25V') # C81
sch.passive('R','2.2k',66.04,60.96,'J2_AC','RF2_SENSE_BIASED','Input attenuation',horizontal=True,tol='0.1% 25ppm/C') # R60
sch.passive('R','2.2k',96.52,88.9,'RF2_SENSE_BIASED','VBIAS_RF','Shared 1.25 V bias',tol='0.1% 25ppm/C') # R61
u=sch.ic('Amplifier_Operational:OPA810xD','OPA810ID',134.62,60.96,'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm',role='J2 fast input buffer') # U32
for p,n,d in [(2,'RF2_BUF','left'),(3,'RF2_SENSE_BIASED','left'),(4,'GND','down'),(6,'RF2_BUF','right'),(7,'+5V','up')]:sch.net(u,p,n,d)
for p in [1,5,8]:sch.nc(u,p)
sch.dec(119.38,96.52,'+5V','U32') # C82
sch.passive('C','1uF',147.32,96.52,'+5V','GND','U32 local reservoir',tol='10% X7R') # C83
sch.passive('R','47',175.26,60.96,'RF2_BUF','RF2_CMP','Buffer capacitive-load isolation',horizontal=True,tol='1%') # R62
u=sch.ic('RF_Verified:TLV3502AIDR','TLV3502AIDR',226.06,60.96,'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm',role='J2 upper and lower amplitude comparators') # U33
for p,n,d in [(1,'RF2_CMP','left'),(2,'V_OV2_HI','left'),(3,'V_OV2_LO','left'),(4,'RF2_CMP','left'),(5,'GND','down'),(6,'OV2_NEG','right'),(7,'OV2_POS','right'),(8,'+3.3V','up')]:sch.net(u,p,n,d)
sch.dec(208.28,96.52,'+3.3V','U33') # C84
sch.passive('C','1uF',236.22,96.52,'+3.3V','GND','U33 local reservoir',tol='10% X7R') # C85
def gate(lib,value,x,y,a,b,out,role):
    u=sch.ic(lib,value,x,y,'Package_TO_SOT_SMD:SOT-23-5',role)
    for p,n,d in [(1,a,'left'),(2,b,'left'),(3,'GND','down'),(4,out,'right'),(5,'+3.3V','up')]:sch.net(u,p,n,d)
    return u
gate('74xGxx:74LVC1G32','SN74LVC1G32DBVR',299.72,60.96,'OV2_POS','OV2_NEG','OV2_TRIP','J2 comparator OR') # U34
gate('74xGxx:74LVC1G32','SN74LVC1G32DBVR',368.3,60.96,'OV1_TRIP','OV2_TRIP','OV_TRIP','Combined J1/J2 trip to existing asynchronous latch') # U35
sch.dec(294.64,96.52,'+3.3V','U34') # C86
sch.dec(363.22,96.52,'+3.3V','U35') # C87
sch.text('OV_TRIP clears ARMED asynchronously; a new ARM edge is required.',15.24,116.84,1)
sch.text('No RF-presence detector on J2. This is an absolute amplitude limit, not a reflected/forward ratio.',15.24,123.19,1)

sch.text('TWO PROGRAMMABLE THRESHOLDS / SHARED 2.5 V REFERENCE',15.24,139.7,1.4)
u=sch.ic('Analog_DAC:DAC8552','DAC8552IDGKR',66.04,177.8,'Package_SO:VSSOP-8_3x3mm_P0.65mm',role='J2 two-channel 16-bit threshold DAC, external reference') # U36
for p,n,d in [(1,'+5V','up'),(2,'VREF_2V5','up'),(3,'OV2_DAC_LO','right'),(4,'OV2_DAC_HI','right'),(8,'GND','down'),(7,'SPI2_MOSI','left'),(6,'SPI2_SCK','left'),(5,'DAC2_CS_N','left')]:sch.net(u,p,n,d)
# REF is a signal input driven by U17's bidirectional reference pin in internal
# reference mode. Model it as an input rather than claiming a second power source.
daclib=next(l for l in k.kids(sch.libs,'symbol') if l[1]=='Analog_DAC:DAC8552')
for sub in k.kids(daclib,'symbol'):
    for pin in k.kids(sub,'pin'):
        if k.get(pin,'number')[1]=='2':pin[1]='input'
sch.dec(25.4,215.9,'+5V','U36') # C88
sch.passive('C','1uF',50.8,215.9,'+5V','GND','U36 local reservoir',tol='10% X7R') # C89
sch.passive('C','100nF',76.2,215.9,'VREF_2V5','GND','U36 reference bypass',tol='10% X7R') # C90
sch.passive('R','100',124.46,157.48,'OV2_DAC_HI','V_OV2_HI','Upper threshold output isolation',horizontal=True,tol='1%') # R63
sch.passive('R','100',124.46,185.42,'OV2_DAC_LO','V_OV2_LO','Lower threshold output isolation',horizontal=True,tol='1%') # R64
sch.passive('R','10k',203.2,177.8,'DAC2_CS_N','+3.3V','DAC2 CS inactive at reset',tol='1%') # R65
sch.passive('C','1nF',160.02,157.48,'V_OV2_HI','GND','Upper threshold filter',tol='5% C0G') # C91
sch.passive('C','1nF',160.02,185.42,'V_OV2_LO','GND','Lower threshold filter',tol='5% C0G') # C92
sch.passive('R','1k',35.56,251.46,'V_OV2_HI','V_OV2_HI_ADC','STM32 PC4 readback isolation',horizontal=True,tol='1%') # R66
sch.passive('R','1k',104.14,251.46,'V_OV2_LO','V_OV2_LO_ADC','STM32 PC5 readback isolation',horizontal=True,tol='1%') # R67
sch.passive('C','1nF',63.5,271.78,'V_OV2_HI_ADC','GND','ADC readback filter',tol='5% C0G') # C93
sch.passive('C','1nF',132.08,271.78,'V_OV2_LO_ADC','GND','ADC readback filter',tol='5% C0G') # C94
gate('74xGxx:74LVC1G08','SN74LVC1G08DBVR',281.94,177.8,'DAC_CS_N','DAC2_CS_N','DAC_ALL_CS_N','Both threshold DACs must be idle for CONFIG_OK') # U37
sch.dec(281.94,215.9,'+3.3V','U37') # C95
sch.text('Both DAC chip selects feed CONFIG_OK. Selecting either DAC disarms.',238.76,137.16,1)
sch.text('DAC8552: 24-bit frames, falling-edge data; all SPI2 users share one lock.',238.76,143.51,1)
sch.text('CONFIG_VALID stays low until all six thresholds are programmed and read back.',238.76,149.86,1)
sch.text('V_OV2_LO < VBIAS_RF < V_OV2_HI; values in watts require calibration.',238.76,156.21,1)
u=sch.add('Connector_Generic:Conn_01x06','J16','STM32_J2_LIMIT',203.2,248.92,'Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical',role='Additional STM32 harness, see pin notes')
for p,n in [(1,'DAC2_CS_N'),(2,'GND'),(3,'V_OV2_HI_ADC'),(4,'V_OV2_LO_ADC'),(5,'OV2_TRIP'),(6,'GND')]:sch.net(u,p,n,'left')
sch.text('J16 -> NUCLEO-F401RE (extra harness)',238.76,233.68,1.2)
sch.text('1: PB2 / CN10-22 (DAC2_CS_N)     2,6: GND',238.76,240.03,1)
sch.text('3: PC4 / CN10-34 / ADC1_IN14 (upper readback)',238.76,246.38,1)
sch.text('4: PC5 / CN10-6 / ADC1_IN15 (lower readback)',238.76,252.73,1)
sch.text('5: PB1 / CN10-24 (J2 trip diagnostic)',238.76,259.08,1)
for name,x,y in [('V_OV2_HI',20.32,96.52),('V_OV2_LO',50.8,96.52),('RF2_CMP',175.26,96.52),('OV2_TRIP',330.2,96.52)]:sch.tp(name,x,y)

# U15 now supplies only the J1 contribution; U35 drives the original OV_TRIP bus.
assert sum(n[1]=='OV_TRIP' for n in k.kids(old,'global_label'))==1
for n in k.kids(old,'global_label'):
    if n[1]=='OV_TRIP':n[1]=k.Q('OV1_TRIP')
hw=k.parse((base/'interverrouillage.kicad_sch').read_text(encoding='utf8'))
assert sum(n[1]=='DAC_CS_N' for n in k.kids(hw,'global_label'))==1
for n in k.kids(hw,'global_label'):
    if n[1]=='DAC_CS_N':n[1]=k.Q('DAC_ALL_CS_N')
sheet=['sheet',k.at(175.26,162.56)[:3],['size','96.52','12.7'],['stroke',['width','0.254'],['type','default']],['fill',['color','0','0','0','0']],['uuid',k.Q(sid)],
       ['property',k.Q('Sheetname'),k.Q('J2 FAST REFLECTED LIMIT'),k.at(175.26,161.29),['effects',['font',['size','1','1']],['justify','left']]],
       ['property',k.Q('Sheetfile'),k.Q(sch.file),k.at(175.26,176.53),['effects',['font',['size','1','1']],['justify','left']]],
       ['instances',['project',k.Q('board_safety'),['path',k.Q('/'+rid),['page',k.Q('8')]]]]]
root.append(sheet)
sch.save()
for name,r in [('board_safety.kicad_sch',root),('detection_rapide.kicad_sch',old),('interverrouillage.kicad_sch',hw)]:
    (base/name).write_text(k.out(r)+'\n',encoding='utf8')
Path('documentation/j2_fast_trip_components.json').write_text(json.dumps(k.manifest,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
print('Added J2 fast trip, programmable thresholds, readbacks and CS interlock;',len(k.manifest),'symbol instances.')
