from pathlib import Path
import re, json, uuid, copy, math

class Q(str): pass
def parse(s):
    ts=re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+',s)
    stack=[]; root=None
    for t in ts:
        if t=='(':
            a=[]
            if stack: stack[-1].append(a)
            else: root=a
            stack.append(a)
        elif t==')': stack.pop()
        else: stack[-1].append(Q(json.loads(t)) if t.startswith('"') else t)
    assert not stack
    return root
def tag(n,k): return isinstance(n,list) and n and n[0]==k
def get(n,k): return next((x for x in n if tag(x,k)),None)
def kids(n,k): return [x for x in n if tag(x,k)]
def prop(n,k): return next(x for x in kids(n,'property') if x[1]==k)
def uid(): return ['uuid',Q(str(uuid.uuid4()))]
def out(n,depth=0):
    if not isinstance(n,list): return json.dumps(str(n),ensure_ascii=False) if isinstance(n,Q) else str(n)
    if not any(isinstance(x,list) for x in n): return '('+' '.join(out(x) for x in n)+')'
    pieces=[]; lead=[]
    for x in n:
        if isinstance(x,list): pieces.append('\n'+'  '*(depth+1)+out(x,depth+1))
        elif not pieces: lead.append(out(x))
        else: pieces.append(' '+out(x))
    return '('+' '.join(lead)+''.join(pieces)+'\n'+'  '*depth+')'


import types
w=types.SimpleNamespace(Q=Q,get=get,kids=kids,tag=tag,prop=prop,parse=parse,out=out,uid=uid,f=lambda v:str(round(float(v),6)))
BASE=Path('hardware/board_safety')
libdir=Path('C:/Program Files/KiCad/10.0/share/kicad/symbols')
cache={}
manifest=[]
counts={'R':59,'C':80,'TP':26,'U':31}
def uid():return w.uid()
def num(v):return w.f(v)
def at(x,y,a=0):return ['at',num(x),num(y),str(a)]
def loadlib(libid):
 family,name=libid.split(':',1)
 if family not in cache:
  cache[family]={str(s[1]):s for s in kids(w.parse((libdir/(family+'.kicad_sym')).read_text(encoding='utf8')),'symbol')}
 def resolve(name):
  s=copy.deepcopy(cache[family][name]);ex=get(s,'extends')
  if ex:
   base=resolve(str(ex[1]));oldname=str(base[1]);base[1]=Q(name)
   for sub in kids(base,'symbol'):sub[1]=Q(str(sub[1]).replace(oldname+'_',name+'_',1))
   for pr in kids(s,'property'):
    old=next((p for p in kids(base,'property') if p[1]==pr[1]),None)
    if old:base.remove(old)
    base.append(pr)
   return base
  return s
 s=resolve(name);s[1]=Q(libid);return s
def newroot(paper='A3'):
 return ['kicad_sch',['version','20260306'],['generator',Q('eeschema')],['generator_version',Q('10.0')],uid(),['paper',Q(paper)],['lib_symbols']]
