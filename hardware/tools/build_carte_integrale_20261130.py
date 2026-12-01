"""Export current KiCad topology to visible LTspice sheets and traceable functional models.
Run after kicad-cli sch export netlist --format kicadxml to carte_actuelle/source_netlist.xml.
No vendor fidelity is claimed for newly added functional models.
"""
from pathlib import Path
import re, json, hashlib, csv, math, argparse
ROOT = Path(__file__).resolve().parents[2]
args=argparse.ArgumentParser();args.add_argument('--functional',action='store_true');options=args.parse_args()
OUT = ROOT/'hardware/simulation/ltspice/carte_integrale_20261130'
OUT.mkdir(parents=True,exist_ok=True)
if options.functional:
    import shutil
    shutil.copytree(ROOT/'hardware/simulation/ltspice/carte_actuelle/models',OUT/'models',dirs_exist_ok=True)
# Reuse the existing project's reviewed translation rules without running its old output paths.
src=(ROOT/'hardware/tools/build_preroute_spice_20261103.py').read_text()
src=src.replace("OUT = ROOT / 'hardware/simulation/ltspice/preroute_20261103'", 'OUT = ROOT / '+repr(OUT.relative_to(ROOT).as_posix()))
src=src.replace("NETXML = ROOT / 'output/guide_actuel/netlist.xml'", "NETXML = OUT / 'source_netlist.xml'")
src=src[:src.index("(OUT / 'board.inc').write_text(board()")]
src=src.replace("lr={'U83':2050,'U84':2320,'U85':7870}[ref]","lr=valnum(value(comps[{'U83':'R167','U84':'R170','U85':'R173'}[ref]]))")
src=src.replace("'VSET=3.3 DROP=2'","'VSET=3.3 DROP=.35'")
src=src.replace("X(ref, ['A1', 'A2', '11', '14'], 'SIM_SSR')","X(ref, ['A1', 'A2', '11', '14'], 'SIM_PHOTOMOS', 'RON=.1')")
extra='''        elif ref in ('D14','D15','D16','D17'):
            add(L,ref,f'{ref} {N(ref,2)} {N(ref,1)} DLEDX','generic LED','Vf about 2 V at 10 mA')
        elif ref == 'U104':
            add(L,ref,X(ref,[1,3,6,4,5,2],'SIM_AND3','TD=4n TDS={TDS}'),'functional 74LVC1G11 (3-input AND)','nominal delay')
        elif ref == 'U106':
            add(L,ref,X(ref,[1,2,3,4],'SIM_PHOTOMOS','RON=.5'),'functional AQY212GS PhotoMOS','LED threshold 2 mA / 0.5 mA and 0.7 ms / 0.05 ms switching assumed from the datasheet typical values')
        elif ref == 'U107':
            ls=[f'XU107_{o} {N(ref,i)} {N(ref,7)} {N(ref,7)} {N(ref,o)} {N(ref,14)} {N(ref,7)} SIM_INV TD=8n HYS=.4 VTH=1.6 TDS={{TDS}}' for i,o in [(1,2),(3,4),(5,6),(9,8)]]
            add(L,ref,ls,'functional AHCT14 Schmitt inverters (LED drivers)','Vt 1.6 V assumed; unused inputs on GND')
        elif ref == 'F1':
            add(L,ref,f'RF1 {N(ref,1)} {N(ref,2)} .15','PTC cold resistance assumption','No thermal trip model')
        elif ref == 'Q6':
            add(L,ref,f'MQ6 {N(ref,3)} {N(ref,1)} {N(ref,2)} {N(ref,2)} GENERIC_PMOS','generic reverse polarity PMOS','No vendor model')
        elif ref.startswith('Q'):
            add(L,ref,f'M{ref} {N(ref,2)} {N(ref,1)} {N(ref,3)} GENERIC_HV','generic VDMOS','No avalanche/thermal/SOA validation')
        elif ref.startswith('D'):
            model='BAT54' if v.startswith('BAT54') else 'DZ18' if '18' in v else 'DZ15' if ('15' in v) else 'SIMD'
            ls=f'{ref} {N(ref,2)} {N(ref,1)} {model}'
            if ref=='D4': ls=[f'D4A {N(ref,1)} D4MID DTVS',f'D4B {N(ref,2)} D4MID DTVS']
            add(L,ref,ls,'generic diode / zener / TVS','Nominal approximation; no pulse-energy rating')
        elif ref in ('U86','U89','U99'):
            add(L,ref,X(ref,range(1,9),'SIM_ISODRV'),'behavioural isolated gate driver','75 ns typical; nominal UVLO 9.1/8.4 V, logic 3.1 V; reflects delivered gate energy + assumed 1.8mA VH/1.3mA logic; no CMTI/clamp dynamics')
        elif ref in ('U87','U90','U100'):
            add(L,ref,X(ref,[1,2,5,7],'SIM_ISODCDC'),'behavioural isolated DC/DC','15 V ideal transfer; 80% efficiency assumed; no start-up/inrush accuracy')
        elif ref in ('U88','U91','U102'):
            add(L,ref,X(ref,[1,2,3,4],'SIM_OPTO'),'behavioural TLP291','CTR .7 assumed; 3 us pole; not vendor model')
        elif ref in ('U92','U101','U103','U93','U94','U98','U95','U96','U97'):
            if ref in ('U95','U96') and '1G86' in v:
                add(L,ref,X(ref,[1,2,4,5,3],'SIM_XOR2','TD=4n TDS={TDS}'),'functional LVC XOR','Checks both ON and OFF feedback states; nominal propagation only')
                continue
            if ref in ('U95','U96','U97'):
                kind='SIM_AND3' if ref=='U97' else 'SIM_OR3'
                pins=[1,2,5 if ref=='U97' else 3,4,5,3]
            else:
                kind='SIM_INV' if ref in ('U92','U101','U103') else 'SIM_BUF'
                pins=[2,3,3,4,5,3]
            add(L,ref,X(ref,pins,kind,'TD=4n HYS=.1 TDS={TDS}'),'functional LVC logic','Assumed Schmitt thresholds/delay')
'''
src=src.replace("        else:\n            raise ValueError((ref, v))",extra+"        else:\n            raise ValueError((ref, v))")
# DNP must remain visible but must not conduct.
src=src.replace("        if ref.startswith('RV'):","        if c.find('property[@name=\"dnp\"]') is not None:\n            add(L,ref,[], 'DNP', 'Not populated in current KiCad')\n        elif ref.startswith('RV'):")
ns={'__file__':str(Path(__file__).resolve())}
exec(compile(src,'existing_translator_adapted','exec'),ns)
if options.functional:
    lib=ns['LIB']
    lib=lib.replace('if(V(EN,VN)>.9,limit(VSET,0,max(V(IN,VN)-DROP,0)),0)',
        'limit((V(EN,VN)-.7)/.4,0,1)*limit((V(IN,VN)-2.09)/.26,0,1)*limit(VSET,0,max(V(IN,VN)-DROP,0))')
    lib=lib.replace('RREG reg OUT .1\nRPG','RREG reg OUT .1\nBINPUT IN VN I=max(-I(BRE),0)+2u*limit(V(IN,VN),0,1)\nRPG')
    lib=lib.replace('RREG reg OUT .1\n.ends','RREG reg OUT .1\nBINPUT IN VN I=max(-I(BRE),0)+3m*limit(V(IN,VN),0,1)\n.ends')
    lib=lib.replace('RO reg VOUT .3\n.ends','RO reg VOUT .3\nBINPUT VIN GND I=max(-V(reg,GND)*I(BR),0)/max(.85*V(VIN,GND),.1)+5m*limit(V(VIN,GND),0,1)\n.ends')
    lib=lib.replace('BFAULT FL GN I=if(V(ok,GN)<.5,V(FL,GN)/10,0)','BFAULT FL GN I=if(V(ovbad,GN)>.5,V(FL,GN)/10,0)')
    lib=lib.replace('IQ VP VN 21.5m','BIQ VP VN I=21.5m*limit(V(VP,VN),0,1)')
    lib=lib.replace('limit(AO*V(IP,IM),.005,max(V(VP,VN)-.005,.005))','limit(AO*V(IP,IM),0,max(V(VP,VN)-.005,0))')
    start=lib.index('.subckt SIM_TLV ');end=lib.index('.ends',start)+len('.ends')
    lib=lib[:start]+'''* Functional comparator for system timing only. Not the supplier RF model.
.subckt SIM_TLV IP IM VP VN OUT
AE IP IM 0 0 0 0 q 0 SCHMITT Vhigh=1 Vt=0 Vh=3m Td=4.5n Trise=2n
BO o0 VN V=V(q)*max(V(VP,VN),0)*limit((V(VP,VN)-2.3)/.4,0,1)
RO o0 OUT 20
BIQ VP VN I=3.2m*limit(V(VP,VN),0,1)
.ends'''+lib[end:]
    # The model enforces the part's logic role; HOLD is an explicit unqualified parameter.
    lib+='''
.subckt SYS_MONO OUT GND TRIG DIV VDD SET params: HOLD=10u
BC trig0 0 V=if(V(TRIG,GND)>1.65,1,0)
BT now 0 V=time
SSTAMP last now trig0 0 SIMSW
CLAST last 0 1n IC=-1
BOUT OUT GND V=if((time-V(last)<HOLD)&(V(VDD,GND)>2.7),V(VDD,GND),0)
RSET SET GND 1T
RDIV DIV GND 1T
.ends
'''
    ns['LIB']=lib
    # Only the full-system functional mode replaces OPA810 and the encrypted monostable.
    srcboard=ns['board'].__code__
    rawadd=ns['add']
    def add_functional(lines,ref,ls,kind,limits=''):
        if ref in ('U12','U32'):
            ls=ns['X'](ref,[3,2,7,4,6],'SIM_AMP');kind='system-level functional OPA810';limits='No supplier frequency/noise fidelity'
        elif ref=='U46':
            ls=ns['X'](ref,[6,2,1,4,5,3],'SYS_MONO');kind='system-level retriggerable presence detector';limits='HOLD=10us assumption, not qualification'
        rawadd(lines,ref,ls,kind,limits)
    ns['add']=add_functional
