"""Translate the CURRENT KiCad XML netlist (output/audit_20261103/net6.xml) into an LTspice board include.

Adapted from hardware/tools/build_full_card_spice.py (not modified). Retired analog averaging chains (AD734, MCP4921
average DACs, charge pump, NEG12 rail) are gone. Outputs, all under hardware/simulation/ltspice/chain_20261103/:
  models/functional_20261103.lib  functional macros (explicit approximations, never vendor validation)
  board.inc                       the whole board, one SPICE line (or small group) per KiCad reference
  coverage.json                   reference -> model kind -> limits ; node map
Vendor models used as-is: OPA810 (TI), TLV3501 (TI, stand-in for the TLV3502 core), LTC6993-2 (ADI/LTspice lib).
"""
from pathlib import Path
import xml.etree.ElementTree as E, re, json, hashlib, shutil

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'hardware/simulation/ltspice/preroute_20261103'
OLDM = ROOT / 'hardware/simulation/models/components'
NETXML = ROOT / 'output/guide_actuel/netlist.xml'
(OUT / 'models').mkdir(parents=True, exist_ok=True)
for f in ['OPA810_LT.lib', 'LTC6993-2.sub']:
    shutil.copy2(OLDM / f, OUT / 'models' / f)
# TLV3501 vendor core, ADAPTED: the three lossless T-lines force ~2 ns time steps (hundreds of thousands of points per ms).
# The 4.5 ns propagation line becomes a single-pole RC (tau 6.5 ns, same DC gain 0.5); the two static enable-path lines (shutdown pin
# is static here) become 1 mohm. Comparison against the original is done in hardware/simulation/ltspice/chain_20261103/decks/cmp_tlv_*.
NL = chr(10)
_t = (OLDM / 'TLV3501_LT.lib').read_text(errors='replace')
_a = [("T_TPD         N860089 0 N860095 0 Z0=50 TD=100n  ", "R_TPD N860089 N860095 0.001"),
      ("T_TPD1         N860471 0 N860477 0 Z0=50 TD=30n  ", "R_TPD1 N860471 N860477 0.001"),
      ("T_TPD         N03175 0 VOUT 0 Z0=50 TD=4.5n  " + NL + "R_RT         0 VOUT  50 TC=0,0 " + NL + "R_RS         N03175 VIN  50 TC=0,0 ",
       "* ADAPTED 20261103" + NL + "B_TPD NPRE 0 V=0.5*V(VIN)" + NL + "R_DLY NPRE VOUT 6.5k" + NL + "C_DLY VOUT 0 1p" + NL + "R_LOADIN VIN 0 100")]
for _o, _n in _a:
    assert _o in _t, _o
    _t = _t.replace(_o, _n)
(OUT / 'models' / 'TLV3501_LT.lib').write_text(_t)
(OUT / 'models' / 'TLV3501_LT_original.lib').write_text((OLDM / 'TLV3501_LT.lib').read_text(errors='replace'))

r = E.parse(NETXML).getroot()
comps = {c.get('ref'): c for c in r.findall('./components/comp')}
RAIL = {'GND': '0', '+5V': 'V5', '+3.3V': 'V3V3', '+12V': 'V12', '+6V5': 'V6V5'}
mapping = {}
pinmap = {}
for n in r.findall('./nets/net'):
    name = n.get('name')
    clean = RAIL.get(name) or re.sub(r'[^a-zA-Z0-9_]', '_', name).strip('_')
    if clean[0].isdigit() and name != 'GND':
        clean = 'N' + clean
    mapping[name] = clean
    for p in n.findall('node'):
        pinmap[p.get('ref'), p.get('pin')] = clean
# resolve collisions deterministically
seen = {}
for k, v in list(mapping.items()):
    lv = v.lower()
    if lv in seen and seen[lv] != k:
        mapping[k] = v + '_' + hashlib.sha256(k.encode()).hexdigest()[:6]
    seen.setdefault(lv, k)
pinmap = {}
for n in r.findall('./nets/net'):
    for p in n.findall('node'):
        pinmap[p.get('ref'), p.get('pin')] = mapping[n.get('name')]
assert len({v.lower() for v in mapping.values()}) == len(mapping)


def N(ref, p):
    return pinmap.get((ref, str(p)), f'NC_{ref}_{p}')


def value(c):
    s = c.findtext('value').split()[0].replace('µ', 'u').replace('Ω', '')
    if s.endswith('F'):
        s = s[:-1]
    if s.endswith('M'):
        s = s[:-1] + 'Meg'
    return s


def X(ref, pins, model, params=''):
    return f'X{ref} ' + ' '.join(N(ref, p) for p in pins) + ' ' + model + (' ' + params if params else '')


def valnum(s):
    m = re.fullmatch(r'([\d.]+)([a-zA-Z]*)', s)
    return float(m[1]) * {'': 1, 'k': 1e3, 'Meg': 1e6, 'p': 1e-12, 'n': 1e-9, 'u': 1e-6, 'm': 1e-3}[m[2]]


