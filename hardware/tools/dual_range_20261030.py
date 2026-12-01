from pathlib import Path
import sys,copy,json,hashlib,re,shutil,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
import kicad_edit as k
R=Path(__file__).resolve().parents[2]; B=R/'hardware/board_safety'; O=R/'output/dual_range_20261030'; S=O/'staging'; A=R/'archives/before_dual_range_20261030'
S.mkdir(exist_ok=True); A.mkdir(exist_ok=True)
# Snapshot all native sheets, project symbols and PCB, never regenerate from historical sources.
files=list(B.glob('*.kicad_sch'))+list(B.glob('*.kicad_sym'))+list(B.glob('*.kicad_pcb'))+[B/'sym-lib-table']
for p in files:
 if not (A/p.name).exists(): shutil.copy2(p,A/p.name)
 else: assert (A/p.name).read_bytes()==p.read_bytes(), 'Source changed since snapshot: '+p.name
 for_staging=S/p.name
 shutil.copy2(p,for_staging)
hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
(O/'source_hashes_before.json').write_text(json.dumps(hashes,indent=2))
roots={n:k.parse((B/(n+'.kicad_sch')).read_text(encoding='utf8')) for n in ['board_safety','detection_rapide','interverrouillage']}
before=copy.deepcopy(roots)
rootid=str(k.get(roots['board_safety'],'uuid')[1])
paths={'board_safety':'/'+rootid}
for z in k.kids(roots['board_safety'],'sheet'):
 paths[str(k.prop(z,'Sheetfile')[2]).removesuffix('.kicad_sch')]='/'+rootid+'/'+str(k.get(z,'uuid')[1])
sc={n:k.Sch(r,paths[n],n+'.kicad_sch') for n,r in roots.items()}
# Sch.pp does not handle mirrors: all touched amplifier/resistor/header pins are checked below.
def sym(n,ref,u=1):return next(s for s in k.kids(roots[n],'symbol') if k.prop(s,'Reference')[2]==ref and int(k.get(s,'unit')[1])==u)
def value(n,ref,v,tol=None):
 s=sym(n,ref); k.prop(s,'Value')[2]=k.Q(v)
 if tol:
  p=next((p for p in k.kids(s,'property') if p[1]=='Tolerance'),None)
  if p:p[2]=k.Q(tol)
  else:s.append(['property',k.Q('Tolerance'),k.Q(tol),copy.deepcopy(k.get(s,'at')),['effects',['font',['size','1','1']],['hide','yes']]])
 # A resistor value change invalidates historical manufacturer part numbers.
 for p in k.kids(s,'property'):
  if any(t in str(p[1]).lower() for t in ['mpn','manufacturer part','partnumber','digikey','mouser']):p[2]=k.Q('')
def style(s,dx=0,dy=-6.35,passive=False):
 x,y=map(float,k.get(s,'at')[1:3])
 for key,off in [('Reference',0),('Value',2.54)]:
  p=k.prop(s,key);k.get(p,'at')[:]=k.at(x+dx,y+dy+off,90 if str(k.prop(s,'Reference')[2]).startswith(('R','C')) and float(k.get(s,'at')[3])%180==90 else 0); ef=k.get(p,'effects');ef[:]=[e for e in ef if not k.tag(e,'justify')];k.get(k.get(ef,'font'),'size')[1:]=['1','1']
  if dx:ef.append(['justify','left'])
 for p in k.kids(s,'property'):
  if p[1] not in ['Reference','Value']:
   ef=k.get(p,'effects');
   if ef and not k.get(ef,'hide'):ef.append(['hide','yes'])
def add(n,lib,ref,val,x,y,fp=None,u=1,angle=0):
 z=sc[n].add(lib,ref,val,x,y,fp,unit=u,angle=angle);style(z);return z