ns['LIB']+='''
.model GENERIC_PMOS PMOS(Vto=-1.5 Kp=8 Rd=.05 Rs=.05)
.model DLEDX D(Is=1e-18 N=1.9 Rs=4 Cjo=20p)
.model LEDPM D(Is=1e-16 N=1.7 Rs=10)
.model SWPM SW(Ron=.1 Roff=1G Vt=.5 Vh=.1)
.subckt SIM_PHOTOMOS A K D1 D2 params: RON=.1 TON=700u TOFF=50u IFON=2m IFOFF=.5m
DLED A K LEDPM
BS sense 0 V=max(I(DLED),0)
ASTATE sense 0 0 0 0 0 st 0 SCHMITT Vhigh=1 Vt={(IFON+IFOFF)/2} Vh={(IFON-IFOFF)/2} Trise=1u
BON on 0 V=min(V(st),delay(V(st),TON))
BOFF ctl 0 V=max(V(on),delay(V(on),TOFF))
SMAIN D1 D2 ctl 0 SWPM
RSC ctl 0 1T
.ends

.model GENERIC_HV VDMOS(Vto=3.2 Kp=.45 Rd=.06 Rs=.03 Rg=1.5 Cgs=450p Cgdmax=250p Cgdmin=3p Cjo=1n)
.model DZ18 D(BV=18 IBV=1m Rs=2)
.model DZ15 D(BV=15 IBV=1m Rs=2)
.model DTVS D(BV=189 IBV=1m Rs=7 Cjo=120p)
.subckt SIM_ISODRV VDD IP IM GN VH OUT CLAMP ISO params: UVON=9.1 UVOFF=8.4
BVH sensed 0 V=V(VH,ISO)
AUV sensed 0 0 0 0 0 uvok 0 SCHMITT Vhigh=1 Vt={(UVON+UVOFF)/2} Vh={(UVON-UVOFF)/2} Trise=1n
BCTL ctl 0 V=if((V(VDD,GN)>3.1)&(V(uvok)>.5)&(V(IP,GN)>1.65)&(V(IM,GN)<1.65),1,0)
BG gate ISO V=delay(V(ctl),75n)*max(V(VH,ISO),0)
RG gate OUT 2
BVHLOAD VH ISO I=max(-V(gate,ISO)*I(BG),0)/max(V(VH,ISO),.1)+1.8m*limit(V(VH,ISO),0,1)
BVDDLOAD VDD GN I=1.3m*limit(V(VDD,GN),0,1)
RCL CLAMP ISO 1T
.ends
.subckt SIM_ISODCDC IP IM OM OP
BO reg OM V=limit(2.4*V(IP,IM),0,14)
RO reg OP 11
BI IP IM I=max(-V(reg,OM)*I(BO),0)/max(.8*V(IP,IM),.1)+5m
RISO OM IM 1T
.ends
.subckt SIM_OPTO A K E C
DLED A K LEDSIM
BS sense 0 V=max(I(DLED),0)
RS sense filt 3k
CS filt 0 1n
BC C E I=.7*V(filt)*limit(V(C,E)/.2,0,1)
.model LEDSIM D(Is=1e-18 N=1.8 Rs=5)
.ends
'''
ns['LIB']=ns['LIB'].replace('.subckt SIM_AMP IP IM VP VN OUT params: AO=100k RO=50\nBST out0 VN V=limit(AO*V(IP,IM),0,max(V(VP,VN)-.005,0))\nROUT out0 OUT {RO}','.subckt SIM_AMP IP IM VP VN OUT params: AO=1k RO=50 FP=70k\n* gain 60 dB, dominant pole 70 kHz (OPA810 gain-bandwidth 70 MHz): no infinite-bandwidth algebraic loop\nBST s0 VN V=limit(AO*V(IP,IM),0,max(V(VP,VN)-.005,0))\nRPOLE s0 s1 1k\nCPOLE s1 VN {1/(2*pi*FP*1k)}\nROUT s1 OUT {RO}')
ns['LIB']=ns['LIB'].replace('RY y0 Y 15\n','RY y0 Y 15\nCYO Y VN 20p\n')
ns['LIB']=ns['LIB'].replace('BOUT OUT GND V=if((time-V(last)<HOLD)&(V(VDD,GND)>2.7),V(VDD,GND),0)','BOUT o0 GND V=if((time-V(last)<HOLD)&(V(VDD,GND)>2.7),V(VDD,GND),0)\nRO30 o0 OUT 30\nCYO OUT GND 20p')
(OUT/'models/functional_20261103.lib').write_text(ns['LIB'],encoding='ascii')
board=ns['board']()
comps=ns['comps']; N=ns['N']; mapping=ns['mapping']; tree=ns['r']
pins={r:{} for r in comps}
for net in tree.findall('./nets/net'):
    for node in net.findall('node'):
        ref=node.get('ref')
        if ref in pins: pins[ref][node.get('pin')]=(mapping[net.get('name')],node.get('pinfunction') or node.get('pin'))
