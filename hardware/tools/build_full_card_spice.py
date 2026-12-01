"""Translate every active KiCad reference to traceable LTspice test decks.

The PCB and firmware are never read. Functional macros are explicitly identified;
their presence is circuit coverage, not evidence of a validated device model.
"""
from pathlib import Path
import xml.etree.ElementTree as E,re,json,hashlib,math,csv,os
full_clock=os.environ.get("LTSPICE_FULL_CLOCK")!="0"
ROOT=Path(__file__).resolve().parents[2];P=ROOT/'hardware/simulation/ltspice';M=P/'models'
r=E.parse(P/'source_netlist.xml').getroot();comps={c.get('ref'):c for c in r.findall('./components/comp')}
mapping={};pinmap={}
for n in r.findall('./nets/net'):
 name=n.get('name');clean={'GND':'0','+5V':'V5','+3.3V':'V3V3','+12V':'V12'}.get(name,re.sub(r'[^a-zA-Z0-9_]','_',name)+(('_'+hashlib.sha256(name.encode()).hexdigest()[:8]) if re.search(r'[^a-zA-Z0-9_]',name) else ''))
 mapping[name]=clean
 for p in n.findall('node'):pinmap[p.get('ref'),p.get('pin')]=clean
assert len(set(v.lower() for v in mapping.values()))==len(mapping),'SPICE node alias collision'
def N(ref,p):return pinmap.get((ref,str(p)),f'NC_{ref}_{p}')
def value(c):
 s=c.findtext('value').split()[0].replace('µ','u').replace('Ω','')
 if s.endswith('F'):s=s[:-1]
 if s.endswith('M'):s=s[:-1]+'Meg'
 return s
def num(s):
 m=re.fullmatch(r'([\d.]+)([a-zA-Z]*)',s);return float(m[1])*{'':1,'k':1e3,'Meg':1e6,'p':1e-12,'n':1e-9,'u':1e-6,'m':1e-3}[m[2]]
def X(ref,pins,model,params=''):return f'X{ref} '+' '.join(N(ref,p) for p in pins)+' '+model+(' '+params if params else '')