def power(n,net,p):
 global pwrnum
 pwrnum+=1;z=sc[n].add('power:'+net,'#PWR'+str(pwrnum),net,*p)
 for key in ['Reference','Value']:
  pr=k.prop(z,key);ef=k.get(pr,'effects');k.get(pr,'at')[:]=k.at(p[0],p[1]+(3.81 if net=='GND' else -3.81));ef[:]=[v for v in ef if not k.tag(v,'justify') and not k.tag(v,'hide')]
  if key=='Reference':ef.append(['hide','yes'])
 return z
pwrnum=950000
def terminal(n,z,pin,net,d='left',length=3.81):
 p=sc[n].pp(z,pin);vec={'left':(-length,0),'right':(length,0),'up':(0,-length),'down':(0,length)}[d];q=(round(p[0]+vec[0],6),round(p[1]+vec[1],6));sc[n].wire(p,q)
 if net in ['GND','+3.3V','+5V']:power(n,net,q)
 else:sc[n].label(net,q,180 if d=='left' else 0)
 return q
def resistor(n,ref,val,x,y,h=False):
 z=add(n,'Device:R',ref,val,x,y,'Resistor_SMD:R_0603_1608Metric',angle=90 if h else 0);value(n,ref,val,'0.1%');style(z,3.81,-1.27) if not h else style(z,0,-5.08)
 return z
def cap(n,ref,x,y,rail):
 z=add(n,'Device:C',ref,'100nF',x,y,'Capacitor_SMD:C_0603_1608Metric',angle=90);style(z,0,-6.35);terminal(n,z,1,rail,'left',2.54);terminal(n,z,2,'GND','right',2.54);return z
# Manufacturer pin map, 10-pin VSSOP, split into two local switch units plus power.
lib=['symbol',k.Q('RF_Verified:TMUX1136DGSR'),['pin_names',['offset','0.762']],['in_bom','yes'],['on_board','yes']]
for key,val in [('Reference','U'),('Value','TMUX1136DGSR'),('Footprint','Package_SO:MSOP-10_3x3mm_P0.5mm'),('Datasheet','https://www.ti.com/lit/ds/symlink/tmux1136.pdf')]:
 lib.append(['property',k.Q(key),k.Q(val),k.at(0,10 if key=='Reference' else 7.5),['effects',['font',['size','1','1']]]])
def pin(name,num,x,y,angle,typ='passive'):
 return ['pin',typ,'line',['at',k.num(x),k.num(y),str(angle)],['length','2.54'],['name',k.Q(name),['effects',['font',['size','1','1']]]],['number',k.Q(str(num)),['effects',['font',['size','1','1']]]]]
for u,sel,sa,sb,d in [(1,1,2,9,10),(2,5,4,7,6)]:
 sub=['symbol',k.Q('TMUX1136DGSR_'+str(u)+'_1'),['rectangle',['start','-5.08','5.08'],['end','5.08','-5.08'],['stroke',['width','0'],['type','default']],['fill',['type','background']]],pin('D'+str(u),d,-7.62,0,0),pin('S'+str(u)+'A',sa,7.62,2.54,180),pin('S'+str(u)+'B',sb,7.62,-2.54,180),pin('SEL'+str(u),sel,0,-7.62,90,'input')];lib.append(sub)