# Include unconnected symbol pins as labelled NC nodes as well.
for ref,c in comps.items():
    ls=c.find('libsource')
    lp=tree.find('./libparts/libpart[@lib="'+ls.get('lib')+'"][@part="'+ls.get('part')+'"]')
    if lp is not None:
        for p in lp.findall('./pins/pin'):
            pins[ref].setdefault(p.get('num'),(N(ref,p.get('num')),p.get('name') or p.get('num')))
chunks={}; cur=None
for line in board.splitlines():
    m=re.match(r'^\* (\w+):',line)
    if m: cur=m[1]; chunks[cur]=[]
    elif cur and not line.startswith('* load'): chunks[cur].append(line)
# Do not hide additional rail loads in last component.
for ref in chunks: chunks[ref]=[s for s in chunks[ref] if not s.startswith(('RLOAD3V3','RLOAD5V'))]
wrappers=[]; symbols={}; cov={c['reference']:c for c in ns['cover']}
def sortpin(p): return (0,int(p)) if p.isdigit() else (1,p)
for ref,c in comps.items():
    pp=sorted(pins[ref],key=sortpin)
    if not pp: pp=['NC']; pins[ref]['NC']=(f'NC_{ref}','NC')
    ports=['P'+str(i+1) for i in range(len(pp))]
    aliases={}
    for i,p in enumerate(pp): aliases.setdefault(pins[ref][p][0],ports[i])
    lines=chunks.get(ref,[])
    # Only rewrite node tokens, never the value/model token (e.g. resistor 0).
    translated=[]
    for line in lines:
        tok=line.split()
        if not tok: continue
        k=tok[0][0].upper()
        count={'R':2,'C':2,'D':2,'M':3 if 'GENERIC_HV' in line else 4,'S':4}.get(k)
        if k=='X':
            count=next((i-1 for i,t in enumerate(tok[1:],1) if t.upper() in {m.upper() for m in re.findall(r'(?im)^\.subckt\s+(\S+)',ns['LIB'])}|{'OPA810_OPA810','LTC6993-2'}),len(tok)-2)
        if count is not None:
            for j in range(1,min(count+1,len(tok))): tok[j]=aliases.get(tok[j],tok[j])
        translated.append(' '.join(tok))
    for i,p in enumerate(pp):
        if aliases[pins[ref][p][0]]!=ports[i]: translated.append(f'RTIE{i} {ports[i]} {aliases[pins[ref][p][0]]} 1u')
    if not translated: translated=[f'RNC{i} {port} {port} 1T' for i,port in enumerate(ports)]
    wrappers+=['.subckt PART_'+ref+' '+' '.join(ports),*translated,'.ends']
    h=max(112,48*math.ceil(len(pp)/2)+32)
    asy=['Version 4','SymbolType CELL',f'RECTANGLE Normal 0 0 288 {h}', 'WINDOW 0 16 -40 Left 2','WINDOW 3 16 -16 Left 2','SYMATTR Prefix X','SYMATTR Value PART_'+ref]
    coords=[]
    for i,p in enumerate(pp):
        left=i<math.ceil(len(pp)/2); idx=i if left else i-math.ceil(len(pp)/2)
        x=-32 if left else 320; y=32+48*idx
        asy +=[f'LINE Normal {x} {y} {0 if left else 288} {y}', f'PIN {x} {y} {"LEFT" if left else "RIGHT"} 8',f'PINATTR PinName {p}:{pins[ref][p][1]}',f'PINATTR SpiceOrder {i+1}']
        coords.append((x,y,left,p))
    (OUT/('part_'+ref+'.asy')).write_text('\n'.join(asy)+'\n',encoding='ascii',errors='replace')
    symbols[ref]=(coords,h)
