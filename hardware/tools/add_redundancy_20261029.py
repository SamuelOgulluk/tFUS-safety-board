"""Add approved independent J1 measurement branch; preserve original wiring and layout groups."""
from pathlib import Path
import sys,copy,json,re,uuid,shutil
import kicad_edit as k
original_add=k.Sch.add
def snapped_add(self,libid,ref,value,x,y,*args,**kwargs):return original_add(self,libid,ref,value,round(x/1.27)*1.27,round(y/1.27)*1.27,*args,**kwargs)
k.Sch.add=snapped_add
B=Path('hardware/board_safety');snap=Path('archives/before_redundancy_20261029');snap.mkdir(parents=True,exist_ok=True)
files={n:k.parse(((snap/n) if (snap/n).exists() else (B/n)).read_text(encoding='utf8')) for n in ['board_safety.kicad_sch','mesures_rms.kicad_sch','interverrouillage.kicad_sch','detection_rapide.kicad_sch']}
for n in files:
 if not (snap/n).exists():shutil.copy2(B/n,snap/n)
main=files['board_safety.kicad_sch'];rootid=str(k.get(main,'uuid')[1]);paths={n:'/'+rootid+'/'+str(k.get(sh,'uuid')[1]) for sh in k.kids(main,'sheet') for n in [str(k.prop(sh,'Sheetfile')[2])]}
counts={};allrefs=set()
for r in files.values():
 for x in k.kids(r,'symbol'):
  ref=str(k.prop(x,'Reference')[2]);m=re.fullmatch(r'([A-Z#]+)(\d+)',ref)
  if m:counts[m[1]]=max(counts.get(m[1],0),int(m[2]))
  allrefs.add(ref)
refmap={}
def fresh(ref):
 if ref not in refmap:
  prefix=re.match(r'([A-Z#]+)',ref)[1];counts[prefix]=counts.get(prefix,0)+1;refmap[ref]=prefix+str(counts[prefix])
 return refmap[ref]
nets={'VRMS_J1_RAW':'VRMS_J1_B_RAW','AVG_NEG_BIAS':'AVG_B_NEG_BIAS','AVG_J1_SQUARE':'AVG_B_SQUARE','AVG_J1_POWER_BUFFER':'AVG_B_POWER_BUFFER','AVG_J1_POWER':'AVG_B_POWER','AVG_J1_LIMIT':'AVG_B_LIMIT','AVG_RANGE_LIMIT':'AVG_B_RANGE_LIMIT','NEG12_SENSE':'NEG12_B_SENSE','HW_AVG_OK':'AVG_B_OK','HW_AVG_RANGE_TRIP':'AVG_B_RANGE_TRIP','DAC_AVG_RAW':'DAC_AVG_B_RAW'}
def clone(obj,dx,dy):
 a=copy.deepcopy(obj)
 def walk(n):
  if not isinstance(n,list):return
  if n[0] in ['at','xy','start','end'] and len(n)>2:
   try:n[1]=k.num(float(n[1])+dx);n[2]=k.num(float(n[2])+dy)
   except ValueError:pass
  if n[0]=='uuid':n[1]=k.Q(str(uuid.uuid4()))
  if n[0]=='property' and n[1]=='Reference':n[2]=k.Q(fresh(str(n[2])))
  if n[0]=='property' and n[1]=='Value' and n[2] in nets:n[2]=k.Q(nets[n[2]])
  if n[0]=='reference':n[1]=k.Q(fresh(str(n[1])))
  if n[0] in ['global_label','label'] and n[1] in nets:n[1]=k.Q(nets[n[1]])
  for x in n:walk(x)
 walk(a);return a

def duplicate_box(root,box,dx,dy,exclude=()):
 def inside(x,y):return box[0]<=float(x)<=box[2] and box[1]<=float(y)<=box[3]
 added=[]
 for n in list(root):
  if not isinstance(n,list):continue
  ok=False
  if n[0] in ['symbol','global_label','label','junction','no_connect']:
   a=k.get(n,'at');ok=a is not None and inside(a[1],a[2])
   if n[0]=='symbol' and str(k.prop(n,'Reference')[2]) in exclude:ok=False
  elif n[0]=='wire':ok=all(inside(p[1],p[2]) for p in k.kids(k.get(n,'pts'),'xy'))
  if ok:added.append(clone(n,dx,dy))
 root.extend(added);return added