base='''* Functional blocks: explicit approximations, never vendor device validation.
.global ENV1 ENV2 FAULT_NEG FAULT_DET FAULT_DET_B ADC_SELECT ADC_ACQ ADC_BIT DAC0_CMD DAC1_CMD DAC2_CMD DAC3_CMD DAC_AVG_CMD
.model SIMSW SW(Ron=1 Roff=1e12 Vt=.5 Vh=.05)
.model SIMOD SW(Ron=10 Roff=1e12 Vt=.5 Vh=.05)
.model SIMCONTACT SW(Ron=.5 Roff=1e12 Vt=.5 Vh=.05)
.model SIMMEM SW(Ron=1 Roff=1e15 Vt=.5 Vh=.05)
.model SIMD D(Is=2.5n N=1.75 Rs=.6 Cjo=2p Tt=4n Bv=100)
.model SIMLOWLEAK D(Is=3p N=1.5 Rs=3 Cjo=2p Tt=1u Bv=85)
.model SIMMOS NMOS(Vto=1.2 Kp=15 Lambda=.01 Rd=.025 Rs=.025)
.subckt SIM_GATE A B C Y VP VN params: KIND=1 TD=5n HYS=0
BA a0 0 V=V(A,VN)/max(V(VP,VN),.1)
BB b0 0 V=V(B,VN)/max(V(VP,VN),.1)
BC c0 0 V=V(C,VN)/max(V(VP,VN),.1)
AGAND a0 b0 c0 0 0 0 qand 0 AND Vhigh=1 Ref=.5 Td={TD} Trise=1n
AGOR a0 b0 c0 0 0 0 qor 0 OR Vhigh=1 Ref=.5 Td={TD} Trise=1n
AGINV a0 0 0 0 0 qinv 0 0 SCHMITT Vhigh=1 Vt=.5 Vh={max(HYS,.001)} Td={TD} Trise=1n
AGBUF a0 0 0 0 0 0 qbuf 0 SCHMITT Vhigh=1 Vt=.5 Vh={max(HYS,.001)} Td={TD} Trise=1n
BSEL q 0 V=if(KIND==1,V(qand),if(KIND==2,V(qor),if(KIND==3,V(qinv),V(qbuf))))
BY y0 VN V=if(V(VP,VN)>1.6,V(q)*V(VP,VN),0)
RY y0 Y 15
CA A VN 2p
CB B VN 2p
CC C VN 2p
.ends
.subckt SIM_FF CLK VN D Q VP CLR params: INIT=0
BD d0 0 V=if(V(D,VN)>.5*V(VP,VN),1,0)
BC c0 0 V=if(V(CLK,VN)>.5*V(VP,VN),1,0)
BR r0 0 V=if((V(CLR,VN)<.5*V(VP,VN))|(V(VP,VN)<1.6),1,0)
AF d0 0 c0 0 r0 0 qi 0 DFLOP Vhigh=1 Ref=.5 Td=4n Trise=1n IC={INIT}
BQ q0 VN V=V(qi)*max(V(VP,VN),0)
RQ q0 Q 12
.ends
.subckt SIM_AMP IP IM VP VN OUT params: GBW=1Meg SR=600k AO=100k RO=50
BST out0 VN V=limit(AO*V(IP,IM),.005,max(V(VP,VN)-.005,.005))
ROUT out0 OUT {RO}
RDIFF IP IM 1T
CINP IP VN 3p
CINM IM VN 3p
.ends
.subckt SIM_COMP IP IM VP VN OUT params: TD=100n HYS=0 VOFF=0
BERR e0 0 V=V(IP,IM)+VOFF
AC e0 0 0 0 0 0 qc 0 SCHMITT Vhigh=1 Vt=0 Vh={max(HYS/2,1u)} Td={TD} Trise=2n
BO o0 VN V=if(V(VP,VN)>1.6,V(qc)*V(VP,VN),0)
RO o0 OUT 20
CIP IP VN 2.5p
CIM IM VN 2.5p
.ends
.subckt SIM_REF IN OUT VN params: VOLT=2.5
BR out0 VN V=limit(VOLT*(1+REF_ERR),0,max(V(IN,VN)-.05,0))
RO out0 OUT .2
.ends
.subckt SIM_LDO5 OUT FB PG EN VN IN EP
BRE reg VN V=limit(4.9972*(1+REG_ERR),0,max(V(IN,VN)-.4,0))
RREG reg OUT .1
RPG PG VN 1T
IQ IN VN 2u
.ends
.subckt SIM_LDO33 IN VN OUT
BRE reg VN V=limit(3.3,0,max(V(IN,VN)-1,0))
RREG reg OUT .1
IQ IN VN 3m
.ends
.subckt SIM_PUMP NC1 RT NC3 OUT CM NC6 NC7 CP IN EN MODE NC12 VN
BP target VN V=if(V(EN,VN)>1.5,-max(V(IN,VN)-.2,0)*(1-V(FAULT_NEG)),0)
RP target OUT 10
RFLY CP CM 1Meg
RREF CP VN 1k
RREF2 CM VN 1k
IQ IN VN 3.5m
.ends
.subckt SIM_3808 RESET VN MR CT SENSE VP
BVALID good 0 V=if((V(SENSE,VN)>.405*(1+SUP_ERR))&(V(MR,VN)>.7*V(VP,VN))&(V(VP,VN)>1.6),1,0)
BCH VN CT I=if(V(good)>.5,175n*limit((1.2-V(CT,VN))/.02,0,1),0)
BDIS dis 0 V=1-V(good)
SD CT VN dis 0 SIMSW
RLEAK CT VN 1T
BFAIL fail 0 V=if((V(good)<.5)|(V(CT,VN)<1),1,0)
SO RESET VN fail 0 SIMOD
.ends
.subckt SIM_3702 UV VN SENSE SET VP OV
AEUV SENSE 0 0 0 0 uvbad 0 0 SCHMITT Vhigh=1 Vt={3.234*(1+SUP_ERR)+.009075} Vh=.009075 Td=19u Trise=10n
AEOV SENSE 0 0 0 0 0 ovbad 0 SCHMITT Vhigh=1 Vt={3.366*(1+SUP_ERR)-.009075} Vh=.009075 Td=19u Trise=10n
S1 UV VN uvbad 0 SIMOD
S2 OV VN ovbad 0 SIMOD
.ends
.subckt SIM_3700 UA VN INA INB VP UB
AEUV INA 0 0 0 0 uvbad 0 0 SCHMITT Vhigh=1 Vt={.4*(1+SUP_ERR)-.00275} Vh=.00275 Td=18u Trise=10n
AEOV INB 0 0 0 0 0 ovbad 0 SCHMITT Vhigh=1 Vt={.4*(1+SUP_ERR)-.00275} Vh=.00275 Td=18u Trise=10n
S1 UA VN uvbad 0 SIMOD
S2 UB VN ovbad 0 SIMOD
.ends
.subckt SIM_WD VP CWD SET0 CRST VN SET1 WDI WDO NC VP2 EP
BN n 0 V=if(V(WDI,VN)>.5*V(VP,VN),1,0)
BE edge 0 V=if(delay(V(n),50n)-V(n)>.5,1,0)
BT now 0 V=time
SL last now edge 0 SIMMEM
CL last 0 1n IC={-WARM*.004}
BAGE age 0 V=time-V(last)
BEARLY ed 0 V=if(delay(V(age),100n)<.00185,1,0)
AE ed 0 edge 0 0 0 early 0 DFLOP Vhigh=1 Ref=.5 Td=1n Trise=1n
BF bad 0 V=if((V(age)>.011)|((V(early)>.5)&(time>.02))|(V(VP,VN)<1.6),1,0)
SF lastfault now bad 0 SIMMEM
CF lastfault 0 1n IC={-WARM*.02}
BTAGE rage 0 V=time-V(lastfault)
BO fail 0 V=if((WARM>.5)|(HOLD_WD_GOOD>.5),0,if((V(bad)>.5)|(V(rage)<.01),1,0))
SO WDO VN fail 0 SIMOD
.ends
.subckt SIM_6993 TRIG VN SET DIV VP OUT
BT trig0 0 V=if(V(TRIG,VN)>.5*V(VP,VN),1,0)
BE edge 0 V=if(ddt(V(trig0))>.1,1,0)
BTIME age 0 V=idt(1,1,V(edge)>.5)
BO out0 VN V=if(V(age)<9.98u,V(VP,VN),0)
RO out0 OUT 10
ISET SET VN 1u
.ends
.subckt SIM_SSR A1 A2 P11 P14
RIN A1 A2 500
BC coil 0 V=if(V(A1,A2)>3.5,1,0)
BCON contact 0 V=delay(V(coil),(1-WARM)*1m)
SOUT P11 P14 contact 0 SIMCONTACT
.ends
.subckt SIM_ADL F3 RF F1 EN VN NC6 NC7 NC8 EREF ENV RMS NC12 NC13 F4 VP F2 EP params: PORT=1
RRF RF VN 1Meg
CRF RF VN .5p
BPOW pwr VP V=if(SLOW<.5,pow(V(RF,VN),2),if(PORT==2,pow(V(ENV2),2)/2,pow(V(ENV1),2)/2))
RFILT pwr F4 400
RBIAS F1 VN 10k
R2 F2 VP 400
R3 F3 VP 250
BR ro VN V=if((V(EN,VN)>3.6)&(V(VP,VN)>4.5),limit(RMS_GAIN*sqrt(max(V(F4,VP),0))+.023,0,3.8)*(1-if(PORT==1,V(FAULT_DET),if(PORT==3,V(FAULT_DET_B),0))),0)
RR ro RMS 100
RSH RMS VN 10k
BE EREF VN V=1.1
BV ENV VN V=1.1
IQ VP VN 21.5m
.ends
.subckt SIM_AD734 X1 X2 U0 U1 U2 Y1 Y2 VN ER Z2 Z1 W DD VP
RX X1 X2 50k
RY Y1 Y2 50k
RZ Z1 Z2 50k
* Configured feedback Z1=W; physical Z2 trim voltage is included.
BW raw 0 V=if((V(VP)>8)&(V(VN)<-8),limit(V(X1,X2)*V(Y1,Y2)/10+V(Z2)+MULT_OFF,V(VN)+1,max(V(VP)-1,V(VN)+1)),0)
RW raw W 20
BER ER VN V=8
RDD DD VN 1G
BIQ VP VN I=9m*limit((V(VP,VN)-8)/8,0,1)
.ends
'''
# Materialize just the selected gate per instance; LTspice .if is not scoped
# inside a .subckt, and computing four unused gates wastes long-run time.
gate=re.search(r'\.subckt SIM_GATE .*?\.ends',base,re.S)[0]
gates=[]
for kind,tag,node in [(1,'AGAND','qand'),(2,'AGOR','qor'),(3,'AGINV','qinv'),(4,'AGBUF','qbuf')]:
 lines=[]
 for line in gate.splitlines():
  if line.startswith('AG') and not line.startswith(tag+' '):continue
  if line.startswith('BSEL'):continue
  lines.append(line.replace('SIM_GATE ','SIM_GATE_'+str(kind)+' ',1).replace(node,'q'))
 gates.append('\n'.join(lines))