# ----------------------------------------------------------------------------------------------
# Functional macro library
# ----------------------------------------------------------------------------------------------
def gate_sub(name, core):
    return f'''.subckt {name} A B C Y VP VN params: TD=5n VTH=0 HYS=.1 TDS=1
BTH th 0 V=if(VTH>0,VTH,.5*max(V(VP,VN),.1))
BA a0 0 V=V(A,VN)*.5/max(V(th),.05)
BB b0 0 V=V(B,VN)*.5/max(V(th),.05)
BC c0 0 V=V(C,VN)*.5/max(V(th),.05)
{core}
BY y0 VN V=if(V(VP,VN)>1.6,V(q)*V(VP,VN),0)
RY y0 Y 15
CA A VN 2p
CB B VN 2p
CC C VN 2p
.ends
'''


LIB = '''* Functional blocks 20261103: explicit behavioural approximations. Coverage of a part is NOT vendor validation.
.model SIMSW SW(Ron=1 Roff=1e12 Vt=.5 Vh=.05)
.model SIMOD SW(Ron=10 Roff=1e12 Vt=.5 Vh=.05)
.model SIMOD25 SW(Ron=25 Roff=1e12 Vt=.5 Vh=.05)
.model SIMCONTACT SW(Ron=.5 Roff=1e12 Vt=.5 Vh=.05)
.model SIMFORCE SW(Ron=.05 Roff=1e12 Vt=.5 Vh=.05)
.model SIMMCU SW(Ron=40 Roff=1e12 Vt=.5 Vh=.05)
.model SIMBTN SW(Ron=.1 Roff=1e12 Vt=.5 Vh=.05)
.model SIMD D(Is=2.5n N=1.75 Rs=.6 Cjo=2p Tt=4n Bv=100)
.model BAT54 D(Is=3e-8 N=1.1 Rs=1 Cjo=7.6p Tt=.1n Bv=30)
.model SIMMOS NMOS(Vto=1.1 Kp=8 Lambda=.01 Rd=.02 Rs=.02 Cgso=200p Cgdo=50p)
'''
LIB += gate_sub('SIM_AND3', 'AG a0 b0 c0 0 0 0 q 0 AND Vhigh=1 Ref=.5 Td={TD*TDS} Trise=1n')
LIB += gate_sub('SIM_OR3', 'AG a0 b0 c0 0 0 0 q 0 OR Vhigh=1 Ref=.5 Td={TD*TDS} Trise=1n')
LIB += gate_sub('SIM_INV', 'AG a0 0 0 0 0 0 qb 0 SCHMITT Vhigh=1 Vt=.5 Vh={max(HYS,.001)} Td={TD*TDS} Trise=1n'+chr(10)+'BQN q 0 V=1-V(qb)')
LIB += gate_sub('SIM_BUF', 'AG a0 0 0 0 0 0 q 0 SCHMITT Vhigh=1 Vt=.5 Vh={max(HYS,.001)} Td={TD*TDS} Trise=1n')
LIB += '''* 2-input XOR (LVC2G86): normalised inputs, delayed through a Schmitt buffer
.subckt SIM_XOR2 A B Y VP VN params: TD=4n TDS=1
BTH th 0 V=.5*max(V(VP,VN),.1)
BX x0 0 V=abs(if(V(A,VN)>V(th),1,0)-if(V(B,VN)>V(th),1,0))
AG x0 0 0 0 0 0 q 0 SCHMITT Vhigh=1 Vt=.5 Vh=.1 Td={TD*TDS} Trise=1n
BY y0 VN V=if(V(VP,VN)>1.6,V(q)*V(VP,VN),0)
RY y0 Y 15
CA A VN 2p
CB B VN 2p
.ends
* open-drain buffer (74LVC1G07): Y low when A low, high-Z otherwise
.subckt SIM_OD1 A Y VP VN params: TD=4n TDS=1
BTH th 0 V=.5*max(V(VP,VN),.1)
BA a0 0 V=V(A,VN)*.5/max(V(th),.05)
AG a0 0 0 0 0 0 q 0 SCHMITT Vhigh=1 Vt=.5 Vh=.1 Td={TD*TDS} Trise=1n
BL lo 0 V=if((V(VP,VN)>1.2)&(V(q)<.5),1,0)
SO Y VN lo 0 SIMOD25
CA A VN 2p
.ends
* rising-edge D flip-flop, active-low asynchronous clear (74LVC1G175). Ports follow the package pins.
.subckt SIM_FF CLK VN D Q VP CLR params: INIT=0 TD=4n TDS=1
BD d0 0 V=if(V(D,VN)>.5*V(VP,VN),1,0)
BC c0 0 V=if(V(CLK,VN)>.5*V(VP,VN),1,0)
BR r0 0 V=if((V(CLR,VN)<.5*V(VP,VN))|(V(VP,VN)<1.6),1,0)
AF d0 0 c0 0 r0 0 qi 0 DFLOP Vhigh=1 Ref=.5 Td={TD*TDS} Trise=1n IC={INIT}
BQ q0 VN V=V(qi)*max(V(VP,VN),0)
RQ q0 Q 12
CC CLK VN 2p
.ends
* dual D flip-flop half with async preset/clear active low (74HC74). Ports: CLK D PRE_N CLR_N Q QN VP VN
.subckt SIM_FF74 CLK D PRE_N CLR_N Q QN VP VN params: TD=15n TDS=1
BD d0 0 V=if(V(D,VN)>.5*V(VP,VN),1,0)
BC c0 0 V=if(V(CLK,VN)>.5*V(VP,VN),1,0)
BS s0 0 V=if((V(PRE_N,VN)<.5*V(VP,VN))&(V(VP,VN)>1.6)&(V(CLR_N,VN)>.5*V(VP,VN)),1,0)
BR r0 0 V=if((V(CLR_N,VN)<.5*V(VP,VN))|(V(VP,VN)<1.6),1,0)
AF d0 0 c0 s0 r0 0 qi 0 DFLOP Vhigh=1 Ref=.5 Td={TD*TDS} Trise=1n IC=0
BQ q0 VN V=V(qi)*max(V(VP,VN),0)
BQN qn0 VN V=if(V(VP,VN)>1.6,(1-V(qi))*V(VP,VN),0)
RQ q0 Q 25
RQN qn0 QN 25
CC CLK VN 2p
.ends
.subckt SIM_AND4 A B C D Y VP VN params: TD=15n TDS=1
BA a0 0 V=V(A,VN)/max(V(VP,VN),.1)
BB b0 0 V=V(B,VN)/max(V(VP,VN),.1)
BC c0 0 V=V(C,VN)/max(V(VP,VN),.1)
BD d0 0 V=V(D,VN)/max(V(VP,VN),.1)
AG a0 b0 c0 d0 0 0 q 0 AND Vhigh=1 Ref=.5 Td={TD*TDS} Trise=2n
BY y0 VN V=if(V(VP,VN)>1.6,V(q)*V(VP,VN),0)
RY y0 Y 15
.ends
.subckt SIM_NAND8 A B C D E F G H Y VP VN params: TD=10n TDS=1
BA a0 0 V=V(A,VN)/max(V(VP,VN),.1)
BB b0 0 V=V(B,VN)/max(V(VP,VN),.1)
BC c0 0 V=V(C,VN)/max(V(VP,VN),.1)
BD d0 0 V=V(D,VN)/max(V(VP,VN),.1)
BE e0 0 V=V(E,VN)/max(V(VP,VN),.1)
BF f0 0 V=V(F,VN)/max(V(VP,VN),.1)
BG g0 0 V=V(G,VN)/max(V(VP,VN),.1)
BH h0 0 V=V(H,VN)/max(V(VP,VN),.1)
AAB a0 b0 c0 d0 0 0 qab 0 AND Vhigh=1 Ref=.5 Td={TD*TDS} Trise=2n
ACD e0 f0 g0 h0 0 0 qcd 0 AND Vhigh=1 Ref=.5 Td={TD*TDS} Trise=2n
AN qab qcd 0 0 0 0 qa 0 AND Vhigh=1 Ref=.5 Td={TD*TDS} Trise=2n
BY y0 VN V=if(V(VP,VN)>1.6,(1-V(qa))*V(VP,VN),0)
RY y0 Y 15
.ends
.subckt SIM_AMP IP IM VP VN OUT params: AO=100k RO=50
BST out0 VN V=limit(AO*V(IP,IM),.005,max(V(VP,VN)-.005,.005))
ROUT out0 OUT {RO}
RDIFF IP IM 1T
CINP IP VN 3p
CINM IM VN 3p
.ends
* power stages
.subckt SIM_TSR VIN GND VOUT params: VSET=6.5 DROP=1
BR reg GND V=limit(VSET,0,max(V(VIN,GND)-DROP,0))
RO reg VOUT .3
.ends
.subckt SIM_LDO5 OUT FB PG EN VN IN EP params: VSET=5 DROP=.35
BRE reg VN V=if(V(EN,VN)>.9,limit(VSET,0,max(V(IN,VN)-DROP,0)),0)
RREG reg OUT .1
RPG PG VN 1T
RFB FB VN 1T
.ends
.subckt SIM_LDO33 IN VN OUT params: VSET=3.3 DROP=2
BRE reg VN V=limit(VSET,0,max(V(IN,VN)-DROP,0))
RREG reg OUT .1
.ends
.subckt SIM_REF IN OUT VN params: VOLT=2.5
BR out0 VN V=limit(VOLT,0,max(V(IN,VN)-.15,0))
RO out0 OUT .2
.ends
* TPS3808G01 (WSON pin order VDD SENSE CT MR GND RESET). CT: 215 nA to 1.23 V -> 5.7 ms/nF (datasheet 1.03 s at 180 nF).
.subckt SIM_3808 VDD SENSE CT MR GND RESET params: VIT=.405 TSC=1 SDELAY=20u
AES SENSE GND 0 0 0 0 sok 0 SCHMITT Vhigh=1 Vt={VIT*1.005} Vh={VIT*.005} Td={SDELAY} Trise=10n
BVALID good 0 V=if((V(sok)>.5)&(V(MR,GND)>.5*V(VDD,GND))&(V(VDD,GND)>1.5),1,0)
BCH GND CT I=if(V(good)>.5,215n*TSC*limit((1.3-V(CT,GND))/.02,0,1),0)
BDIS dis 0 V=1-V(good)
SD CT GND dis 0 SIMSW
RLEAK CT GND 1T
BFAIL fail 0 V=if((V(good)<.5)|(V(CT,GND)<1.23),1,0)
SO RESET GND fail 0 SIMOD
.ends
* TPS3702AX33: UV/OV thresholds -2 %/+2 % of 3.3 V on SENSE (datasheet-fixed option), 19 us delay (assumption, old macro)
.subckt SIM_3702 UV VN SENSE SET VP OV
AEUV SENSE VN 0 0 0 0 uvok 0 SCHMITT Vhigh=1 Vt=3.243 Vh=.009 Td=19u Trise=10n
AEOV SENSE VN 0 0 0 0 ovhi 0 SCHMITT Vhigh=1 Vt=3.357 Vh=.009 Td=19u Trise=10n
BU lu 0 V=if((V(uvok)<.5)&(V(VP,VN)>1.8),1,0)
BO lo 0 V=if((V(ovhi)>.5)&(V(VP,VN)>1.8),1,0)
S1 UV VN lu 0 SIMOD
S2 OV VN lo 0 SIMOD
.ends
.subckt SIM_3700 UA VN INA INB VP UB
AEUV INA VN 0 0 0 0 uvok 0 SCHMITT Vhigh=1 Vt=.39725 Vh=.00275 Td=18u Trise=10n
AEOV INB VN 0 0 0 0 ovhi 0 SCHMITT Vhigh=1 Vt=.39725 Vh=.00275 Td=18u Trise=10n
BU lu 0 V=if((V(uvok)<.5)&(V(VP,VN)>1.8),1,0)
BO lo 0 V=if((V(ovhi)>.5)&(V(VP,VN)>1.8),1,0)
S1 UA VN lu 0 SIMOD
S2 UB VN lo 0 SIMOD
.ends
* TPS3430, SET0=SET1=1, CWD=10k to VDD (tWDL 1.85 ms, tWDU 11 ms), CRST=10k (tRST 10 ms).  WDI = falling edges.
* Ports follow package pins: VDD1 CWD SET0 CRST GND SET1 WDI WDO NC VDD2 EP
.subckt SIM_WD VDD1 CWD SET0 CRST GND SET1 WDI WDO NC VDD2 EP params: TWDL=1.85m TWDU=11m TRST=10m
BN n 0 V=if(V(WDI,GND)>.5*V(VDD1,GND),1,0)
AD n 0 0 0 0 0 nd 0 SCHMITT Vhigh=1 Vt=.5 Vh=.1 Td=50n Trise=1n
BE edge 0 V=if((V(nd)>.5)&(V(n)<.5),1,0)
BT now 0 V=time
* TF: time of last fault / power-up; T0: start of the current window
BRS inres 0 V=if(((time-V(TF))<TRST)|(V(VDD1,GND)<1.6),1,0)
BAGE age 0 V=time-V(T0)
BED ed 0 V=if(V(age)<TWDL,1,0)
AE ed 0 edge 0 0 0 early 0 DFLOP Vhigh=1 Ref=.5 Td=1n Trise=1n IC=0
BVIOL viol 0 V=if((V(edge)>.5)&(V(early)>.5)&(V(inres)<.5),1,0)
BTO tout 0 V=if((V(age)>TWDU)&(V(inres)<.5),1,0)
BFC fc 0 V=if((V(viol)>.5)|(V(tout)>.5)|(V(VDD1,GND)<1.6),1,0)
SF TF now fc 0 SIMMEM
CF TF 0 1n IC=0
BS0 s0 0 V=if((V(inres)>.5)|((V(edge)>.5)&(V(early)<.5)),1,0)
S0 T0 now s0 0 SIMMEM
C0 T0 0 1n IC=0
SO WDO GND inres 0 SIMOD
.model SIMMEM SW(Ron=1 Roff=1e15 Vt=.5 Vh=.05)
.ends
* Finder 34.81 solid-state relay: 500 ohm input proxy, threshold 3.5 V (assumption), contact delay 1 ms (assumption)
.subckt SIM_SSR A1 A2 P11 P14 params: TON=1m TOFF=1m
RIN A1 A2 500
BC coil 0 V=if(V(A1,A2)>3.5,1,0)
BCON contact 0 V=if(V(coil)>.5,delay(V(coil),TON),delay(V(coil),TOFF))
SOUT P11 P14 contact 0 SIMCONTACT
.ends
* ADL5511 behavioural RMS detector (NO vendor model; 0.2-2 MHz behaviour is an ASSUMPTION): Vout=OFF+K*Vrms(RFIN), first-order filter on FLT4
.subckt SIM_ADL F3 RF F1 EN VN NC6 NC7 NC8 EREF ENV RMS NC12 NC13 F4 VP F2 EP params: K=2 OFF=.023
RRF RF VN 250
BPOW pwr VP V=V(RF,VN)*V(RF,VN)
RFILT pwr F4 400
R1 F1 VN 1T
R2 F2 VP 400
R3 F3 VP 250
BR ro VN V=if((V(EN,VN)>3.0)&(V(VP,VN)>4.5),limit(OFF+K*sqrt(max(V(F4,VP),0)),0,3.8),0)
RR ro RMS 100
RSH RMS VN 10k
BE EREF VN V=1.1
BV ENV VN V=1.1
IQ VP VN 21.5m
.ends
* TMUX1136: SEL=0 -> SxB to Dx ; SEL=1 -> SxA to Dx (datasheet Table 7-1). Ports: SEL1 S1A S1B D1 SEL2 S2A S2B D2 VDD GND (package order differs: see instance)
.subckt SIM_TMUX SELA SA SB D VDD GND params: RON=2
BS sel 0 V=if(V(SELA,GND)>1.2,1,0)
BSA ca 0 V=if(V(VDD,GND)>1.08,V(sel),0)
BSB cb 0 V=if(V(VDD,GND)>1.08,1-V(sel),0)
.model SIMTMUX SW(Ron=2 Roff=1e12 Vt=.5 Vh=.05)
S1 SA D ca 0 SIMTMUX
S2 SB D cb 0 SIMTMUX
CSD D GND 20p
CSA SA GND 10p
CSB SB GND 10p
RSEL SELA GND 1T
.ends
'''