r=files['mesures_rms.kicad_sch'];k.get(r,'paper')[1]=k.Q('A3')
added=duplicate_box(r,(46,38,103,81),279.4,0)
sc=k.Sch(r,paths['mesures_rms.kicad_sch'],'mesures_rms.kicad_sch')
# Make the common coaxial take-off explicit at the new coupling capacitor.
cs=next(s for s in added if k.tag(s,'symbol') and str(k.prop(s,'Reference')[2])==refmap['C18'])
sc.net(cs,1,'RF_J1','left',2.54)
u=next(z for z in added if k.tag(z,'symbol') and k.prop(z,'Reference')[2]==refmap['U8'])
sc.net(u,15,'+5V','right')
p=sc.pp(u,11);sc.wire(p,(102.87+279.4,76.2))
for pin in [8,9]:sc.nc(u,pin)
for old,pin,net in [('C19',1,'GND'),('C26',2,'+5V'),('C22',2,'+5V')]:
 z=next(z for z in added if k.tag(z,'symbol') and k.prop(z,'Reference')[2]==refmap[old]);sc.net(z,pin,net,'right')
sc.text('VOIE J1 B - MESURE REDONDANTE / FILTRE INDEPENDANT',303,29,1)
sc.text('Prelevement RF_J1 commun ; aucune seconde terminaison 75 ohms.',300,100,1)
r=files['interverrouillage.kicad_sch'];k.get(r,'paper')[1]=k.Q('A0')
added=duplicate_box(r,(15,350,560,485),0,254)
sc=k.Sch(r,paths['interverrouillage.kicad_sch'],'interverrouillage.kicad_sch')
sc.text('CHAINE J1 B - DETECTEUR, CARRE, FILTRE, DAC ET COMPARATEUR DISTINCTS',20,584,1.5)
# Rename only the original comparator output label, retaining its consumers.
def rename_source(label,ref,pin,new):
 sym=next(s for s in k.kids(r,'symbol') if k.prop(s,'Reference')[2]==ref and k.get(s,'unit')[1]=='1');pt=sc.pp(sym,pin)
 labs=[n for n in k.kids(r,'global_label') if n[1]==label]
 n=min(labs,key=lambda n:(float(k.get(n,'at')[1])-pt[0])**2+(float(k.get(n,'at')[2])-pt[1])**2);n[1]=k.Q(new)
rename_source('HW_AVG_OK','U51',1,'AVG_A_OK')
# B negative-rail comparator is independently combined with the original.
sym=next(s for s in k.kids(r,'symbol') if k.prop(s,'Reference')[2]=='U51' and k.get(s,'unit')[1]=='2');pt=sc.pp(sym,7)
labs=[n for n in k.kids(r,'global_label') if n[1]=='HW_AVG_RANGE_TRIP'];n=min(labs,key=lambda n:(float(k.get(n,'at')[1])-pt[0])**2+(float(k.get(n,'at')[2])-pt[1])**2);n[1]=k.Q('AVG_A_RANGE_TRIP')
# Reuse exact embedded logic symbols, pin mapping and footprint.
def gate(source,inputs,out,x,y):
 origin=next(s for rr in files.values() for s in k.kids(rr,'symbol') if k.prop(s,'Reference')[2]==source)
 lib=str(k.get(origin,'lib_id')[1])
 if not any(z[1]==lib for z in k.kids(sc.libs,'symbol')):sc.libs.append(copy.deepcopy(next(z for rr in files.values() for z in k.kids(k.get(rr,'lib_symbols'),'symbol') if z[1]==lib)))
 ref=fresh('U'+str(counts['U']+1));u=sc.add(lib,ref,str(k.prop(origin,'Value')[2]),x,y,str(k.prop(origin,'Footprint')[2]))
 for pin,net in inputs:sc.net(u,pin,net)
 sc.net(u,4,out,'right');sc.net(u,5,'+3.3V','up');sc.net(u,3,'GND','down')
 counts['C']+=1;refc='C'+str(counts['C']);c=sc.add('Device:C',refc,'100nF',x+20.32,y-12.7,'Capacitor_SMD:C_0603_1608Metric');sc.net(c,1,'+3.3V','up');sc.net(c,2,'GND','down')
 return ref