base=base.replace(gate,'\n'.join(gates))
base+='''.subckt SIM_DAC_PRESET REF O0 O1 O2 O3 VN VP GAIN EP REFDIV LDAC CS SCK SDI SDO VIO RSTSEL
BR rr VN V=limit(2.5*(1+REF_ERR),0,max(V(VP,VN)-.1,0))
RR rr REF .2
BO0 y0 VN V=V(REF,VN)*V(DAC0_CMD)/65536
BO1 y1 VN V=V(REF,VN)*V(DAC1_CMD)/65536
BO2 y2 VN V=V(REF,VN)*V(DAC2_CMD)/65536
BO3 y3 VN V=V(REF,VN)*V(DAC3_CMD)/65536
R0 y0 O0 1
R1 y1 O1 1
R2 y2 O2 1
R3 y3 O3 1
RS SDO VN 1T
.ends
.subckt SIM_AVG_PRESET VP CS SCK SDI LDAC REF VN OUT
BO y0 VN V=V(REF,VN)*V(DAC_AVG_CMD)/4096
RO y0 OUT 1
.ends
'''
# SPI command receiver: bit cells are actual native LTspice D flip-flops.
def shift_subckt(name,bits,fall=False):
 s=[f'.subckt {name} CS SCK SDI VP VN '+' '.join('Q'+str(i) for i in range(bits)),
    'BC c0 0 V=if(V(CS,VN)<.5*V(VP,VN),'+('1-' if fall else '')+'V(SCK,VN)/max(V(VP,VN),.1),0)',
    'BD d0 0 V=if(V(SDI,VN)>.5*V(VP,VN),1,0)']
 for i in range(bits):s.append(f'A{i} '+('d0' if i==0 else f'Q{i-1}')+f' 0 c0 0 0 0 Q{i} 0 DFLOP Vhigh=1 Ref=.5 Td=1n Trise=1n')
 return '\n'.join(s+['.ends'])+'\n'
base+=shift_subckt('SHIFT24',24,True)+shift_subckt('SHIFT16',16)
def daccore():
 s=['.subckt SIM_DAC80504 REF O0 O1 O2 O3 VN VP GAIN EP REFDIV LDAC CS SCK SDI SDO VIO RSTSEL',
    'XSHIFT CS SCK SDI VIO VN '+' '.join('q'+str(i) for i in range(24))+' SHIFT24',
    'BCS cs0 0 V=V(CS,VN)/max(V(VIO,VN),.1)',
    'BREF re0 VN V=limit(2.5*(1+REF_ERR),0,max(V(VP,VN)-.1,0))','RREF re0 REF .2',
    'BADDR addr 0 V='+'+'.join(f'{2**i}*V(q{i+16})' for i in range(8))]
 for ch in range(4):
  s.append(f'BCLK{ch} k{ch} 0 V=if(abs(V(addr)-{8+ch})<.2,V(cs0),0)')
  for bit in range(16):
   init=f'{{if(WARM,{(65535>>bit)&1},0)}}'
   s.append(f'A{ch}_{bit} q{bit} 0 k{ch} 0 0 0 d{ch}_{bit} 0 DFLOP Vhigh=1 Ref=.5 Td=1n Trise=1n IC={init}')
  s.append(f'BV{ch} v{ch} 0 V='+'+'.join(f'{2**i}*V(d{ch}_{i})' for i in range(16)))
  s+= [f'BO{ch} o{ch} VN V=limit(V(REF,VN)*V(v{ch})/65536,0,max(V(VP,VN)-.1,0))',f'RO{ch} o{ch} O{ch} 1']
 s+=['RSDO SDO VN 1T','.ends']
 return '\n'.join(s)+'\n'
base+=daccore()
base+='''.subckt SIM_MCP4921 VP CS SCK SDI LDAC REF VN OUT
XSHIFT CS SCK SDI VP VN q0 q1 q2 q3 q4 q5 q6 q7 q8 q9 q10 q11 q12 q13 q14 q15 SHIFT16
BCS cs0 0 V=V(CS,VN)/max(V(VP,VN),.1)
'''
for bit in range(16):base+=f'A{bit} q{bit} 0 cs0 0 0 0 d{bit} 0 DFLOP Vhigh=1 Ref=.5 Td=1n Trise=1n IC={{if(WARM,{(0x3000+555)>>bit&1},0)}}\n'
base+='BDATA data 0 V='+'+'.join(f'{2**i}*V(d{i})' for i in range(12))+'\n'
base+='BO out0 VN V=if(V(d12)>.5,limit(V(REF,VN)*V(data)/4096*if(V(d13)>.5,1,2),0,max(V(VP,VN)-.1,0)),0)\nRO out0 OUT 1\n.ends\n'
# MCP3208: analog front end + quantizer; timing/channel selection supplied by
# explicit testbench instrumentation (not a certified serial-protocol model).
base+='''.subckt SIM_ADC C0 C1 C2 C3 C4 C5 C6 C7 AG CS DIN DOUT SCK DG REF VP
'''
for ch in range(8):base+=f'CP{ch} C{ch} AG 7p\nBC{ch} sel{ch} 0 V=if((abs(V(ADC_SELECT)-{ch})<.1)&(V(ADC_ACQ)>.5)&(V(CS,AG)<.5*V(VP,AG)),1,0)\nS{ch} C{ch} mux sel{ch} 0 SIMSW\n'
base+='''RSW mux hold 1k
CSH hold AG 20p
RH hold AG 1T
BCODE code 0 V=limit(floor(V(hold,AG)/max(V(REF,AG),.01)*4096),0,4095)
BO d0 DG V=if(V(CS,DG)<.5*V(VP,DG),V(VP,DG)*mod(floor(V(code)/pow(2,V(ADC_BIT))),2),0)
RO d0 DOUT 100
.ends
'''
# Grouped logic packages: two four-input AND gates and one eight-input NAND.
base += """.subckt SIM_AND4 A B C D Y VP VN
BA a0 0 V=V(A,VN)/max(V(VP,VN),.1)
BB b0 0 V=V(B,VN)/max(V(VP,VN),.1)
BC c0 0 V=V(C,VN)/max(V(VP,VN),.1)
BD d0 0 V=V(D,VN)/max(V(VP,VN),.1)
AG a0 b0 c0 d0 0 0 q 0 AND Vhigh=1 Ref=.5 Td=25n Trise=2n
BY y0 VN V=if(V(VP,VN)>1.6,V(q)*V(VP,VN),0)
RY y0 Y 15
.ends
.subckt SIM_NAND8 A B C D E F G H Y VP VN
BA a0 0 V=V(A,VN)/max(V(VP,VN),.1)
BB b0 0 V=V(B,VN)/max(V(VP,VN),.1)
BC c0 0 V=V(C,VN)/max(V(VP,VN),.1)
BD d0 0 V=V(D,VN)/max(V(VP,VN),.1)
BE e0 0 V=V(E,VN)/max(V(VP,VN),.1)
BF f0 0 V=V(F,VN)/max(V(VP,VN),.1)
BG g0 0 V=V(G,VN)/max(V(VP,VN),.1)
BH h0 0 V=V(H,VN)/max(V(VP,VN),.1)
AAB a0 b0 c0 d0 0 0 qab 0 AND Vhigh=1 Ref=.5 Td=15n Trise=2n
ACD e0 f0 g0 h0 0 0 qcd 0 AND Vhigh=1 Ref=.5 Td=15n Trise=2n
AN qab qcd 0 0 0 q 0 0 AND Vhigh=1 Ref=.5 Td=15n Trise=2n
BY y0 VN V=if(V(VP,VN)>1.6,V(q)*V(VP,VN),0)
RY y0 Y 15
.ends
"""

