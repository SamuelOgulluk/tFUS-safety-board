"""Verify current guide coverage, live source hashes, links, annotations and MCU routes."""
from pathlib import Path
import sys,json,re,hashlib,csv,collections,xml.etree.ElementTree as E
from urllib.parse import unquote
import pypdfium2 as pdfium
R=Path(__file__).resolve().parents[2];O=R/(sys.argv[1] if len(sys.argv)>1 else 'output/guide_actuel')
P=json.loads((O/'guide_verification.json').read_text(encoding='utf8'))
for name,h in P['native_sha256'].items():assert hashlib.sha256((R/'hardware/board_safety'/name).read_bytes()).hexdigest()==h,name
X=E.parse(O/'netlist.xml');pn={(n.get('ref'),n.get('pin')):net.get('name') for net in X.findall('./nets/net') for n in net.findall('node')}
rows=list(csv.DictReader((R/'firmware/stm32f401/pinmap.csv').open(encoding='utf-8-sig'),delimiter=';'))
sock=list(csv.DictReader((R/'documentation/support_nucleo_brochage.csv').open(encoding='utf-8-sig'),delimiter=';'))
for row in rows:
 assert pn['J5',row['J5']]==row['Net']
 matches=[s for s in sock if s['Net']==row['Net']];assert len(matches)==1,row
 assert pn[matches[0]['Socket'],matches[0]['Socket_pad']]==row['Net'],row
sys.path.insert(0,str(R/'hardware/tools'));import kicad_edit as k
D=collections.defaultdict(list)
for filename in P['native_sha256']:
 root=k.parse((R/'hardware/board_safety'/filename).read_text(encoding='utf8'))
 for sym in k.kids(root,'symbol'):
  D[(str(k.prop(sym,'Reference')[2]),str(k.get(sym,'unit')[1]))].append({'sheet':filename,'position_mm':k.get(sym,'at')[1:3]})
P['duplicate_annotation_references']=[{'reference':ref,'unit':unit,'instances':v} for (ref,unit),v in D.items() if len(v)>1]
s=(O/'index.html').read_text(encoding='utf8');ids=set(re.findall(r'id="([^"]+)"',s));checked=0
for path in re.findall(r'(?:href|src)="([^"]+)"',s):
 if path.startswith(('http:','https:','data:')):continue
 if path.startswith('#'):assert path[1:] in ids,path;continue
 target=(O/unquote(path.split('#')[0])).resolve();assert target.exists(),str(target);checked+=1
assert len(re.findall(r'<article ',s))==P['explained_groups']
assert not any(text in s for text in ['0,1987','43 circuits intégrés','Le firmware de configuration n’est pas développé ici.','Il reste disponible même lorsque la chaîne de protection moyenne travaille de manière autonome.'])
pdf=pdfium.PdfDocument(str(O/'guide_illustre_carte.pdf'));outside=[]
for i in range(len(pdf)):
 page=pdf[i];tp=page.get_textpage();w,h=page.get_width(),page.get_height()
 for char in range(tp.count_chars()):
  x1,y1,x2,y2=tp.get_charbox(char)
  if x1 < -1 or y1 < -1 or x2>w+1 or y2>h+1:outside.append({'page':i+1,'char':char,'box':[x1,y1,x2,y2]})
 tp.close();page.close()
assert not outside,outside[:8]
P['guide_pages']=len(pdf);pdf.close();P.update(guide_date='2026-11-03',firmware_signal_routes_checked=len(rows),local_links_checked=checked,all_PDF_text_within_page=True,qualification_on_hardware_performed=False)
P['ADC_channels']=['RMS J1','RMS J2','Seuil haut J1','Seuil bas J1','Seuil haut J2','Seuil bas J2','+5V / 2','+3.3V / 2']
(O/'guide_verification.json').write_text(json.dumps(P,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({k:P[k] for k in ['guide_pages','physical_components','IC_packages','explained_groups','firmware_signal_routes_checked','local_links_checked','all_PDF_text_within_page']},indent=2))