def shift_subckt(name, bits, fall=False):
    s = [f'.subckt {name} CS SCK SDI VP VN ' + ' '.join('Q' + str(i) for i in range(bits)),
         'BC c0 0 V=if(V(CS,VN)<.5*V(VP,VN),' + ('1-' if fall else '') + 'V(SCK,VN)/max(V(VP,VN),.1),0)',
         'BD d0 0 V=if(V(SDI,VN)>.5*V(VP,VN),1,0)']
    for i in range(bits):
        s.append(f'A{i} ' + ('d0' if i == 0 else f'Q{i-1}') + f' 0 c0 0 0 0 Q{i} 0 DFLOP Vhigh=1 Ref=.5 Td=1n Trise=1n IC=0')
    return '\n'.join(s + ['.ends']) + '\n'


def daccore():
    s = ['.subckt SIM_DAC80504 REF O0 O1 O2 O3 VN VP GAIN RSTSEL REFDIV LDAC CS SCK SDI SDO VIO EP',
         'XSHIFT CS SCK SDI VIO VN ' + ' '.join('q' + str(i) for i in range(24)) + ' SHIFT24',
         'BCS cs0 0 V=V(CS,VN)/max(V(VIO,VN),.1)',
         'BREF re0 VN V=if(V(VP,VN)>2.7,2.5,0)', 'RREF re0 REF .2',
         'BADDR addr 0 V=' + '+'.join(f'{2**i}*V(q{i+16})' for i in range(8))]
    for ch in range(4):
        s.append(f'BCLK{ch} k{ch} 0 V=if(abs(V(addr)-{8+ch})<.2,V(cs0),0)')
        for bit in range(16):
            s.append(f'A{ch}_{bit} q{bit} 0 k{ch} 0 0 0 d{ch}_{bit} 0 DFLOP Vhigh=1 Ref=.5 Td=1n Trise=1n IC=0')
        s.append(f'BV{ch} v{ch} 0 V=' + '+'.join(f'{2**i}*V(d{ch}_{i})' for i in range(16)))
        s += [f'BO{ch} o{ch} VN V=if(V(VP,VN)>2.7,limit(V(REF,VN)*V(v{ch})/65536,0,max(V(VP,VN)-.1,0)),0)', f'RO{ch} o{ch} O{ch} 1']
    s += ['RSDO SDO VN 1T', '.ends']
    return '\n'.join(s) + '\n'