(M/'functional.lib').write_text(base,encoding='ascii')

def generate(mode):
 lines=['* Auto-generated from current KiCad XML. Do not edit; rebuild from hardware/tools/build_full_card_spice.py.']
 coverage=[]
 def add(ref,ls,kind,limits=''):
  lines.append(f'* {ref}: {comps[ref].findtext("value")} | {kind}');lines.extend(ls if isinstance(ls,list) else [ls])
  c=comps[ref];coverage.append(dict(reference=ref,value=c.findtext('value'),sheet=next(x.get('value') for x in c.findall('property') if x.get('name')=='Sheetfile'),model=kind,limits=limits,pins={p:n for (z,p),n in pinmap.items() if z==ref}))
 for ref,c in comps.items():
  v=c.findtext('value')
  if ref.startswith('RV'):
   add(ref,[f'{ref}A {N(ref,1)} {N(ref,2)} {{10k*TRIM_{ref[-1]}}}',f'{ref}B {N(ref,2)} {N(ref,3)} {{10k*(1-TRIM_{ref[-1]})}}'],'physical zero-trim potentiometer','Manual adjustment required; nominal midpoint is not a real-part calibration')
  elif ref.startswith('R'):
   val=value(c);rs=f'{{{val}*(1+R_MEAN_ERR)}}' if ref=='R140' else val
   add(ref,f'{ref} {N(ref,1)} {N(ref,2)} {rs}','schematic passive','Nominal resistance; parasitics and general tolerance not modeled')
  elif ref.startswith('C'):
   val=value(c);cs=f'{{{val}*(1+C_MEAN_ERR)}}' if ref=='C128' else val
   add(ref,f'{ref} {N(ref,1)} {N(ref,2)} {cs}','schematic passive','Ideal capacitor; DC bias, ESR, leakage and aging not modeled')
  elif ref.startswith(('J','TP')):add(ref,[], 'ideal terminals','Connectors/test points preserve node identities; cables absent')
  elif ref=='SW1':add(ref,f'S{ref} {N(ref,1)} {N(ref,2)} STOP_CMD 0 SIMSW','functional switch','No bounce or contact resistance qualification')
  elif ref=='SW2':add(ref,f'S{ref} {N(ref,1)} {N(ref,2)} ACK_CMD 0 SIMSW','functional switch')
  elif ref in ['D1','D2']:add(ref,f'{ref} {N(ref,2)} {N(ref,1)} SIMD','generic diode proxy','Not exact 1N4148WS manufacturer model')
  elif ref in ['D3','D4']:add(ref,[f'D{ref}A {N(ref,1)} {N(ref,3)} SIMLOWLEAK',f'D{ref}B {N(ref,3)} {N(ref,2)} SIMLOWLEAK'],'generic low-leak diode proxy','Not a validated BAV199 temperature/leakage model')
  elif ref=='Q1':add(ref,f'MQ1 {N(ref,3)} {N(ref,1)} {N(ref,2)} {N(ref,2)} SIMMOS','generic MOSFET proxy','AO3400A switching, avalanche, thermal failure not validated')
  elif ref=='U1':add(ref,X(ref,[1,2,3],'SIM_LDO33'),'functional regulator','No thermal/loop-stability proof')
  elif ref=='U7':add(ref,X(ref,[1,2,3,4,5,6,7],'SIM_LDO5'),'functional feedback regulator','No validated TPS7A26 dynamic/current-limit/thermal model')
  elif ref=='U62':
   add(ref,X(ref,range(1,14),'LTC3261' if mode=='power' else 'SIM_PUMP'),'manufacturer LTC3261' if mode=='power' else 'functional average charge pump','Switching ripple modeled only in dedicated power deck')
  elif ref in ['U8','U9','U67']:add(ref,X(ref,range(1,18),'SIM_ADL',f'PORT={1 if ref=="U8" else 3 if ref=="U67" else 2}'),'behavioral RMS detector','No ADL5511 model located; low-frequency gain/offset and pulse fidelity unvalidated')
  elif ref in ['U12','U32']:add(ref,X(ref,[3,2,6,7,4],'OPA810_OPA810') if mode=='fast' else X(ref,[3,2,7,4,6],'SIM_AMP','GBW=70Meg SR=200Meg RO=5'),'TI OPA810' if mode=='fast' else 'functional reduced OPA810')
  elif ref in ['U13','U14','U33','U51','U68']:
   ls=[]
   for ip,im,op in [(1,2,7),(3,4,6)] if ref not in ['U51','U68'] else [(3,2,1),(5,6,7)]:
    if mode=='fast':
     model='TLV9032_TLV9032' if ref in ['U51','U68'] else 'TLV3501_TLV3501'
     ps=[ip,im,8,4,op] if ref in ['U51','U68'] else [ip,im,5,8,5,op]
     ls.append(X(ref+('A' if len(ls)==0 else 'B'),[],model)) if False else None
     ls.append(f'X{ref}_{op} '+' '.join(N(ref,p) for p in ps)+' '+model)
    else:
     if ref not in ['U51','U68'] and mode in ['slow','functional_fast']:
      port=2 if ref=='U33' else 1;env='ENV2' if port==2 else 'ENV1'
      # Peak-equivalent path replaces the RF carrier only in the slow deck.
      sense=f'{ref}_{op}_PK';sign=1 if op==7 else -1
      ls.append(f'B{ref}_{op}_PK {sense} 0 V=V(VBIAS_RF)+{sign}*{2200/11070}*V({env})')
      pinplus=sense if op==7 else N(ref,ip);pinminus=N(ref,im) if op==7 else sense
     else:pinplus,pinminus=N(ref,ip),N(ref,im)
     ls.append(f'X{ref}_{op} {pinplus} {pinminus} {N(ref,8)} {N(ref,4 if ref in ["U51","U68"] else 5)} {N(ref,op)} SIM_COMP TD={"100n" if ref in ["U51","U68"] else "4.5n"} HYS={"0" if ref in ["U51","U68"] else ".006"}')
   add(ref,ls,'TI vendor comparator macros' if mode=='fast' else 'functional comparator','Slow RF uses nominal 0.5 peak divider, not the carrier; TI TLV9032 macro predates current POR specification')
  elif ref in ['U61','U71']:
   add(ref,[f'X{ref}A {N(ref,3)} {N(ref,2)} {N(ref,8)} {N(ref,4)} {N(ref,1)} '+('OPAx192_OPAx192' if mode=='fast' else 'SIM_AMP GBW=10Meg SR=20Meg RO=20'),f'X{ref}B {N(ref,5)} {N(ref,6)} {N(ref,8)} {N(ref,4)} {N(ref,7)} '+('OPAx192_OPAx192' if mode=='fast' else 'SIM_AMP GBW=10Meg SR=20Meg RO=20')], 'TI OPAx192' if mode=='fast' else 'functional reduced OPA2192')
  elif ref=='U29':
   add(ref,[f'XU29{out} '+' '.join(N(ref,p) for p in [ip,im,4,11,out])+' SIM_AMP' for ip,im,out in [(3,2,1),(5,6,7),(10,9,8),(12,13,14)]],'functional MCP6004','Static finite-gain amplifier; bandwidth, slew, noise and stability omitted in slow runs')
  elif ref in ['U59','U70']:
   if mode=='multiplier':add(ref,X(ref,[1,2,3,4,5,6,7,8,13,12,11,10,9,14],'AD734'),'manufacturer AD734','Physical pins 9/10/12/13 mapped to model ER/Z2/W/DD order explicitly')
   else:add(ref,X(ref,range(1,15),'SIM_AD734'),'functional configured multiplier','Configured W=XY/10+Z2, including physical zero-trim network. Offsets injected parametrically; vendor model tested separately')
  elif ref in ['U38','U30']:add(ref,X(ref,[1,2,3],'SIM_REF',f'VOLT={2.5 if ref=="U38" else 3}'),'functional reference','Load, dropout, temperature and error are reduced assumptions')
  elif ref in ['U18','U44','U45']:add(ref,X(ref,[1,2,3,4,5,6],'SIM_3808'),'functional supervisor','External CT and SENSE filter retained; nominal current/threshold; propagation not guaranteed')
  elif ref in ['U63','U64']:add(ref,X(ref,range(1,7),'SIM_3702'),'functional precision window supervisor','Nominal thresholds, hysteresis and typical delay; not a device fault model')
  elif ref=='U65':add(ref,X(ref,range(1,7),'SIM_3700'),'functional window supervisor')
  elif ref=='U43':add(ref,X(ref,range(1,12),'SIM_WD'),'functional window watchdog','Current 10k pullups + SET0/SET1 high: lower1.85ms upper11ms reset10ms; simplified startup/recovery')
  elif ref=='U46':add(ref,X(ref,range(1,7),'SIM_6993'),'functional retriggerable one-shot','Nominal9.98us only; manufacturer macro supplied for separate model test')
  elif ref in ['U25','U58']:add(ref,X(ref,[1,2,3,4,5,6],'SIM_FF','INIT={WARM}'),'functional powered flip-flop','Warm RF tests explicitly initialize an already-armed board; startup tested separately')
  elif ref=='U17':add(ref,X(ref,range(1,18),'SIM_DAC_PRESET'),'functional DAC with external committed-code stimuli','SPI receiver tested in separate focused bench; long/full analog runs use external code commands, not protocol validation')
  elif ref in ['U60','U69']:add(ref,X(ref,range(1,9),'SIM_AVG_PRESET'),'functional DAC with external committed-code stimuli','16-bit receiver tested separately. LDAC/config/gain/timing not validated in full-board preset runs')
  elif ref=='U28':add(ref,X(ref,range(1,17),'SIM_ADC'),'functional ADC front end','7pF pin,1k switch,20pF sample cap,12bit quantizer. Master provides ADC_SELECT/ACQ/BIT instrumentation; SPI decoder omitted')
  elif ref in ['U4','U5']:add(ref,X(ref,['A1','A2','11','14'],'SIM_SSR'),'functional isolated contact','500ohm input proxy and1ms assumed contact delay; exact Finder device/failure not validated')
  elif ref=='U74':add(ref,X(ref,[1,2,3,4,5,6,11,12,8,14,7],'SIM_NAND8'),'functional eight-input NAND','Nominal Boolean/delay model; not manufacturer worst-case timing')
  elif ref=='U75':add(ref,[X(ref+'A',[],'') if False else 'XU75A '+' '.join(N(ref,p) for p in [1,2,4,5,6,14,7])+' SIM_AND4','XU75B '+' '.join(N(ref,p) for p in [9,10,12,13,8,14,7])+' SIM_AND4'],'functional dual four-input AND')
  elif ref in ['U47','U53','U54','U31','U76']:
   ls=[]
   if ref in ['U47','U76']:gates=[([1,2,7],3,2),([4,5,7],6,2),([9,10,7],8,2),([12,13,7],11,2)];vp,vn=14,7
   elif ref=='U54':gates=[([1,2,13],12,1),([3,4,5],6,1),([9,10,11],8,1)];vp,vn=14,7
   elif ref=='U53':gates=[([i,7,7],o,3) for i,o in [(1,2),(3,4),(5,6),(9,8),(11,10),(13,12)]];vp,vn=14,7
   else:gates=[([1,2,2],6,4),([3,2,2],4,4)];vp,vn=5,2
   for ins,out,kind in gates:ls.append(f'X{ref}_{out} '+' '.join(N(ref,p) for p in ins+[out,vp,vn])+f' SIM_GATE KIND={kind} HYS=.15')
   add(ref,ls,'functional powered logic','Nominal delays/thresholds; no metastability, EMI, shoot-through or partial-supply device guarantee')
  else:
   if '1G11' in v:ins,out,vp,vn,kind=[1,3,6],4,5,2,1
   elif '1G04' in v:ins,out,vp,vn,kind=[2,3,3],4,5,3,3
   elif ref=='U66':ins,out,vp,vn,kind=[2,3,3],4,5,3,3
   elif '1G32' in v:ins,out,vp,vn,kind=[1,2,3],4,5,3,2
   elif '1G08' in v:ins,out,vp,vn,kind=[1,2,5],4,5,3,1
   else:raise ValueError((ref,v))
   add(ref,f'X{ref} '+' '.join(N(ref,p) for p in ins+[out,vp,vn])+f' SIM_GATE KIND={kind} HYS=.1','functional powered logic','HC/LVC normalized thresholds; AHCT input threshold normalized in this first functional model')
 assert len(coverage)==len(comps)
 lines+=['* Bench fault injection across the actual mean capacitor','RFAULT_C128 '+N('C128',1)+' '+N('C128',2)+' {if(CSHORT,1m,1e15)}']
 lines+=['RFAULT_C151 '+N('C151',1)+' '+N('C151',2)+' {if(CSHORT_B,1m,1e15)}']
 joined='\n'.join(lines)+'\n'
 joined=re.sub(r'SIM_GATE KIND=([1-4])',lambda m:'SIM_GATE_'+m[1],joined)
 (P/('board_'+mode+'.inc')).write_text(joined,encoding='ascii')
 return coverage