lib.append(['symbol',k.Q('TMUX1136DGSR_3_1'),['rectangle',['start','-2.54','5.08'],['end','2.54','-5.08'],['stroke',['width','0'],['type','default']],['fill',['type','background']]],pin('VDD',8,0,7.62,270,'power_in'),pin('GND',3,0,-7.62,90,'power_in')])
k.get(roots['detection_rapide'],'lib_symbols').append(lib)
# Source resistor loading becomes approximately 12.49 kohm per fast branch.
for ref in ['R11','R60']:value('detection_rapide',ref,'2.49k','0.1%')
for ref in ['R12','R61']:value('detection_rapide',ref,'10k','0.1%')
for ref in ['R10','R62']:value('detection_rapide',ref,'560','1%')
# Keep original input/output wiring. Insert Rf only in each former follower return.
for u,ref,x,left,out,rf,rg,sel,sa,sb,d,act in [(1,'U12',90.17,80.01,102.87,'R154','R155',1,2,9,10,'GAIN_J1_ACT'),(2,'U32',473.71,463.55,486.41,'R156','R157',5,4,7,6,'GAIN_J2_ACT')]:
 r=roots['detection_rapide'];a=(out,68.58);b=(left,68.58)
 old=next(z for z in k.kids(r,'wire') if {tuple(map(float,p[1:])) for p in k.get(z,'pts')[1:]}=={a,b});r.remove(old)
 z=resistor('detection_rapide',rf,'9.09k',x,68.58,True);style(z,0,3.81)
 sc['detection_rapide'].wire(b,sc['detection_rapide'].pp(z,1));sc['detection_rapide'].wire(sc['detection_rapide'].pp(z,2),a)
 z=resistor('detection_rapide',rg,'1k',left,78.74)
 sc['detection_rapide'].wire(b,sc['detection_rapide'].pp(z,1));sc['detection_rapide'].dot(b)
 sw=add('detection_rapide','RF_Verified:TMUX1136DGSR','U77','TMUX1136DGSR',x,88.9,'Package_SO:MSOP-10_3x3mm_P0.5mm',u=u)
 style(sw,21.59,-3.81)
 p=sc['detection_rapide'].pp(z,2);q=sc['detection_rapide'].pp(sw,d);sc['detection_rapide'].wire(p,(p[0],q[1]));sc['detection_rapide'].wire((p[0],q[1]),q)
 terminal('detection_rapide',sw,sa,'VBIAS_RF','right',3.81);terminal('detection_rapide',sw,sb,'RF_BUF' if u==1 else 'RF2_BUF','right',3.81);terminal('detection_rapide',sw,sel,act,'down',2.54)
 # Both amplifier outputs now need explicit labels for the unity-gain switch branch.
 sc['detection_rapide'].label('RF_BUF' if u==1 else 'RF2_BUF',(out,68.58),0)
 z=resistor('detection_rapide','R158' if u==1 else 'R159','100k',x+21.59,107.95);terminal('detection_rapide',z,1,act,'up',2.54);terminal('detection_rapide',z,2,'GND','down',2.54)
for refs,v in [(['R15','R16','R17','R18'],'2k'),(['R109','R112','R114','R117'],'1.78k'),(['R110','R111','R115','R116'],'30.1k')]:
 for ref in refs:value('detection_rapide',ref,v,'0.1%')
z=add('detection_rapide','RF_Verified:TMUX1136DGSR','U77','TMUX1136DGSR',154.94,53.34,'Package_SO:MSOP-10_3x3mm_P0.5mm',u=3);style(z,8.89,-1.27);terminal('detection_rapide',z,8,'+5V','up');terminal('detection_rapide',z,3,'GND','down');cap('detection_rapide','C158',172.72,43.18,'+5V')
# Independent range bits captured only on the CONFIG_VALID rising edge.
for u,x,y,D,CLK,PRE,CLR,Q,NQ,req,act,nact,ok in [(1,425.45,304.8,2,3,4,1,5,6,'GAIN_J1_REQ','GAIN_J1_ACT','GAIN_J1_N','GAIN_J1_OK'),(2,425.45,353.06,12,11,10,13,9,8,'GAIN_J2_REQ','GAIN_J2_ACT','GAIN_J2_N','GAIN_J2_OK')]:
 z=add('detection_rapide','74xx:74HC74','U78','SN74HC74DR',x,y,'Package_SO:SOIC-14_3.9x8.7mm_P1.27mm',u=u);style(z,0,-24.13)
 for p,net,direction in [(D,req,'left'),(CLK,'CONFIG_VALID','left'),(PRE,'+3.3V','up'),(CLR,'PWR5_OK','down'),(Q,act,'right'),(NQ,nact,'right')]:terminal('detection_rapide',z,p,net,direction,3.81)
 ex=add('detection_rapide','74xGxx:74LVC2G86','U79','SN74LVC2G86DCUR',508, y,'Package_SO:VSSOP-8_2.3x2mm_P0.5mm',u=u);style(ex,0,-10.16)
 pins=(1,2,7) if u==1 else (5,6,3)
 terminal('detection_rapide',ex,pins[0],req,'left',2.54);terminal('detection_rapide',ex,pins[1],nact,'left',2.54);terminal('detection_rapide',ex,pins[2],ok,'right',2.54)
 z=resistor('detection_rapide','R160' if u==1 else 'R161','10k',388.62,y+7.62);terminal('detection_rapide',z,1,req,'up',2.54);terminal('detection_rapide',z,2,'GND','down',2.54)