LIB += '''* Wrapper around the TI TLV3501 core: core supply clamped >=3 V so the vendor POR chatter does not break cold-start transients;
* output forced low below 2.3 V supply. Identical to the vendor core when V+ >= 3 V.
.subckt SIM_TLV IP IM VP VN OUT
BVC vci VN V=max(V(VP,VN),3.0)
XC IP IM VN vci VN core TLV3501_TLV3501
RCORE core VN 1Meg
BOUT o0 VN V=if(V(VP,VN)>2.3,V(core,VN)*min(V(VP,VN)/V(vci,VN),1),0)
ROUT o0 OUT 15
.ends
'''
LIB += '\n* TPS259630 functional approximation. NO supplier model, no thermal/single-fault qualification.\n.subckt SIM_EFUSE GN DV EN VI VO FL IL OV EP params: ILIMIT=.4 OVTH=1.2 DELAY=1.3u\nAUV VI GN 0 0 0 0 uv GN SCHMITT Vhigh=1 Vt=2.6 Vh=.1 Trise=10n\nAEN EN GN 0 0 0 0 enok GN SCHMITT Vhigh=1 Vt=1.15 Vh=.05 Trise=10n\nAOV OV GN 0 0 0 0 ovbad GN SCHMITT Vhigh=1 Vt=1.15 Vh=.05 Trise=10n\nBOK ok0 GN V=V(uv,GN)*V(enok,GN)*(1-V(ovbad,GN))\nRDELAY ok0 ok 1.875k\nCDELAY ok GN 1n\nBDVD GN DV I=if(V(ok,GN)>.5,2.11u*max(0,1-20.93*V(DV,GN)/max(V(VI,GN),.1)),-V(DV,GN)/1000)\nRDV DV GN 1G\nBPASS VI VO I=if(V(ok,GN)>.5,limit((min(V(VI,GN),max(0,20.93*V(DV,GN)))-V(VO,GN))/.1,0,ILIMIT),0)\nDBODY VO VI EFBODY\nBFAULT FL GN I=if(V(ok,GN)<.5,V(FL,GN)/10,0)\nRIL IL GN 1G\n.ends SIM_EFUSE\n.model EFBODY D(Is=1p Rs=.2)\n'
LIB += shift_subckt('SHIFT24', 24, True) + daccore()
(OUT / 'models/functional_20261103.lib').write_text(LIB, encoding='ascii')

