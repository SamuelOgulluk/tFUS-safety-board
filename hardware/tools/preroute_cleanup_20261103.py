from pathlib import Path
import sys,re,copy,hashlib,json,shutil,datetime
sys.path.insert(0,str(Path.cwd()/'hardware/tools'));import kicad_edit as k
R=Path.cwd();B=R/'hardware/board_safety';A=R/'archives/before_preroute_cleanup_20261103'
if (A/'sha256.json').exists():raise SystemExit('Patch deja applique : sauvegarde initiale preservee. Ne pas relancer ce script ponctuel.')
A.mkdir(exist_ok=True)
for p in B.iterdir():
 if p.suffix in ['.kicad_sch','.kicad_pcb','.kicad_pro','.kicad_sym']:shutil.copy2(p,A/p.name)
(A/'sha256.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in A.iterdir() if p.is_file()},indent=2))
def spans(s):
 depth=0;start=None
 for m in re.finditer(r'"(?:\\.|[^"\\])*"|[()]',s):
  t=m.group()
  if t=='(':
   if depth==1:start=m.start()
   depth+=1
  elif t==')':
   depth-=1
   if depth==1:yield start,m.end()
def save(p,old,new):
 text=p.read_text(encoding='utf8');oldnodes={str(k.get(n,'uuid')[1]):n for n in old[1:] if isinstance(n,list) and k.get(n,'uuid')};newnodes={str(k.get(n,'uuid')[1]):n for n in new[1:] if isinstance(n,list) and k.get(n,'uuid')};edits=[]
 for a,b in spans(text):
  n=k.parse(text[a:b]);u=k.get(n,'uuid');key=str(u[1]) if u else None
  if key in oldnodes:
   if key not in newnodes:edits.append((a,b,''))
   elif n!=newnodes[key]:edits.append((a,b,k.out(newnodes[key],1)))
  elif n[0]=='lib_symbols' and n!=k.get(new,'lib_symbols'):edits.append((a,b,k.out(k.get(new,'lib_symbols'),1)))
 for a,b,v in reversed(edits):text=text[:a]+v+text[b:]
 extra=[k.out(n,1) for u,n in newnodes.items() if u not in oldnodes]
 if extra:
  e=text.rfind(')');text=text[:e]+'\n'+'\n'.join(extra)+'\n'+text[e:]
 p.write_text(text,encoding='utf8')
roots={p:(k.parse(p.read_text(encoding='utf8'))) for p in B.glob('*.kicad_sch')};before=copy.deepcopy(roots)
def in_box(n,box):
 a=k.get(n,'at');pts=k.get(n,'pts');xy=[list(map(float,p[1:3])) for p in pts[1:]] if pts else [list(map(float,a[1:3]))] if a else []
 return bool(xy) and all(box[0]<=x<=box[2] and box[1]<=y<=box[3] for x,y in xy)
p=B/'interface_tomco.kicad_sch';r=roots[p]
for box in [(150,100,245,145),(100,160,150,195)]:
 r[:]=[n for n in r if not (isinstance(n,list) and n[0] in ['symbol','wire','global_label','label','junction','no_connect','text'] and in_box(n,box))]
p=B/'interverrouillage.kicad_sch';r=roots[p]
r[:]=[n for n in r if not (isinstance(n,list) and n[0] in ['symbol','wire','global_label','label','junction','no_connect','text'] and in_box(n,(330,125,370,155)))]
for n in k.kids(r,'global_label'):
 if n[1]=='HW_CAL_OK':n[1]=k.Q('+3.3V')
for s in k.kids(r,'symbol'):
 ref=str(k.prop(s,'Reference')[2])
 if ref=='R146':k.prop(s,'Value')[2]=k.Q('487')
 if ref in ['R146','R147','R148','R149']:
  pr=next((a for a in k.kids(s,'property') if a[1]=='Tolerance'),None)
  if pr:pr[2]=k.Q('0.1%')
  else:s.append(['property',k.Q('Tolerance'),k.Q('0.1%'),k.get(s,'at')[:],['hide','yes'],['effects',['font',['size','1','1']]]])
# The freed S11 area hosts the safety diagnostic header. 8 signals + 2 GND.
path=str(k.get(k.get(k.get(next(s for s in k.kids(r,'symbol') if k.prop(s,'Reference')[2]=='U74'),'instances'),'project'),'path')[1])
sch=k.Sch(r,path,p.name);j=sch.add('Connector_Generic:Conn_01x10','J20','SAFETY_STATUS',358.14,130.81,'Connector_PinHeader_2.54mm:PinHeader_1x10_P2.54mm_Vertical',role='Diagnostic des autorisations et CLEAR_N')
for pin,name in enumerate(['PWR5_OK','HW_SUPPLY_OK','WD_OK','GAIN_J1_OK','GAIN_J2_OK','OV_OK','CONFIG_OK','CLEAR_N','GND','GND'],1):
 if name!='GND':sch.net(j,pin,name,'left',7.62)
 else:
  xy=sch.pp(j,pin);end=(xy[0]-2.54,xy[1]);sch.wire(xy,end)
  g=sch.add('power:GND',f'#PWR_DIAG{pin}','GND',*end,'',angle=270);k.get(g,'in_bom')[1]='no'
sch.text('DIAGNOSTIC SECURITE - LOGIQUE 3,3 V',330.2,113.03,1)
# Only duplicate hidden power annotations are renumbered.
seen=set();i=960000
for p,r in roots.items():
 for s in k.kids(r,'symbol'):
  ref=str(k.prop(s,'Reference')[2]);unit=str(k.get(s,'unit')[1]);key=(ref,unit)
  if key in seen and ref.startswith('#'):
   i+=1;newref='#PWR'+str(i);k.prop(s,'Reference')[2]=k.Q(newref)
   for proj in k.kids(k.get(s,'instances'),'project'):
    for pathnode in k.kids(proj,'path'):k.get(pathnode,'reference')[1]=k.Q(newref)
   key=(newref,unit)
  seen.add(key)
for p,r in roots.items():
 if r!=before[p]:save(p,before[p],r)
print('Core cleanup saved; backup',A)