(OUT/'parts.lib').write_text('\n'.join(wrappers)+'\n',encoding='ascii',errors='replace')
(OUT/'board.inc').write_text(board,encoding='ascii')
common='''.global SW1_CMD SW2_CMD
.param TSC=1 TDS=1 TWDL=2.22m TWDU=9.35m R3V3LOAD=82 R5VLOAD=60
.include models/functional_20261103.lib
.include models/OPA810_LT.lib
.include models/TLV3501_LT.lib
.include models/LTC6993-2.sub
.include parts.lib
.include stimulus.inc
.options plotwinsize=0
.tran 0 2m 0 2u uic
'''
if options.functional:common=common.replace('.tran 0 2m 0 2u uic','.tran 0 320m 0 50u uic')
stim=['* External bench stimuli, NOT STM32 firmware execution. Cold start, no RF emission.', 'VSUP '+N('J4',2)+' 0 PWL(0 0 1m 12)', 'VSW1 SW1_CMD 0 0','VSW2 SW2_CMD 0 0', 'RLOAD3V3 V3V3 0 {R3V3LOAD}','RLOAD5V V5 0 {R5VLOAD}']
for ref in ('J18','J19'): stim.append('RLOOP'+ref+' '+N(ref,1)+' '+N(ref,2)+' .1')
stim+=['RAMPLOAD '+N('J22',1)+' '+N('J22',2)+' 50','RDUMMY '+N('J23',1)+' '+N('J23',2)+' 50']
# Isolated external sources defined at the connectors.
stim+=['VMRI '+N('J24',1)+' '+N('J24',2)+' PULSE(0 5 1m 10n 10n 100u 1m)', 'RMRILEAK '+N('J24',2)+' 0 1T']
stim+=['VTOMCO '+N('J13',1)+' '+N('J13',3)+' 5','RTOMCOGND '+N('J13',3)+' 0 .01']
(OUT/'stimulus.inc').write_text('\n'.join(stim)+'\n',encoding='ascii')
groups={}
for kind in ('R','C'):
    shape=(['LINE Normal 0 32 64 32','LINE Normal 64 32 80 16','LINE Normal 80 16 112 48','LINE Normal 112 48 144 16','LINE Normal 144 16 176 48','LINE Normal 176 48 192 32','LINE Normal 192 32 288 32'] if kind=='R' else ['LINE Normal 0 32 136 32','LINE Normal 136 0 136 64','LINE Normal 152 0 152 64','LINE Normal 152 32 288 32'])
    body=['Version 4','SymbolType CELL',*shape,'WINDOW 0 96 -48 Left 2','WINDOW 3 96 -16 Left 2','SYMATTR Prefix '+kind,'SYMATTR Value '+kind,'PIN 0 32 NONE 0','PINATTR SpiceOrder 1','PIN 288 32 NONE 0','PINATTR SpiceOrder 2']
    (OUT/('native_'+kind+'.asy')).write_text('\n'.join(body)+'\n')