# ----------------------------------------------------------------------------------------------
# Board include
# ----------------------------------------------------------------------------------------------
cover = []


def add(lines, ref, ls, kind, limits=''):
    c = comps[ref]
    lines.append(f'* {ref}: {c.findtext("value")} | {kind}')
    lines.extend(ls if isinstance(ls, list) else [ls])
    cover.append(dict(reference=ref, value=c.findtext('value'), model=kind, limits=limits))


def vset_ldo5():
    r1 = valnum(value(comps['R138']))
    r2 = valnum(value(comps['R139']))
    return 1.24 * (1 + r1 / r2)


def board():
    L = ['* Auto-generated from output/audit_20261103/net6.xml by hardware/tools/build_full_card_spice_20261103.py. Do not edit.']
    for ref, c in comps.items():
        v = c.findtext('value')
        if ref.startswith('RV'):
            add(L, ref, f'{ref} {N(ref,1)} {N(ref,2)} 500', 'trimmer at mid-travel (500 ohm), wiper tied to pin 2', 'nominal; real trimmer adjusts 0-1k')
        elif ref.startswith('R'):
            add(L, ref, f'{ref} {N(ref,1)} {N(ref,2)} {value(c)}', 'passive', 'nominal value, no tolerance/parasitics')
        elif ref.startswith('C'):
            add(L, ref, f'{ref} {N(ref,1)} {N(ref,2)} {value(c)}', 'passive', 'ideal capacitor')
        elif ref.startswith(('J', 'TP', 'H')):
            add(L, ref, [], 'terminal/mechanical', 'node identities only; stimuli attach to the nets')
        elif ref == 'SW1':
            add(L, ref, f'S{ref} {N(ref,1)} {N(ref,2)} SW1_CMD 0 SIMBTN', 'ideal push button', 'no bounce')
        elif ref == 'SW2':
            add(L, ref, f'S{ref} {N(ref,1)} {N(ref,2)} SW2_CMD 0 SIMBTN', 'ideal push button', 'no bounce')
        elif ref in ('D1', 'D2'):
            add(L, ref, f'{ref} {N(ref,2)} {N(ref,1)} SIMD', 'generic switching diode', '1N4148WS parameters not vendor')
        elif ref == 'D3':
            add(L, ref, f'{ref} {N(ref,2)} {N(ref,1)} BAT54', 'generic BAT54-like Schottky', 'Is/N/Rs fitted to typical Vf only')
        elif ref == 'Q1':
            add(L, ref, f'MQ1 {N(ref,3)} {N(ref,1)} {N(ref,2)} {N(ref,2)} SIMMOS', 'generic NMOS', 'DMN3404L-7 not vendor model')
        elif ref in ('U83','U84','U85'):
            lr={'U83':2050,'U84':2320,'U85':7870}[ref]
            add(L,ref,X(ref,range(1,10),'SIM_EFUSE',f'ILIMIT={903/lr+.0112:.9f}'),'functional eFuse','Not a vendor model; nominal OVLO/dVdt/current limit; no thermal or guaranteed delay')
        elif ref == 'U1':
            add(L, ref, X(ref, [1, 2, 3], 'SIM_LDO33', 'VSET=3.3 DROP=2'), 'functional 3.3 V regulator', 'dropout 2 V assumed; no loop/thermal')
        elif ref == 'U7':
            add(L, ref, X(ref, range(1, 8), 'SIM_LDO5', f'VSET={vset_ldo5():.5f} DROP=.35'), 'functional LDO', 'Vset=1.24*(1+R138/R139) assumed Vfb')
        elif ref == 'U80':
            add(L, ref, X(ref, [1, 2, 3], 'SIM_TSR', 'VSET=6.5 DROP=1'), 'functional 6.5 V converter', 'ideal step-down, 1 V dropout, no UVLO/soft-start')
        elif ref in ('U8', 'U9'):
            add(L, ref, X(ref, range(1, 18), 'SIM_ADL'), 'behavioural RMS detector', 'NO ADL5511 model; low-frequency behaviour assumed')
        elif ref in ('U12', 'U32'):
            add(L, ref, X(ref, [3, 2, 6, 7, 4], 'OPA810_OPA810'), 'TI OPA810 vendor model', 'vendor model (SBOMB73)')
        elif ref in ('U13', 'U14', 'U33'):
            ls = []
            for suffix, ip, im, op in (('A', 1, 2, 7), ('B', 3, 4, 6)):
                ls.append(f'X{ref}{suffix} {N(ref,ip)} {N(ref,im)} {N(ref,8)} {N(ref,5)} {N(ref,op)} SIM_TLV')
            add(L, ref, ls, 'TI TLV3501 vendor model used as TLV3502 stand-in', 'TLV3502 has no SPICE model here; 4.5 ns / 6 mV hysteresis similar')
        elif ref in ('U38', 'U30'):
            add(L, ref, X(ref, [1, 2, 3], 'SIM_REF', f'VOLT={2.5 if ref=="U38" else 3}'), 'functional reference', 'ideal, no tolerance')
        elif ref in ('U18', 'U44', 'U45'):
            add(L, ref, X(ref, range(1, 7), 'SIM_3808', 'TSC={TSC}'), 'functional TPS3808G01 supervisor', 'CT delay from datasheet slope (5.7 ms/nF); 20 us sense filter')
        elif ref in ('U63', 'U64'):
            add(L, ref, X(ref, range(1, 7), 'SIM_3702'), 'functional TPS3702AX33', 'thresholds nominal +-2 %, 19 us delay')
        elif ref == 'U65':
            add(L, ref, X(ref, range(1, 7), 'SIM_3700'), 'functional TPS3700', 'nominal 0.4 V thresholds')
        elif ref == 'U43':
            add(L, ref, X(ref, range(1, 12), 'SIM_WD', 'TWDL={TWDL} TWDU={TWDU} TRST=10m'), 'functional TPS3430 window watchdog', 'datasheet nominal window 1.85-11 ms, tRST 10 ms')
        elif ref == 'U46':
            add(L, ref, [f'XU46 {N(ref,1)} {N(ref,2)} {N(ref,3)} {N(ref,4)} U46_VP {N(ref,6)} LTC6993-2', f'RU46VP {N(ref,5)} U46_VP 1'],
                'ADI/LTspice LTC6993-2 vendor model', 'vendor encrypted model; 1 ohm in V+ added for LTspice convergence (uic); model ignores triggers ~5.5 ms after power-up')
        elif ref == 'U58':
            add(L, ref, X(ref, [1, 2, 3, 4, 5, 6], 'SIM_FF', 'INIT=0 TDS={TDS}'), 'functional 74LVC1G175', 'nominal delay')
        elif ref == 'U78':
            add(L, ref, [f'XU78A {N(ref,3)} {N(ref,2)} {N(ref,4)} {N(ref,1)} {N(ref,5)} {N(ref,6)} {N(ref,14)} {N(ref,7)} SIM_FF74 TDS={{TDS}}',
                         f'XU78B {N(ref,11)} {N(ref,12)} {N(ref,10)} {N(ref,13)} {N(ref,9)} {N(ref,8)} {N(ref,14)} {N(ref,7)} SIM_FF74 TDS={{TDS}}'],
                'functional 74HC74 x2', 'nominal delay')
        elif ref == 'U79':
            add(L, ref, [f'XU79A {N(ref,1)} {N(ref,2)} {N(ref,7)} {N(ref,8)} {N(ref,4)} SIM_XOR2 TDS={{TDS}}',
                         f'XU79B {N(ref,5)} {N(ref,6)} {N(ref,3)} {N(ref,8)} {N(ref,4)} SIM_XOR2 TDS={{TDS}}'],
                'functional LVC2G86', 'nominal delay')
        elif ref == 'U77':
            # package pins: 1 SEL1 2 S1A 3 GND 4 S2A 5 SEL2 6 D2 7 S2B 8 VDD 9 S1B 10 D1
            add(L, ref, [f'XU77A {N(ref,1)} {N(ref,2)} {N(ref,9)} {N(ref,10)} {N(ref,8)} {N(ref,3)} SIM_TMUX',
                         f'XU77B {N(ref,5)} {N(ref,4)} {N(ref,7)} {N(ref,6)} {N(ref,8)} {N(ref,3)} SIM_TMUX'],
                'functional TMUX1136 (Ron 2 ohm + caps)', 'polarity per datasheet Table 7-1; no charge injection/leakage')
        elif ref == 'U81':
            add(L, ref, f'XU81 {N(ref,2)} {N(ref,4)} {N(ref,5)} {N(ref,3)} SIM_OD1 TDS={{TDS}}', 'functional 74LVC1G07', 'nominal delay, Ron 25 ohm')
        elif ref in ('U4', 'U5'):
            add(L, ref, X(ref, ['A1', 'A2', '11', '14'], 'SIM_SSR'), 'functional Finder 34.81 SSR', 'input threshold 3.5 V and 1 ms contact delay are assumptions')
        elif ref == 'U17':
            add(L, ref, X(ref, range(1, 18), 'SIM_DAC80504'), 'functional DAC80504 with real SPI receiver', 'async update at CS rising edge; no glitch/settling')
        elif ref == 'U28':
            add(L, ref, [f'C{ref}{i} {N(ref,i)} {N(ref,14)} 7p' for i in range(1, 9)] + [f'R{ref}D {N(ref,12)} {N(ref,9)} 1T'],
                'input capacitance only (no ADC behaviour)', 'MCP3208 conversions not simulated')
        elif ref == 'U29':
            add(L, ref, [f'XU29{o} {N(ref,ip)} {N(ref,im)} {N(ref,4)} {N(ref,11)} {N(ref,o)} SIM_AMP' for ip, im, o in [(3, 2, 1), (5, 6, 7), (10, 9, 8), (12, 13, 14)]],
                'functional MCP6004', 'static finite-gain amplifiers')
        elif ref == 'U74':
            add(L, ref, X(ref, [1, 2, 3, 4, 5, 6, 11, 12, 8, 14, 7], 'SIM_NAND8', 'TDS={TDS}'), 'functional 8-input NAND', 'nominal 10 ns')
        elif ref == 'U75':
            add(L, ref, ['XU75A ' + ' '.join(N(ref, p) for p in [1, 2, 4, 5, 6, 14, 7]) + ' SIM_AND4 TDS={TDS}',
                         'XU75B ' + ' '.join(N(ref, p) for p in [9, 10, 12, 13, 8, 14, 7]) + ' SIM_AND4 TDS={TDS}'], 'functional dual 4-AND HC21', 'nominal 15 ns')
        elif ref in ('U47', 'U76'):
            fam = 'TD=4n' if ref == 'U76' else 'TD=12n'
            ls = []
            for ins, out in (([1, 2], 3), ([4, 5], 6), ([9, 10], 8), ([12, 13], 11)):
                if ref == 'U47' and out in (8, 11):
                    continue
                ls.append(f'X{ref}_{out} ' + ' '.join(N(ref, p) for p in ins + [7, out, 14, 7]) + f' SIM_OR3 {fam} TDS={{TDS}}')
            add(L, ref, ls, 'functional OR gates', 'U76 LVC 4 ns, U47 HC 12 ns nominal')
        elif ref == 'U53':
            ls = [f'XU53_{o} {N(ref,i)} {N(ref,7)} {N(ref,7)} {N(ref,o)} {N(ref,14)} {N(ref,7)} SIM_INV TD=14n HYS=.15 TDS={{TDS}}'
                  for i, o in [(1, 2), (3, 4), (5, 6), (9, 8), (11, 10), (13, 12)]]
            add(L, ref, ls, 'functional HC14 Schmitt inverters', 'thresholds 0.35/0.65 VCC assumed; 14 ns nominal')
        elif ref == 'U66':
            add(L, ref, f'XU66 {N(ref,2)} {N(ref,3)} {N(ref,3)} {N(ref,4)} {N(ref,5)} {N(ref,3)} SIM_INV TD=5n HYS=.1 VTH=1.6 TDS={{TDS}}', 'functional AHCT1G14', 'Vt 1.6 V assumed')
        elif ref == 'U27':
            add(L, ref, f'XU27 {N(ref,1)} {N(ref,2)} {N(ref,5)} {N(ref,4)} {N(ref,5)} {N(ref,3)} SIM_AND3 TD=5n VTH=1.6 TDS={{TDS}}', 'functional AHCT1G08 (GATE driver)', 'Vt 1.6 V, 5 ns nominal')
        elif ref == 'U82':
            add(L, ref, [f'XU82A {N(ref,1)} {N(ref,2)} {N(ref,2)} {N(ref,6)} {N(ref,5)} {N(ref,2)} SIM_INV TD=4n HYS=.15 TDS={{TDS}}',
                         f'XU82B {N(ref,3)} {N(ref,2)} {N(ref,2)} {N(ref,4)} {N(ref,5)} {N(ref,2)} SIM_INV TD=4n HYS=.15 TDS={{TDS}}'], 'functional LVC2G04 inverters (ACT readback)', 'nominal')
        elif ref == 'U31':
            add(L, ref, [f'XU31A {N(ref,1)} {N(ref,2)} {N(ref,2)} {N(ref,6)} {N(ref,5)} {N(ref,2)} SIM_BUF TD=4n HYS=.15 TDS={{TDS}}',
                         f'XU31B {N(ref,3)} {N(ref,2)} {N(ref,2)} {N(ref,4)} {N(ref,5)} {N(ref,2)} SIM_BUF TD=4n HYS=.15 TDS={{TDS}}'], 'functional LVC2G17 Schmitt buffers', 'nominal')
        else:
            raise ValueError((ref, v))
    L.append('* load models for rails (lumped assumptions)')
    L.append('RLOAD3V3 V3V3 0 {R3V3LOAD}')
    L.append('RLOAD5V V5 0 {R5VLOAD}')
    assert len(cover) == len(comps)
    return '\n'.join(L) + '\n'


(OUT / 'board.inc').write_text(board(), encoding='ascii')
(OUT / 'coverage.json').write_text(json.dumps(dict(source=str(NETXML.relative_to(ROOT)), sha256=hashlib.sha256(NETXML.read_bytes()).hexdigest(),
                                                   component_count=len(comps), coverage=cover, node_map=mapping), indent=1, ensure_ascii=False), encoding='utf8')
print('components', len(comps), 'nodes', len(mapping))