for ref,lib,x,pv,pg,capref in [('U78','74xx:74HC74',425.45,14,7,'C159'),('U79','74xGxx:74LVC2G86',365.76,8,4,'C160')]:
 z=add('detection_rapide',lib,ref,'SN74HC74DR' if ref=='U78' else 'SN74LVC2G86DCUR',x,383.54,'Package_SO:SOIC-14_3.9x8.7mm_P1.27mm' if ref=='U78' else 'Package_SO:VSSOP-8_2.3x2mm_P0.5mm',u=3);style(z,8.89,-1.27);terminal('detection_rapide',z,pv,'+3.3V','up',2.54);terminal('detection_rapide',z,pg,'GND','down',2.54);cap('detection_rapide',capref,x+20.32,370.84,'+3.3V')
# Reuse the two previously tied-high inputs of the existing safety NAND.
z=sym('interverrouillage','U74');rr=roots['interverrouillage']
for pin,net in [(4,'GAIN_J1_OK'),(5,'GAIN_J2_OK')]:
 p=sc['interverrouillage'].pp(z,pin); wires=[w for w in k.kids(rr,'wire') if any(tuple(map(float,q[1:]))==p for q in k.get(w,'pts')[1:])];assert len(wires)==1
 w=wires[0];ends=[tuple(map(float,q[1:])) for q in k.get(w,'pts')[1:]];q=next(q for q in ends if q!=p)
 # Existing +3.3V marker is a global label in this layout.
 marker=next((a for a in k.kids(rr,'global_label') if tuple(map(float,k.get(a,'at')[1:3]))==q),None)
 if marker is not None:
  assert marker[1]=='+3.3V';marker[1]=k.Q(net)
 else:
  marker=next(a for a in k.kids(rr,'symbol') if k.get(a,'lib_id')[1]=='power:+3.3V' and tuple(map(float,k.get(a,'at')[1:3]))==q);rr.remove(marker);sc['interverrouillage'].label(net,q,180)
# Connect existing spare STM32 header pins. Readbacks report logic state, not analog gain proof.
for n,ref,assign in [('board_safety','J5',{13:'GAIN_J1_REQ',15:'GAIN_J2_REQ',17:'GAIN_J1_ACT',18:'GAIN_J2_ACT'}),('detection_rapide','J16',{3:'GAIN_J1_ACT',4:'GAIN_J2_ACT'})]:
 z=sym(n,ref)
 # Handle connector mirror, absent for these source symbols.
 assert k.get(z,'mirror') is None
 for p,net in assign.items():
  pos=sc[n].pp(z,p);nc=next(a for a in k.kids(roots[n],'no_connect') if tuple(map(float,k.get(a,'at')[1:3]))==pos);roots[n].remove(nc);terminal(n,z,p,net,'right' if n=='board_safety' and p==18 else 'left',5.08)