class Sch:
 def __init__(self,r,path,file):self.r=r;self.path=path;self.file=file;self.libs=get(r,'lib_symbols');self.syms={str(prop(s,'Reference')[2]):s for s in kids(r,'symbol')}
 def wire(self,a,b):
  if a!=b:self.r.append(['wire',['pts',['xy',num(a[0]),num(a[1])],['xy',num(b[0]),num(b[1])]],['stroke',['width','0'],['type','default']],uid()])
 def dot(self,p):self.r.append(['junction',['at',num(p[0]),num(p[1])],['diameter','0'],['color','0','0','0','0'],uid()])
 def label(self,name,p,a=0):
  self.r.append(['global_label',Q(name),['shape','bidirectional'],at(*p,a),['effects',['font',['size','1','1']],['justify','right' if a==180 else 'left']],uid()])
 def text(self,t,x,y,size=1.27):self.r.append(['text',Q(t),at(x,y),['effects',['font',['size',num(size),num(size)]],['justify','left']],uid()])
 def add(self,libid,ref,value,x,y,fp=None,unit=1,angle=0,role=''):
  lib=next((s for s in kids(self.libs,'symbol') if s[1]==libid),None)
  if lib is None:lib=loadlib(libid);self.libs.append(lib)
  if fp is None:fp=next((str(p[2]) for p in kids(lib,'property') if p[1]=='Footprint'),'')
  s=['symbol',['lib_id',Q(libid)],at(x,y,angle),['unit',str(unit)],['in_bom','yes'],['on_board','yes'],['dnp','no'],uid()]
  passive=ref.startswith(('R','C'))
  for key,val,px,py in [('Reference',ref,x,y-6.35 if passive else y-20.32),('Value',value,x,y-3.81 if passive else y-17.78),('Footprint',fp,x,y)]:
   ef=['effects',['font',['size','1','1']]]
   pr=['property',Q(key),Q(val),at(px,py,angle if passive else 0),ef]
   if key=='Footprint':pr.insert(4,['hide','yes'])
   s.append(pr)
  if role:s.append(['property',Q('Role'),Q(role),at(x,y),['hide','yes'],['effects',['font',['size','1','1']]]])
  for sub in kids(lib,'symbol'):
   u=int(str(sub[1]).split('_')[-2])
   if u in [0,unit]:
    for pin in kids(sub,'pin'):s.append(['pin',Q(str(get(pin,'number')[1])),uid()])
  s.append(['instances',['project',Q('board_safety'),['path',Q(self.path),['reference',Q(ref)],['unit',str(unit)]]]])
  self.r.append(s);self.syms[(ref,unit)]=s;self.syms[ref]=s
  manifest.append({'ref':ref,'value':value,'footprint':fp,'role':role,'file':self.file,'unit':unit})
  return s
 def pp(self,s,n):
  lib=next(a for a in kids(self.libs,'symbol') if a[1]==get(s,'lib_id')[1]);un=int(get(s,'unit')[1]);ps=[]
  for sub in kids(lib,'symbol'):
   if int(str(sub[1]).split('_')[-2]) in [0,un]:ps+=kids(sub,'pin')
  pin=next(p for p in ps if str(get(p,'number')[1])==str(n));a=get(pin,'at');o=get(s,'at');t=math.radians(float(o[3]));x=float(a[1]);y=-float(a[2])
  return (round(float(o[1])+x*math.cos(t)+y*math.sin(t),6),round(float(o[2])-x*math.sin(t)+y*math.cos(t),6))
 def net(self,s,n,name,direction='left',length=3.81):
  p=self.pp(s,n);dx,dy={'left':(-length,0),'right':(length,0),'up':(0,-length),'down':(0,length)}[direction];q=(p[0]+dx,p[1]+dy);self.wire(p,q);self.label(name,q,180 if direction=='left' else 0);return q
 def nc(self,s,n):self.r.append(['no_connect',at(*self.pp(s,n))[:3],uid()])
 def passive(self,kind,value,x,y,n1,n2,role='',horizontal=False,tol=None):
  counts[kind]+=1;ref=kind+str(counts[kind]);fp=('Resistor_SMD:R_0603_1608Metric' if kind=='R' else 'Capacitor_SMD:C_0603_1608Metric')
  s=self.add('Device:'+kind,ref,value,x,y,fp,angle=90 if horizontal else 0,role=role)
  if tol:s.append(['property',Q('Tolerance'),Q(tol),at(x,y),['hide','yes'],['effects',['font',['size','1','1']]]])
  self.net(s,1,n1,'left' if horizontal else 'up',2.54);self.net(s,2,n2,'right' if horizontal else 'down',2.54);return s
 def ic(self,lib,value,x,y,fp=None,role=''):
  counts['U']+=1;return self.add(lib,'U'+str(counts['U']),value,x,y,fp,role=role)
 def dec(self,x,y,rail,owner):return self.passive('C','100nF',x,y,rail,'GND','Decouplage '+owner,tol='10% X7R')
 def tp(self,name,x,y):
  counts['TP']+=1;s=self.add('Connector:TestPoint','TP'+str(counts['TP']),name,x,y,'TestPoint:TestPoint_Pad_D1.5mm',role='Point de test '+name);self.net(s,1,name,'down',2.54);return s
 def save(self): (BASE/self.file).write_text(w.out(self.r)+'\n',encoding='utf8')