for ref,c in comps.items(): groups.setdefault(c.find('sheetpath').get('names'),[]).append(ref)
allasc=['Version 4','SHEET 1 6600 32000','TEXT 48 32 Left 4 ;CARTE RF SAFETY - TOPOLOGIE KICAD ACTUELLE', 'TEXT 48 96 Left 2 ;Chaque broche est reliee par son nom de net. Modeles fonctionnels : voir coverage.csv et README.md.']
yall=208
for gi,(group,refs) in enumerate(groups.items(),1):
    lines=[f'TEXT 48 0 Left 3 ;{group}']
    y=128
    # Put ICs first, then their passive/terminal inventory; exact nets identify every connection.
    refs.sort(key=lambda r:(0 if r.startswith('U') else 1 if r.startswith('Q') else 2, int(re.search(r'\d+',r)[0])))
    for row in range(0,len(refs),4):
        hs=[]
        for col,ref in enumerate(refs[row:row+4]):
            x=528+col*1600; coords,h=symbols[ref]; hs.append(h)
            if ref[0] in ('R','C') and not ref.startswith('RV'):
                coords=[(0,32,True,'1'),(288,32,False,'2')]
                lines +=[f'SYMBOL native_{ref[0]} {x} {y} R0',f'SYMATTR InstName {ref}',f'SYMATTR Value {ns["value"](comps[ref])}']
            else:
                lines +=[f'SYMBOL part_{ref} {x} {y} R0',f'SYMATTR InstName {ref}',f'TEXT {x} {y+h+24} Left 2 ;{comps[ref].findtext("value")} | {cov[ref]["model"]}']
            for dx,dy,left,p in coords:
                px=x+dx; py=y+dy; ex=px-48 if left else px+48
                lines +=[f'WIRE {px} {py} {ex} {py}',f'FLAG {ex} {py} {pins[ref][p][0]}']
        y+=max(hs)+144
    head=['Version 4',f'SHEET 1 6600 {y+256}']
    (OUT/f'{gi:02d}_feuille.asc').write_text('\n'.join(head+lines+[f'TEXT 48 {y} Left 2 ;Vue partielle. Simulation complete : carte_entiere.asc'])+'\n',encoding='ascii',errors='replace')
    # Translate each sheet down into a single complete schematic.
    for l in lines:
        tok=l.split()
        if tok[0] in ('TEXT','SYMBOL','FLAG'): tok[2 if tok[0]!='SYMBOL' else 3]=str(int(tok[2 if tok[0]!='SYMBOL' else 3])+yall)
        elif tok[0]=='WIRE': tok[2]=str(int(tok[2])+yall);tok[4]=str(int(tok[4])+yall)
        allasc.append(' '.join(tok))
    yall+=y+176