value('detection_rapide','J16','RANGE_READBACK_J2')
for t in k.kids(roots['detection_rapide'],'text'):
 if t[1]=='J2 - DEPASSEMENT':k.get(t,'at')[2]='109.22'
sc['detection_rapide'].text('GAMMES J1 / J2 - MEMORISATION ET COHERENCE',365.76,260.35,1.27)
sc['detection_rapide'].text('REQ=0 : gain AOP x1 ; REQ=1 : gain AOP x10\nEntree x0.801 ; gammes nominales 1-100 W / 0.01-1 W\nSelection avant tir, puis CONFIG_VALID. Changement : desarmement.\nPlages nominales sinus / coupleur -40 dB ; calibration requise.',365.76,270.51,1)
# Save only changed top-level nodes, keeping every untouched source byte and all original placements.
def spans(text):
 depth=0;quoted=False;esc=False;start=None;out=[]
 for i,c in enumerate(text):
  if quoted:
   if esc:esc=False
   elif c=='\\':esc=True
   elif c=='"':quoted=False
   continue
  if c=='"':quoted=True;continue
  if c=='(':
   if depth==1:start=i
   depth+=1
  elif c==')':
   depth-=1
   if depth==1 and start is not None:out.append((start,i+1));start=None
 return out
changes={}
for n,r in roots.items():
 text=(B/(n+'.kicad_sch')).open(encoding='utf8',newline='').read();sp=spans(text);old=before[n];assert len(sp)==len(old)-1
 def ident(z):
  u=k.get(z,'uuid');return (z[0],str(u[1])) if u else (z[0],)
 current={ident(z):z for z in r[1:]};edits=[];oldids=set();counts={'changed':0,'removed':0,'added':0}
 for orig,(a,b) in zip(old[1:],sp):
  key=ident(orig);oldids.add(key);new=current.get(key)
  if new is None:edits.append((a,b,''));counts['removed']+=1
  elif new!=orig:edits.append((a,b,k.out(new)));counts['changed']+=1
 additions=[z for z in r[1:] if ident(z) not in oldids];counts['added']=len(additions)
 for a,b,repl in reversed(edits):text=text[:a]+repl+text[b:]
 idx=text.rfind(')');text=text[:idx]+''.join('\n\t'+k.out(z) for z in additions)+'\n'+text[idx:]
 (S/(n+'.kicad_sch')).write_text(text,encoding='utf8',newline='')
 changes[n]=counts
 # Prove every original symbol, including power symbols, retains placement and UUID.
 ns={str(k.get(z,'uuid')[1]):z for z in k.kids(r,'symbol')}
 for z in k.kids(old,'symbol'):
  if str(k.get(z,'uuid')[1]) not in ns:
   assert k.get(z,'lib_id')[1]=='power:+3.3V' and tuple(map(float,k.get(z,'at')[1:3])) in [(190.5,207.01),(190.5,209.55)];continue
  zz=ns[str(k.get(z,'uuid')[1])];assert k.get(zz,'at')==k.get(z,'at');assert k.get(zz,'mirror')==k.get(z,'mirror')
# Persist project-local symbol matching its embedded definition, so library checks remain meaningful.
libroot=k.parse((B/'RF_Verified.kicad_sym').read_text(encoding='utf8'));standalone=copy.deepcopy(next(z for z in k.kids(k.get(roots['detection_rapide'],'lib_symbols'),'symbol') if z[1]=='RF_Verified:TMUX1136DGSR'));standalone[1]=k.Q('TMUX1136DGSR');libroot.append(standalone)
text=(B/'RF_Verified.kicad_sym').read_text(encoding='utf8');idx=text.rfind(')');(S/'RF_Verified.kicad_sym').write_text(text[:idx]+'\n'+k.out(standalone)+'\n'+text[idx:],encoding='utf8')
(O/'staging_changes.json').write_text(json.dumps(changes,indent=2))
print('Staged minimal changes:',changes)
