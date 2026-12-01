from pathlib import Path
import sys,copy,re,shutil,json
sys.path.insert(0,'hardware/tools');import kicad_edit as k
src=Path('hardware/tools/preroute_cleanup_20261103.py').read_text(encoding='utf8');exec(src[src.index('def spans'):src.index('roots=')])
D=Path('output/preroute_cleanup_20261103/proposal');B=D/'hardware/board_safety';B.mkdir(parents=True,exist_ok=True)
for p in Path('hardware/board_safety').iterdir():
 if p.suffix in ['.kicad_sch','.kicad_sym','.kicad_pro'] or p.name=='sym-lib-table':shutil.copy2(p,B/p.name)
p=B/'board_safety.kicad_sch';r=k.parse(p.read_text(encoding='utf8'));old=copy.deepcopy(r);k.get(r,'paper')[1]=k.Q('A3')
for s in k.kids(r,'symbol'):
 raw={'#PWR90005':'+5V_RAW','#PWR90009':'+5V_RAW','#PWR011':'+3V3_RAW','#PWR2004':'+6V5_RAW'}.get(str(k.prop(s,'Reference')[2]))
 if raw:k.prop(s,'Value')[2]=k.Q(raw)
sch=k.Sch(r,'/'+str(k.get(r,'uuid')[1]),p.name);ri=165;ci=167;pi=970000
refs=[]
def ground(x,y):
 global pi
 pi+=1;s=sch.add('power:GND','#PWR'+str(pi),'GND',x,y,'');k.get(s,'in_bom')[1]='no'
def resistor(v,x,y):
 global ri
 ref='R'+str(ri);ri+=1;refs.append(ref);s=sch.add('Device:R',ref,v,x,y,'Resistor_SMD:R_0603_1608Metric');s.append(['property',k.Q('Tolerance'),k.Q('0.1%'),k.at(x,y),['hide','yes'],['effects',['font',['size','1','1']]]]);return s
def capacitor(v,x,y,bulk=False):
 global ci
 ref='C'+str(ci);ci+=1;refs.append(ref)
 return sch.add('Device:C_Polarized' if bulk else 'Device:C',ref,v,x,y,'Capacitor_THT:CP_Radial_D5.0mm_P2.00mm' if bulk else 'Capacitor_SMD:C_0603_1608Metric',role='Panasonic EEU-FR1C470, 47uF 16V 20%' if bulk else '33nF X7R 10% >=25V')
for i,(raw,out,cy,rtop,limit) in enumerate([('+6V5_RAW','+6V5',60.96,'49.9k','2.05k'),('+5V_RAW','+5V',125.73,'34k','2.32k'),('+3V3_RAW','+3.3V',190.5,'20.5k','7.87k')]):
 u='U'+str(83+i);refs.append(u);s=sch.add('Power_Management:TPS2596xx',u,'TPS259630DDAR',330.2,cy,'Package_SO:TI_SO-PowerPAD-8_ThermalVias',role='Protection '+out+' OVLO courant')
 for name,dy in [('Reference',-17.78),('Value',-15.24)]:k.get(k.prop(s,name),'at')[1:3]=['330.2',str(cy+dy)]
 vin=sch.pp(s,4);op=sch.pp(s,5);ov=sch.pp(s,8);en=sch.pp(s,3);dv=sch.pp(s,2);il=sch.pp(s,7)
 sch.wire(vin,(294.64,vin[1]));sch.label(raw,(294.64,vin[1]),180);sch.wire(en,(316.23,en[1]));sch.wire((316.23,en[1]),(316.23,vin[1]));sch.dot((316.23,vin[1]))
 a=resistor(rtop,302.26,cy-2.54);b=resistor('10k',302.26,cy+7.62)
 sch.wire(sch.pp(a,1),(302.26,vin[1]));sch.dot((302.26,vin[1]));sch.wire(sch.pp(a,2),(302.26,ov[1]));sch.wire(sch.pp(b,1),(302.26,ov[1]));sch.wire(ov,(302.26,ov[1]));sch.dot((302.26,ov[1]));ground(*sch.pp(b,2))
 c=capacitor('33nF',312.42,cy+15.24);sch.wire(dv,(312.42,dv[1]));sch.wire((312.42,dv[1]),sch.pp(c,1));ground(*sch.pp(c,2))
 z=resistor(limit,346.71,cy+15.24);sch.wire(il,(346.71,il[1]));sch.wire((346.71,il[1]),sch.pp(z,1));ground(*sch.pp(z,2))
 sch.wire(sch.pp(s,1),(330.2,cy+16.51));ground(330.2,cy+16.51);sch.net(s,6,'STOP_N','right',6.35)
 co=capacitor('47uF 16V',363.22,cy+2.54,True);sch.wire(op,(363.22,op[1]));sch.wire((363.22,op[1]),sch.pp(co,1));ground(*sch.pp(co,2));sch.dot((363.22,op[1]))
 pi+=1;pw=sch.add('power:'+('+3.3V' if out=='+3.3V' else '+5V'),'#PWR'+str(pi),out,363.22,op[1],'');k.get(pw,'in_bom')[1]='no'
 sch.text('PROTECTION '+out+' : OVLO + COURANT',291,cy-25.4,1.27)
save(p,old,r)
p=B/'detection_rapide.kicad_sch';r=k.parse(p.read_text(encoding='utf8'));old=copy.deepcopy(r)
def box(n):
 a=k.get(n,'at');pts=k.get(n,'pts');xy=[list(map(float,t[1:3])) for t in pts[1:]] if pts else [list(map(float,a[1:3]))] if a else []
 return xy and all(660<=x<=700 and 315<=y<=345 for x,y in xy)
r[:]=[n for n in r if not (isinstance(n,list) and n[0] in ['symbol','wire','junction','global_label','label','text'] and box(n))]
save(p,old,r)
(D/'new_refs.json').write_text(json.dumps(refs));print('ISOLATED PROPOSAL',B)