logic_and=gate('U26',[(1,'AVG_A_OK'),(2,'AVG_B_OK')],'HW_AVG_OK',620,660)
logic_or=gate('U35',[(1,'AVG_A_RANGE_TRIP'),(2,'AVG_B_RANGE_TRIP')],'HW_AVG_RANGE_TRIP',740,660)
sc.text('Un depassement sur A OU B retire HW_AVG_OK. References / rails / prelevement restent communs.',590,704,1)
# Independent zero adjustments at Z2, using bounded passive injection.
# Keep pots grouped with their resistor networks and explicit calibration labels.
for orig,neg,trim,x in [('U59','AVG_NEG_BIAS','ZERO_A',620),(refmap['U59'],'AVG_B_NEG_BIAS','ZERO_B',750)]:
 u=next(s for s in k.kids(r,'symbol') if k.prop(s,'Reference')[2]==orig);p=sc.pp(u,10)
 for wire in list(k.kids(r,'wire')):
  pts=k.kids(k.get(wire,'pts'),'xy');coords=[tuple(map(float,q[1:3])) for q in pts]
  if p in coords:
   other=coords[1-coords.index(p)];r.remove(wire)
   for z in list(k.kids(r,'symbol')):
    a=k.get(z,'at')
    if str(k.prop(z,'Reference')[2]).startswith('#') and tuple(map(float,a[1:3]))==other:r.remove(z)
 sc.net(u,10,trim,'right',3.81)
 counts['RV']=counts.get('RV',0)+1;rv='RV'+str(counts['RV']);pot=sc.add('Device:R_Potentiometer',rv,'10k MULTITURN',x,760,'Potentiometer_THT:Potentiometer_Bourns_3296W_Vertical')
 sc.net(pot,1,'HW_REF2V5','up');sc.net(pot,3,neg,'down');sc.net(pot,2,trim+'_WIPER','right')
 for value,xx,net1,net2 in [('10k',x+35,trim+'_WIPER',trim),('332',x+60,trim,'GND')]:
  counts['R']+=1;rr=sc.add('Device:R','R'+str(counts['R']),value,xx,760,'Resistor_SMD:R_0603_1608Metric');sc.net(rr,1,net1,'up');sc.net(rr,2,net2,'down')
 sc.text(rv+' : regler zero puis etalonner gain / seuil / temperature.',x-25,800,1)
# Null the detector/input offset BEFORE the square, separately from Z offset.
# The common X2/Y2 control cancels the linear term of the quadratic transfer;
# the independent Z2 trim cancels its constant term. Gain is calibrated by threshold.
for orig,trim,x in [('U59','RMS_NULL_A',620),(refmap['U59'],'RMS_NULL_B',750)]:
 u=next(s for s in k.kids(r,'symbol') if k.prop(s,'Reference')[2]==orig)
 for pin in [2,7]:
  pt=sc.pp(u,pin)
  for wire0 in list(k.kids(r,'wire')):
   coords=[tuple(map(float,q[1:3])) for q in k.kids(k.get(wire0,'pts'),'xy')]
   if pt in coords:
    other=coords[1-coords.index(pt)];r.remove(wire0)
    for z in list(k.kids(r,'symbol')):
     if str(k.prop(z,'Reference')[2]).startswith('#') and tuple(map(float,k.get(z,'at')[1:3]))==other:r.remove(z)
  sc.net(u,pin,trim,'left',3.81)
 counts['RV']+=1;rv='RV'+str(counts['RV']);pot=sc.add('Device:R_Potentiometer',rv,'10k MULTITURN',x,725,'Potentiometer_THT:Potentiometer_Bourns_3296W_Vertical')
 sc.net(pot,1,'HW_REF2V5','up');sc.net(pot,3,'GND','down');sc.net(pot,2,trim+'_WIPER','right')
 for value,xx,net1,net2 in [('10k',x+35,trim+'_WIPER',trim),('332',x+60,trim,'GND')]:
  counts['R']+=1;rr=sc.add('Device:R','R'+str(counts['R']),value,xx,725,'Resistor_SMD:R_0603_1608Metric');sc.net(rr,1,net1,'up');sc.net(rr,2,net2,'down')
 sc.text(rv+' : null RMS / terme lineaire ; puis regler Z2.',x-25,743,1)
# Rapid divider ratio ~1/5 for the proposed -46 dB external sample.
rfast=files['detection_rapide.kicad_sch']
for u in k.kids(rfast,'symbol'):
 if k.prop(u,'Reference')[2] in ['R11','R60']:k.prop(u,'Value')[2]=k.Q('8.87k')
 if k.prop(u,'Reference')[2] in ['R111','R116']:k.prop(u,'Value')[2]=k.Q('2k')
 if k.prop(u,'Reference')[2] in ['R112','R117']:k.prop(u,'Value')[2]=k.Q('1.91k')
for n,r0 in files.items():
 if n!='board_safety.kicad_sch':(B/n).write_text(k.out(r0)+'\n',encoding='utf8')
Path('output/redundancy_20261029').mkdir(parents=True,exist_ok=True)
Path('output/redundancy_20261029/changes.json').write_text(json.dumps(dict(duplicates=refmap,logic_and=logic_and,logic_or=logic_or,net_map=nets),indent=2),encoding='utf8')
print(json.dumps(dict(duplicates=refmap,logic_and=logic_and,logic_or=logic_or),indent=2))

import runpy
runpy.run_path(str(Path(__file__).with_name("tidy_trim_networks_20261029.py")),run_name="__main__")