allasc.append(f'TEXT 48 {yall} Left 2 !'+common.strip().replace('\n',r'\n'))
allasc[1]=f'SHEET 1 6600 {yall+1024}'
(OUT/'carte_entiere.asc').write_text('\n'.join(allasc)+'\n',encoding='ascii',errors='replace')
# Same wrapper instances as the visible drawing, for independent batch checks.
instances=[ref+' '+N(ref,1)+' '+N(ref,2)+' '+ns['value'](comps[ref]) if ref[0] in ('R','C') and not ref.startswith('RV') else 'X'+ref+' '+' '.join(pins[ref][p][0] for p in sorted(pins[ref],key=sortpin))+' PART_'+ref for ref in comps]
(OUT/'verification.net').write_text('* Current full board cold start\n'+common+'\n'+'\n'.join(instances)+'\n.end\n',encoding='ascii')
with (OUT/'coverage.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,fieldnames=['reference','value','model','limits']);w.writeheader();w.writerows(ns['cover'])
(OUT/'manifest.json').write_text(json.dumps({'components':len(comps),'sheets':len(groups),'source_sha256':hashlib.sha256((OUT/'source_netlist.xml').read_bytes()).hexdigest(),'schematics':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'hardware/board_safety').glob('*.kicad_sch')},'nodes':mapping},indent=2))
print(len(comps),'references;',len(groups),'sheets;',len(mapping),'nets')