cover={mode:generate(mode) for mode in ['slow','fast','power','multiplier','functional_fast']}
(P/'coverage.json').write_text(json.dumps(dict(component_count=len(comps),modes=cover,node_map=mapping,source_sha256=hashlib.sha256((P/'source_netlist.xml').read_bytes()).hexdigest()),ensure_ascii=False,indent=2),encoding='utf8')
with (P/'coverage.csv').open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.DictWriter(f,fieldnames=['reference','value','sheet','model','limits'],delimiter=';');w.writeheader()
 for c in cover['slow']:w.writerow({k:c[k] for k in w.fieldnames})

# Shared external test equipment and emulated STM32 master; no firmware build.
def pwl(points):
 pairs=[f'{t:.12g} {v:.12g}' for t,v in points]
 return 'PWL('+ '\n+ '.join(' '.join(pairs[i:i+6]) for i in range(0,len(pairs),6))+')'
def pulse(t0,t1,v=3.3,rise=1e-7,end=None):
 ps=[(0,0),(t0,0),(t0+rise,v),(t1,v),(t1+rise,0)]
 if end:ps.append((end,0))
 return pwl(ps)
def transactions(start=0.05):
 events={n:[(0,3.3 if 'CS' in n else 0)] for n in ['DAC_CS_N','DAC_AVG_CS_N','SPI2_SCK','SPI2_MOSI']}
 t=start;dt=2e-6
 for cs,word,bits,fall in [('DAC_CS_N',(a<<16)|(65535 if a in [8,10] else 0),24,True) for a in [8,9,10,11]]+[('DAC_AVG_CS_N',0x3000+555,16,False)]:
  events['SPI2_SCK'] +=[(t,3.3 if fall else 0)];events[cs]+=[(t,3.3),(t+dt,0)];t+=2*dt
  for i in reversed(range(bits)):
   bit=3.3 if word&(1<<i) else 0;events['SPI2_MOSI'] +=[(t-10e-9,events['SPI2_MOSI'][-1][1]),(t,bit)]
   events['SPI2_SCK'] +=[(t,3.3 if fall else 0),(t+dt/2,3.3 if fall else 0),(t+dt/2+10e-9,0 if fall else 3.3),(t+dt,0 if fall else 3.3),(t+dt+10e-9,3.3 if fall else 0)]
   t+=2*dt
  events[cs]+=[(t,0),(t+dt,3.3)];t+=3*dt
 return '\n'.join('VMASTER_'+name+' '+name+' 0 '+pwl(ps) for name,ps in events.items())
