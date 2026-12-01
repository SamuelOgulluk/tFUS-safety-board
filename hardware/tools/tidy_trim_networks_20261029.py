"""Layout-only: draw the four trim networks as connected local circuits."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent));import kicad_edit as k
B=Path('hardware/board_safety');fn='interverrouillage.kicad_sch';r=k.parse((B/fn).read_text(encoding='utf8'));main=k.parse((B/'board_safety.kicad_sch').read_text(encoding='utf8'));rid=str(k.get(main,'uuid')[1]);sh=next(s for s in k.kids(main,'sheet') if k.prop(s,'Sheetfile')[2]==fn);sc=k.Sch(r,'/'+rid+'/'+str(k.get(sh,'uuid')[1]),fn)
for rv,rs,rg,wname,oname in [('RV1','R168','R169','ZERO_A_WIPER','ZERO_A'),('RV2','R170','R171','ZERO_B_WIPER','ZERO_B'),('RV3','R172','R173','RMS_NULL_A_WIPER','RMS_NULL_A'),('RV4','R174','R175','RMS_NULL_B_WIPER','RMS_NULL_B')]:
 pot,series,shunt=[sc.syms[z] for z in [rv,rs,rg]]
 if k.get(series,'at')[3]=='90':continue
 pins=[sc.pp(pot,2)]+[sc.pp(series,p) for p in [1,2]]+[sc.pp(shunt,p) for p in [1,2]]
 endpoints=[]
 for wire in list(k.kids(r,'wire')):
  pts=[tuple(map(float,x[1:3])) for x in k.kids(k.get(wire,'pts'),'xy')]
  if any(p in pts for p in pins):
   endpoints.extend(pts);r.remove(wire)
 for lab in list(k.kids(r,'global_label')):
  if tuple(map(float,k.get(lab,'at')[1:3])) in endpoints:r.remove(lab)
 k.get(series,'at')[3]='90';x,y=map(float,k.get(series,'at')[1:3])
 for key,yy in [('Reference',y-5.08),('Value',y-2.54)]:
  a=k.get(k.prop(series,key),'at');a[1:]=[k.num(x),k.num(yy),'0']
 sy=float(k.get(shunt,'at')[2])+12.7;k.get(shunt,'at')[2]=k.num(sy);sx=float(k.get(shunt,'at')[1])
 for key,yy in [('Reference',sy-1.27),('Value',sy+1.27)]:
  pr=k.prop(shunt,key);k.get(pr,'at')[1:]=[k.num(sx+3.81),k.num(yy),'0'];ef=k.get(pr,'effects');j=k.get(ef,'justify')
  if j:j[1:] = ['left']
  else:ef.append(['justify','left'])
 a=sc.pp(pot,2);b=sc.pp(series,1);sc.wire(a,b);sc.label(wname,(a[0]+12.7,a[1]))
 c=sc.pp(series,2);top=sc.pp(shunt,1);junction=(top[0],c[1]);sc.wire(c,junction);sc.wire(junction,top);sc.dot(junction)
 end=(junction[0]+10.16,junction[1]);sc.wire(junction,end);sc.label(oname,end);sc.net(shunt,2,'GND','down')
# Keep horizontal-resistor captions horizontal and lift long net labels off the wire.
for rv,rs,wname in [('RV1','R168','ZERO_A_WIPER'),('RV2','R170','ZERO_B_WIPER'),('RV3','R172','RMS_NULL_A_WIPER'),('RV4','R174','RMS_NULL_B_WIPER')]:
 series=sc.syms[rs]
 for key in ['Reference','Value']:k.get(k.prop(series,key),'at')[3]='90'
 lab=next(z for z in k.kids(r,'global_label') if z[1]==wname)
 a=k.get(lab,'at');x,y=map(float,a[1:3]);row=sc.pp(sc.syms[rv],2)[1]
 if abs(y-row)<.001:
  a[2]=k.num(y-8.89);sc.wire((x,y),(x,y-8.89));sc.dot((x,y))
(B/fn).write_text(k.out(r)+'\n',encoding='utf8')
print('Four trim circuits connected visually; component values and intended connections unchanged.')
