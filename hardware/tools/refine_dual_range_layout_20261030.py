from pathlib import Path
import sys,copy,json
sys.path.insert(0,'hardware/tools');import kicad_edit as k
P=Path('hardware/board_safety/detection_rapide.kicad_sch');text=P.open(encoding='utf8',newline='').read();r=k.parse(text);old=copy.deepcopy(r);sc=k.Sch(r,'','')
def shift(z,dx,dy):
 if not isinstance(z,list):return
 if z[0] in ['at','xy'] and len(z)>2:
  try:z[1]=k.num(float(z[1])+dx);z[2]=k.num(float(z[2])+dy)
  except ValueError:pass
 for x in z:shift(x,dx,dy)
# Move only the newly added power units and their decouplers into the space between their logic units.
for xmin,xmax,dx,dy in [(420,455,36.83,-53.34),(360,400,185.42,-53.34)]:
 for z in r[1:]:
  points=[]
  if z[0]=='wire':points=[tuple(map(float,p[1:])) for p in k.get(z,'pts')[1:]]
  elif z[0]=='symbol':points=[tuple(map(float,k.get(z,'at')[1:3]))]
  if points and all(xmin<=x<=xmax and 366<=y<=400 for x,y in points):
   if points==[(388.62,367.03)]:continue
   shift(z,dx,dy)
# Draw each switch pull-down directly beside its selection pin.
for x in [90.17,473.71]:
 anchor=(round(x+21.59,6),101.6)
 label=next(z for z in k.kids(r,'global_label') if str(z[1]).startswith('GAIN_J') and tuple(map(float,k.get(z,'at')[1:3]))==anchor);r.remove(label)
 a=(x,99.06);b=(anchor[0],99.06);sc.wire(a,b);sc.wire(b,anchor)
def spans(s):
 depth=0;quoted=False;esc=False;start=None;result=[]
 for i,c in enumerate(s):
  if quoted:
   if esc:esc=False
   elif c=='\\':esc=True
   elif c=='"':quoted=False
   continue
  if c=='"':quoted=True
  elif c=='(':
   if depth==1:start=i
   depth+=1
  elif c==')':
   depth-=1
   if depth==1 and start is not None:result.append((start,i+1));start=None
 return result
def key(z):
 u=k.get(z,'uuid');return(z[0],str(u[1])) if u else(z[0],)
ns={key(z):z for z in r[1:]};oldkeys={key(z) for z in old[1:]};edits=[]
for z,(a,b) in zip(old[1:],spans(text)):
 new=ns.get(key(z))
 if new!=z:edits.append((a,b,k.out(new) if new else ''))
for a,b,repl in reversed(edits):text=text[:a]+repl+text[b:]
idx=text.rfind(')');text=text[:idx]+''.join('\n'+k.out(z) for z in r[1:] if key(z) not in oldkeys)+'\n'+text[idx:]
P.write_text(text,encoding='utf8',newline='');print('Refined layout of new components only')
