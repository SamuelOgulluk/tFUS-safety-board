"""Full 414-reference system checks with explicitly functional analogue macros."""
from pathlib import Path
import json,re
ROOT=Path(__file__).resolve().parents[2];P=ROOT/'hardware/simulation/ltspice/carte_fonctionnelle'
def pwl(points):return 'PWL('+ ' '.join(f'{t:.12g} {v:.9g}' for t,v in points)+')'
def edges(events,init=0):
    pts=[(0,init)]
    for t,v in events:pts +=[(t,pts[-1][1]),(t+2e-9,v)]
    return pwl(pts)
def spi(codes,start=.220):
    events={'DAC_CS_N':[(0,1)],'SPI2_SCK':[(0,0)],'SPI2_MOSI':[(0,0)]};t=start;bit=2e-6
    for ch,code in enumerate(codes):
        events['DAC_CS_N'] +=[(t,0)]
        for b in range(23,-1,-1):
            events['SPI2_MOSI'] +=[(t+bit*.1,(((8+ch)<<16)|code)>>b&1)]
            events['SPI2_SCK'] +=[(t+bit*.25,1),(t+bit*.75,0)];t+=bit
        events['DAC_CS_N'] +=[(t,1)];t+=4*bit
    return {k:edges(v[1:],v[0][1]) for k,v in events.items()}
files=(P/'verification.net').read_text()
instances='\n'.join(l for l in files.splitlines() if l and (l.startswith('X') or re.match(r'^[RC]\d+ ',l)))
# Nucleo and other connectors remain in instances. External world is only a stimulus.
nodes=json.loads((P/'manifest.json').read_text())['nodes']
cases=['cold_no_manual_arm','nominal_manual_arm','stop_then_release','watchdog_stops','J1_overlimit','J2_overlimit','input_power_lost','config_revoked','range_changed']
stim=['VSUP '+next(l.split()[1] for l in (P/'stimulus.inc').read_text().splitlines() if l.startswith('VSUP '))+' 0 PWL(0 0 1m 12 274m 12 274.001m {if(k==6,0,12)})']
stim+=['VSW1 SW1_CMD 0 PWL(0 0 274m 0 274.000002m {if(k==2,1,0)} 280m {if(k==2,1,0)} 280.000002m 0)',
'VSW2 SW2_CMD 0 PWL(0 0 235m 0 235.000002m {if(k==0,0,1)} 310m {if(k==0,0,1)} 310.000002m 0)']
signals={'Out':edges([(.270,1),(.282,0)]),'CONFIG_VALID':edges([(.230,1),(.274,1)])}
wd=[]
for i in range(160):wd.extend([(.010+i*.004,1),(.012+i*.004,0)])
signals['WD']=edges(wd)
signals['CONFIG_VALID']='PWL(0 0 230m 0 230.000002m 1 274m 1 274.000002m {if(k==7,0,1)})'
for key,wave in signals.items():
    if key not in nodes:raise ValueError(key)
    expr='V('+nodes['+3.3V']+')*V(ctrl_'+key+')'
    if key=='WD':expr+='*if((k==3)&(time>260m),0,1)'
    stim +=['VCTRL_'+key+' ctrl_'+key+' 0 '+wave,'BIO_'+key+' '+nodes[key]+' 0 V='+expr]
for key,wave in spi([10798,54738,10798,54738]).items():
    stim +=['VCTRL_'+key+' ctrl_'+key+' 0 '+wave,'BIO_'+key+' '+nodes[key]+' 0 V=V('+nodes['+3.3V']+')*V(ctrl_'+key+')']
stim +=['BLDAC '+nodes['DAC_LDAC_N']+' 0 V=V('+nodes['+3.3V']+')']
for name in ('GAIN_J1_REQ','GAIN_J2_REQ','RANGE_J1_REQ','RANGE_J2_REQ'):
    if name in nodes:
        stim +=['BRANGE_'+name+' '+nodes[name]+' 0 V='+('if((k==8)&(time>274m),V(V3V3),0)' if 'J1' in name else '0')]