def stimuli(case,mode,tstop):
 warm=mode=='fast';ls=[]
 ls.append('VSUP V12 0 '+('12' if warm else pwl([(0,0),(.005,12),(tstop,12)])))
 ls+=['VTOMCO TOMCO_AUX5 TOMCO_GND 5','RBOND TOMCO_GND 0 10m','RAMPLOAD TXgateOut 0 {AMP_LOAD}','RSTATUS StatusOut 0 1Meg']
 ls+=['VFAULT_NEG FAULT_NEG 0 '+(pulse(.52,tstop,1) if case=='negative_loss' else '0'),
      'VFAULT_DET FAULT_DET 0 '+(pulse(.5,tstop,1) if case=='detector_stuck' else '0')]
 if warm:
  ls+=['VWD WD 0 0','VCONFIG CONFIG_VALID 0 3.3','VARM RESERVED_RESET 0 0','VENABLE Out 0 3.3','VGATE TXgateIn 0 3.3','VACK ACK_CMD 0 0','VSTOP STOP_CMD 0 0']
  for ref in ['U18','U44','U45']:ls.append('.ic V('+N(ref,4)+')=1.1')
  for a in ['V5','V3V3','HW_REF2V5','NEG12'] :ls.append('.ic V('+a+')='+{'V5':'4.9972','V3V3':'3.3','HW_REF2V5':'2.5','NEG12':'-11.8'}[a])
  ls +=['.ic V('+N('C128',1)+')=0','.ic V(AVG_NEG_BIAS)=-2.5']
  ls+=['VDACCS DAC_CS_N 0 3.3','VAVGCS DAC_AVG_CS_N 0 3.3','VSCK SPI2_SCK 0 0','VSDI SPI2_MOSI 0 0']
  amp1=.25 if case not in ['rf_j1','rf_j1_200k'] else 1.0;amp2=.7 if case=='rf_j2' else .05
  ls+=['VENV1 ENV1 0 '+pulse(10e-6,35e-6,amp1,rise=1e-9),'VENV2 ENV2 0 '+pulse(10e-6,35e-6,amp2,rise=1e-9)]
 else:
  stop=.52 if case in ['watchdog_stuck','watchdog_fast'] else tstop+1
  period=.004
  ls+= [('VWDP WDP 0 3.3' if tstop>1 and not full_clock else f'VWDP WDP 0 PULSE(3.3 0 {period/2} 10n 10n {period/2} {period})'),f'BWD WD 0 V=if(time<{stop},V(WDP),'+('V(WDPFAST)' if case=='watchdog_fast' else '0')+')', ('VWDF WDPFAST 0 PULSE(3.3 0 .52025 10n 10n .25m .5m)' if case=='watchdog_fast' else 'VWDF WDPFAST 0 0'),
        'VCONFIG CONFIG_VALID 0 '+pwl([(0,0),(.2,0),(.200001,3.3),(tstop,3.3)]),
        'VARM RESERVED_RESET 0 '+pulse(.44,.45), 'VENABLE Out 0 '+pwl([(0,0),(.48,0),(.480001,3.3),(tstop,3.3)]),
        'VGATE TXgateIn 0 3.3','VACK ACK_CMD 0 '+pulse(.3,.4,1),
        'VSTOP STOP_CMD 0 '+(pulse(.52,tstop,1) if case=='estop' else '0')]
  ls+=['VMASTER_DAC_CS_N DAC_CS_N 0 3.3','VMASTER_DAC_AVG_CS_N DAC_AVG_CS_N 0 3.3','VMASTER_SPI2_SCK SPI2_SCK 0 0','VMASTER_SPI2_MOSI SPI2_MOSI 0 0']
  amp=.3 if case not in ['nominal','watchdog_stuck','watchdog_fast','negative_loss','estop','cal_open','dac_change'] else .1
  if case=='duty_1pct':ls+=['VENV1 ENV1 0 PULSE(0 .25 .5 1u 1u 100u 10m)']
  elif mode=='functional_fast':
   a1=1.0 if case in ['rf_j1','rf_j1_200k'] else .25
   ls+=['VENV1 ENV1 0 '+pulse(.5,.500035,a1,rise=1e-9)]
  else:ls+=['VENV1 ENV1 0 '+pwl([(0,0),(.5,0),(.500001,amp),(tstop,amp)])]
  ls+=['VENV2 ENV2 0 '+(pulse(.5,.500035,1.0,rise=1e-9) if case=='rf_j2' else '0')]
  if case=='dac_change':
   # A write while armed must clear CONFIG_OK, irrespective of changed DAC data.
   ls=[s for s in ls if not s.startswith('VMASTER_DAC_CS_N')]
   for i,s in enumerate(ls):
    if '\nVMASTER_DAC_CS_N' in s:raise AssertionError('unexpected transaction text')
  if case=='supply_uv':ls[0]='VSUP V12 0 '+pwl([(0,0),(.005,12),(.52,12),(.520001,8),(.7,8)])
 if case=='cal_open':ls+=['VCALCTRL CALCTRL 0 '+pwl([(0,1),(.52,1),(.520001,0)])]
 else:ls+=['VCALCTRL CALCTRL 0 1']
 ls+=['SCAL V3V3 HW_CAL_OK CALCTRL 0 SIMSW']
 if mode!='functional_fast':ls+=['BPEAK PEAK_RF 0 V=0']
 if mode=='functional_fast':ls+=['BPEAK PEAK_RF 0 V=V(VBIAS_RF)+(2200/11070)*max(V(ENV1),V(ENV2))']
 if mode=='fast':
  ls+=['BRF1 RF_J1 0 V=V(ENV1)*sin(2*pi*FREQ*time)','BRF2 RF_J2 0 V=V(ENV2)*sin(2*pi*FREQ*time)']
 else:ls+=['VRF1 RF_J1 0 0','VRF2 RF_J2 0 0']
 ls+=['VFAULT_DETB FAULT_DET_B 0 '+(pulse(.5,tstop,1) if case=='detector_b_stuck' else '0')]
 ls+=['VLDAC DAC_LDAC_N 0 3.3','VADC_CS ADC_CS_N 0 3.3','VADCSEL ADC_SELECT 0 0','VADCACQ ADC_ACQ 0 0','VADCBIT ADC_BIT 0 0']
 for ch in range(4):ls+=['VCODE'+str(ch)+' DAC'+str(ch)+'_CMD 0 '+(('65535' if warm else pwl([(0,0),(.05,0),(.050001,65535),(tstop,65535)])) if ch in [0,2] else '0')]
 ls+=['VCODEAVG DAC_AVG_CMD 0 '+('555' if warm else pwl([(0,0),(.05,0),(.050001,555),(tstop,555)]))]
 if case in ['startup_no_ack','config_update','dac_update','ack_held_after_fault','software_reset_after_fault','rearm_after_fault']:
  if case=='startup_no_ack':ls=[('VACK ACK_CMD 0 0' if x.startswith('VACK ') else x) for x in ls]
  if case=='config_update':ls=[('VCONFIG CONFIG_VALID 0 '+pwl([(0,0),(.2,0),(.200001,3.3),(.52,3.3),(.520001,0),(.54,0),(.540001,3.3),(tstop,3.3)]) if x.startswith('VCONFIG ') else x) for x in ls]
  if case=='dac_update':ls=[('VMASTER_DAC_CS_N DAC_CS_N 0 '+pwl([(0,3.3),(.52,3.3),(.520001,0),(.54,0),(.540001,3.3),(tstop,3.3)]) if x.startswith('VMASTER_DAC_CS_N ') else x) for x in ls]
  if case in ['ack_held_after_fault','software_reset_after_fault','rearm_after_fault']:
   ls=[('VSTOP STOP_CMD 0 '+pulse(.52,.54,1) if x.startswith('VSTOP ') else x) for x in ls]
  if case=='ack_held_after_fault':ls=[('VACK ACK_CMD 0 '+pulse(.3,.79,1) if x.startswith('VACK ') else x) for x in ls]
  if case=='software_reset_after_fault':ls=[('VARM RESERVED_RESET 0 '+pwl([(0,0),(.44,0),(.440001,3.3),(.45,3.3),(.450001,0),(.75,0),(.750001,3.3),(.77,3.3),(.770001,0)]) if x.startswith('VARM ') else x) for x in ls]
  if case=='rearm_after_fault':
   ls=[('VENV1 ENV1 0 '+pwl([(0,0),(.5,0),(.500001,.1),(.54,.1),(.540001,0),(.9,0),(.900001,.1),(tstop,.1)]) if x.startswith('VENV1 ') else x) for x in ls]
   ls=[('VACK ACK_CMD 0 '+pwl([(0,0),(.3,0),(.300001,1),(.4,1),(.400001,0),(.78,0),(.780001,1),(.88,1),(.880001,0)]) if x.startswith('VACK ') else 'VENABLE Out 0 '+pwl([(0,0),(.48,0),(.480001,3.3),(.54,3.3),(.540001,0),(.9,0),(.900001,3.3)]) if x.startswith('VENABLE ') else x) for x in ls]
 return '\n'.join(ls)+'\n'

