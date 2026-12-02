import pcbnew,re,os,json
b=pcbnew.LoadBoard('board_safety.kicad_pcb');mm=pcbnew.ToMM
D3='C:/Program Files/KiCad/10.0/share/kicad/3dmodels'
def zmax(path):
    if not os.path.exists(path): return None
    t=open(path,encoding='latin-1',errors='ignore').read()
    z=[float(m) for m in re.findall(r"CARTESIAN_POINT\s*\(\s*'[^']*'\s*,\s*\(\s*[-\d.E+]+\s*,\s*[-\d.E+]+\s*,\s*([-\d.E+]+)\s*\)",t)]
    return max(z) if z else None
fallback=[('AQZ197',20.5),('BNC',16.0),('RECOM',11.0),('TSR0.5',10.2),('TRACO',10.2),('SO-4',2.5),('SOIC-4',2.5),('TestPoint',0.2),('MountingHole',0.0),('TO-220',19.1),('PinSocket',8.5),('SOT-23',1.5),('R_0603',0.6),('C_0603',0.9),('SO-PowerPAD',1.8),('WSON',0.8),('JST_PHD',9.0),('SOIC-14',1.75)]
comps=[]
for f in b.GetFootprints():
    h=None
    for m in f.Models():
        fn=m.m_Filename.replace('${KICAD10_3DMODEL_DIR}',D3).replace('${KICAD9_3DMODEL_DIR}',D3)
        if fn.lower().endswith('.wrl'): fn=fn[:-4]+'.step'
        v=zmax(fn)
        if v is not None: h=max(h or 0,v*m.m_Scale.z+m.m_Offset.z)
    fpn=f.GetFPIDAsString().split(':')[-1]
    src='step'
    if h is None:
        for k,v in fallback:
            if k in fpn or k in f.GetValue(): h=v;src='fallback';break
        else: h=2.0;src='default'
    bb=f.GetBoundingBox(False)
    comps.append(dict(ref=f.GetReference(),fp=fpn,x0=mm(bb.GetX()),y0=mm(bb.GetY()),x1=mm(bb.GetRight()),y1=mm(bb.GetBottom()),h=round(h,2),src=src,x=mm(f.GetX()),y=mm(f.GetY()),rot=f.GetOrientationDegrees()))
bb=b.GetBoardEdgesBoundingBox()
ys=set();xs=set()
for d in b.GetDrawings():
    if d.GetLayer()==pcbnew.Edge_Cuts:
        for p in (d.GetStart(),d.GetEnd()): ys.add(round(mm(p.y),2));xs.add(round(mm(p.x),2))
ys=sorted(ys)
y1main=ys[-2] if len(ys)>2 and ys[-1]-ys[-2]>3 else ys[-1]
tab=None
if y1main<ys[-1]:
    # tab: x positions of the vertical segments between y1main and the bottom
    tx=sorted(set(round(mm(p.x),2) for d in b.GetDrawings() if d.GetLayer()==pcbnew.Edge_Cuts for p in (d.GetStart(),d.GetEnd()) if abs(mm(p.y)-ys[-1])<0.01))
    tab=dict(x0=tx[0],x1=tx[-1],y0=y1main,y1=ys[-1])
out=dict(board=dict(x0=mm(bb.GetX()),y0=mm(bb.GetY()),x1=mm(bb.GetRight()),y1=mm(bb.GetBottom()),y1main=y1main,tab=tab,t=1.6),comps=comps)
import sys
json.dump(out,open(sys.argv[1] if len(sys.argv)>1 else 'pcb.json','w'))   # usage : (dans hardware/board_safety/) kicad python ../enclosure/tools/export_pcb.py ../enclosure/tools/pcb.json
print(len(comps),'components ; hors bord de carte :',[(c['ref'],round(c['x0'],1),round(c['y0'],1),round(c['x1'],1),round(c['y1'],1)) for c in comps if c['x0']<out['board']['x0']-0.3 or c['x1']>out['board']['x1']+0.3 or c['y0']<out['board']['y0']-0.3 or c['y1']>out['board']['y1']+0.3])
print('hauteurs >8 mm :',sorted([(c['ref'],c['h']) for c in comps if c['h']>8],key=lambda t:-t[1]))