import xml.etree.ElementTree as E
xml=E.parse(P/'source_netlist.xml').getroot()
def N(ref,pin):return next(nodes[n.get('name')] for n in xml.findall('./nets/net') if any(p.get('ref')==ref and p.get('pin')==str(pin) for p in n.findall('node')))
for ref in ('J18','J19'):stim.append('RLOOP'+ref+' '+N(ref,1)+' '+N(ref,2)+' .1')
stim+=['VTOM '+N('J13',1)+' '+N('J13',3)+' 5','RTOMG '+N('J13',3)+' 0 .01',
'VGATE '+N('J6',1)+' '+N('J6',2)+' PWL(0 0 270m 0 270.000002m 5 282m 5 282.000002m 0)',
'RJ1 '+N('J1',1)+' rf1 50','VJ1 rf1 0 PWL(0 0 274m 0 274.000002m {if(k==4,2,0)} 278m {if(k==4,2,0)} 278.000002m 0)',
'RJ2 '+N('J2',1)+' rf2 50','VJ2 rf2 0 PWL(0 0 274m 0 274.000002m {if(k==5,2,0)} 278m {if(k==5,2,0)} 278.000002m 0)',
'RLOAD3V3 V3V3 0 {R3V3LOAD}','RLOAD5V V5 0 {R5VLOAD}','RTRX '+N('J22',1)+' 0 50','RDUMMY '+N('J23',1)+' 0 50', 'RMRIG '+N('J24',2)+' 0 1T','VMRI '+N('J24',1)+' '+N('J24',2)+' 0']
header='''* Full-card functional fault tests; not semiconductor/noise qualification
.global SW1_CMD SW2_CMD
.param TSC=1 TDS=1 TWDL=2.22m TWDU=9.35m R3V3LOAD=150 R5VLOAD=150
.include models/functional_20261103.lib
.include parts.lib
.step param k 0 8 1
.options plotwinsize=0 method=gear
.tran 0 320m 0 50u uic
.meas tran rail5 MIN V(V5) FROM 240m TO 270m
.meas tran rail33 MIN V(V3V3) FROM 240m TO 270m
.meas tran armed_before MAX V(ARMED) FROM 268m TO 270m
.meas tran gate_during MAX V(TXgateOut) FROM 271m TO 273m
.meas tran gate_after MAX V(TXgateOut) FROM 281m TO 282m
.meas tran gate_idle MAX V(TXgateOut) FROM 0 TO 269m
.save V(V6V5) V(V5) V(V3V3) V(STOP_N) V(CLEAR_N) V(ARMED) V(Blanking) V(TXgateOut) V(WD_OK) V(TRX_CUT_OK) V(CONFIG_VALID) V(CONFIG_OK) V(OV_TRIP) V(PWR5_OK) V(HW_SUPPLY_OK)
.save V(SER_G) V(SER_SRC) V(SER_VH) V(SHT_G) V(SHT_SRC) V(SHT_VH) V(SER_ON_FB_N) V(SHT_ON_FB_N) V(HW_ACK) V(HW_MASTER_D) V(GAIN_J1_OK) V(GAIN_J2_OK)
'''
(P/'system_cases.net').write_text(header+'\n'+instances+'\n'+'\n'.join(stim)+'\n.end\n',encoding='ascii')
(P/'system_checked.net').write_bytes((P/'system_cases.net').read_bytes())
(P/'scenario_system.inc').write_text(header+'\n'+'\n'.join(stim)+'\n',encoding='ascii')
asc=(P/'carte_entiere.asc').read_text()
asc=re.sub(r'(?m)^(TEXT \d+ \d+ Left 2 !)\S.*$',r'\1.include scenario_system.inc',asc)
(P/'system_checked.asc').write_text(asc,encoding='ascii')
plot='[Transient Analysis]\n{\n Npanes: 3\n'
for group in (['V(TXgateOut)','V(ARMED)','V(CLEAR_N)'],['V(WD_OK)','V(STOP_N)','V(TRX_CUT_OK)'],['V(V6V5)','V(V5)','V(V3V3)']):
    traces=' '.join('{'+str(524290+i)+',0,"'+v+'"}' for i,v in enumerate(group))
    plot+=' {\n traces: 3 '+traces+"\n X: (' ',0,0,0.032,0.32)\n Y[0]: (' ',0,0,0.7,7)\n Y[1]: ('_',0,1e+308,0,-1e+308)\n Volts: (' ',0,0,1,0,0.7,7)\n Log: 0 0 0\n GridStyle: 1\n }\n"
(P/'system_checked.plt').write_text(plot+'}\n')
(P/'system_cases.json').write_text(json.dumps(cases,indent=2))
print('system cases',len(cases))