cases=[('nominal','slow',.7),('watchdog_stuck','slow',.7),('watchdog_fast','slow',.7),('negative_loss','slow',.7),('estop','slow',.7),('cal_open','slow',.7),('supply_uv','slow',.7),('mean_cw','slow',7),('duty_1pct','slow',10),('mean_cap_short','slow',7),('detector_stuck','slow',7),('mean_b_cap_short','slow',7),('detector_b_stuck','slow',7),('rf_j1','functional_fast',.50006),('rf_j2','functional_fast',.50006),('rf_below','functional_fast',.50006),('rf_j1_200k','functional_fast',.50006),('startup_no_ack','slow',.7),('config_update','slow',.7),('dac_update','slow',.7),('ack_held_after_fault','slow',.8),('software_reset_after_fault','slow',.8),('rearm_after_fault','slow',1.05)]
shared='.param REF_ERR=0 REG_ERR=0 SUP_ERR=0 R_MEAN_ERR=0 C_MEAN_ERR=0 MULT_OFF=0 RMS_GAIN=1.9 HOLD_WD_GOOD=0 CSHORT=0 CSHORT_B=0 TRIM_1=.5 TRIM_2=.5 TRIM_3=.6545 TRIM_4=.6545 AMP_LOAD=1Meg\n'
saved=['AVG_B_POWER_BUFFER','AVG_B_LIMIT','AVG_A_OK','AVG_B_OK','VRMS_J1_B_RAW','ZERO_A','ZERO_B','PEAK_RF','AVG_NEG_BIAS','XU43:age','XU43:early','XU43:bad','XU43:rage','V5','V3V3','NEG12','HW_REF2V5','PWR5_OK','HW_SUPPLY_OK','WD','WD_OK','HW_AVG_OK','HW_AVG_RANGE_TRIP','AVG_J1_LIMIT','AVG_J1_SQUARE','AVG_J1_POWER_BUFFER','VRMS_J1_RAW','ADC_CH0','ADC_CH1','HW_PERMIT','ARMED','Blanking','TXgateOut','TOMCO_SHUTDOWN_N','OV_TRIP','RF_EVENTS','RF_PRESENT','RF_J1','RF_J2','RF_CMP','V_OV_HI','V_OV_LO','HW_ACK','CONFIG_OK','HEALTH_OK','CLEAR_N','HW_CLEAR_N','DAC_AVG_RAW','DAC_J1_HI']
saved=[n for n in saved if n in mapping or n in mapping.values() or n.startswith('XU43:') or n=='PEAK_RF']+['FAULT_ANY','HW_MASTER_D','Out']
for name,mode,end in cases:
 warm=int(mode=='fast');stepsize='2n' if warm else ('20u' if name=='duty_1pct' else '200u')
 text=f'* {name}: complete physical netlist; {mode} abstraction, see coverage.json\n'+shared+f'.param WARM={warm} SLOW={1-warm} FREQ={"200k" if name.endswith("200k") else "2Meg"}\n'
 if mode=='slow' and end>1 and not full_clock:text=text.replace('HOLD_WD_GOOD=0','HOLD_WD_GOOD=1')
 if name=='mean_cap_short':text=text.replace('CSHORT=0','CSHORT=1')
 if name=='mean_b_cap_short':text=text.replace('CSHORT_B=0','CSHORT_B=1')
 text+='.include ../models/functional.lib\n'
 if warm:text+='.include ../models/OPA810_LT.lib\n.include ../models/OPAx192_LT.lib\n.include ../models/TLV3501_LT.lib\n.include ../models/TLV9032_LT.lib\n'
 text+=f'.include ../board_{mode}.inc\n'+stimuli(name,mode,end)
 text+=f'.tran 0 {end:.12g} 0 {stepsize}'+('' if warm else ' startup')+'\n.options threads=1 method=gear plotwinsize=0 reltol=.002 abstol=1n\n.save '+' '.join('V('+n+')' for n in saved)+'\n'
 if mode=='functional_fast':
  text+='.meas TRAN rf_peak MAX V(PEAK_RF) FROM=.5 TO=.500035\n.meas TRAN armed_before FIND V(ARMED) AT=.499\n.meas TRAN armed_after FIND V(ARMED) AT=.50005\n.meas TRAN ov_peak MAX V(OV_TRIP) FROM=.5 TO=.500035\n'
 elif warm:
  text+='.meas TRAN rf_peak MAX V(RF_CMP) FROM=10u TO=35u\n.meas TRAN armed_before FIND V(ARMED) AT=8u\n.meas TRAN armed_after FIND V(ARMED) AT=50u\n.meas TRAN ov_peak MAX V(OV_TRIP) FROM=10u TO=35u\n'
 else:
  text+='.meas TRAN armed_before FIND V(ARMED) AT=.51\n.meas TRAN armed_after FIND V(ARMED) AT=.65\n.meas TRAN mean_at_end FIND V(AVG_J1_POWER_BUFFER) AT='+str(end)+'\n.meas TRAN dac_limit FIND V(AVG_J1_LIMIT) AT=.49\n.meas TRAN watchdog_after FIND V(WD_OK) AT=.65\n'
 text+='.end\n';(P/'tests'/f'{name}.cir').write_text(text,encoding='ascii')
(P/'cases.json').write_text(json.dumps([dict(name=n,mode=m,stop_s=e) for n,m,e in cases],indent=2),encoding='utf8')
print(f'Generated {len(cases)} full-board decks; {len(comps)} references per deck. No PCB/firmware changed.')
print('Source nodes',len(mapping),'Spice primitives in slow deck',len((P/'board_slow.inc').read_text().splitlines()))
