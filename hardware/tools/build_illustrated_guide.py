"""Build vector-annotated native schematic views and the exhaustive French guide."""
from pathlib import Path
import sys,math,io,copy,json,html,hashlib,collections,xml.etree.ElementTree as E,csv
import kicad_edit as k
from guide_carte_content_current import GROUPS
from pypdf import PdfReader,PdfWriter
from pypdf.generic import RectangleObject
import pypdfium2 as pdfium
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Image,PageBreak,KeepTogether,Table,TableStyle
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT
R=Path(__file__).resolve().parents[2];O=R/(sys.argv[sys.argv.index('--output-dir')+1] if '--output-dir' in sys.argv else 'output/guide_actuel');I=O/'images';I.mkdir(exist_ok=True)
NAMES=['board_safety','mesures_rms','detection_rapide','interverrouillage','interface_tomco','monitoring_adc','support_nucleo']
TITLES=['Alimentations et liaison STM32','Mesures RMS et puissance moyenne','Détection RF rapide et seuils','Surveillances, armement et coupure','Interface vers l’amplificateur','Acquisition et retours de diagnostic','Support de la Nucleo F401RE']
roots=[k.parse((R/'hardware/board_safety'/(n+'.kicad_sch')).read_text(encoding='utf8')) for n in NAMES]
x=E.parse(O/'netlist.xml').getroot();comps={n.get('ref'):n for n in x.findall('./components/comp')}
def parts(x):return {n.get('ref'):(n.findtext('value'),n.findtext('footprint'),n.find('libsource').get('lib'),n.find('libsource').get('part')) for n in x.findall('./components/comp')}
def partitions(x):return {frozenset((p.get('ref'),p.get('pin')) for p in n.findall('node')) for n in x.findall('./nets/net')}
erc=json.loads((O/'erc.json').read_text(encoding='utf8'));erc_count=sum(len(sh['violations']) for sh in erc['sheets']);component_count=len(comps);ic_count=sum(r.startswith('U') for r in comps);count_line=f'{component_count} repères · {ic_count} références U · {len(GROUPS)} groupes · {len(NAMES)} feuilles'
syms={}
for i,r in enumerate(roots):
 for s in k.kids(r,'symbol'):
  ref=str(k.prop(s,'Reference')[2]);u=int(k.get(s,'unit')[1])
  if ref in comps:syms[ref,u]=(i,s)
seen=collections.defaultdict(list)
for g in GROUPS:
 g['members']=[]
 for t in g['refs']:
  ref,_,u=t.partition('@');ps=[(ref,int(u))] if u else [p for p in syms if p[0]==ref]
  assert ps,(g['code'],t)
  for p in ps:
   assert p in syms and syms[p][0]==g['sheet'],(g['code'],p)
   seen[p].append(g['code']);g['members'].append(p)
assert set(seen)==set(syms);assert all(len(v)==1 for v in seen.values());assert len(comps)>0
assert not any(n[1]=='GND' for r in roots for n in k.kids(r,'global_label'))
pdfmetrics.registerFont(TTFont('Arial','C:/Windows/Fonts/arial.ttf'));pdfmetrics.registerFont(TTFont('ArialB','C:/Windows/Fonts/arialbd.ttf'))
BLUE=colors.HexColor('#145e91');INK=colors.HexColor('#17344a');MUTED=colors.HexColor('#526776')
PDF_BYTES=(O/'schemas_compacts.pdf').read_bytes();reader=PdfReader(io.BytesIO(PDF_BYTES));native=pdfium.PdfDocument(str(O/'schemas_compacts.pdf'))
def point(s,p):
 a=k.get(s,'at');px,py=map(float,p);py=-py;m=k.get(s,'mirror')
 if m:
  if m[1]=='y':px=-px
  if m[1]=='x':py=-py
 t=math.radians(float(a[3]));return float(a[1])+px*math.cos(t)+py*math.sin(t),float(a[2])-px*math.sin(t)+py*math.cos(t)
def bbox(i,s):
 libid=k.get(s,'lib_id')[1];lib=next(z for z in k.kids(k.get(roots[i],'lib_symbols'),'symbol') if z[1]==libid);u=int(k.get(s,'unit')[1]);pts=[]
 for sub in k.kids(lib,'symbol'):
  if int(str(sub[1]).split('_')[-2]) not in [0,u]:continue
  def rec(z):
   if not isinstance(z,list):return
   if z[0] in ['at','start','end','xy','center'] and len(z)>2:
    try:pts.append(point(s,(float(z[1]),float(z[2]))))
    except (ValueError,TypeError):pass
   for t in z:rec(t)
  for child in sub[2:]:rec(child)
 for p in k.kids(s,'property'):
  ef=k.get(p,'effects')
  if k.get(p,'hide') or (ef and ('hide' in ef or k.get(ef,'hide'))):continue
  if p[1] not in ['Reference','Value']:continue
  a=k.get(p,'at');px,py=map(float,a[1:3]);font=k.get(ef,'font') if ef else None;size=k.get(font,'size') if font else None;sz=float(size[1]) if size else 1.27
  width=max(2,len(str(p[2]))*.62*sz);h=sz*1.5;angle=(float(a[3])-float(k.get(s,'at')[3]))%180
  if 45<angle<135:width,h=h,width
  just=k.get(ef,'justify') if ef else None
  if just and 'left' in just:x1,x2=px,px+width
  elif just and 'right' in just:x1,x2=px-width,px
  else:x1,x2=px-width/2,px+width/2
  pts.extend([(x1,py-h/2),(x2,py+h/2)])
 if not pts:pts=[tuple(map(float,k.get(s,'at')[1:3]))]
 return min(p[0] for p in pts),min(p[1] for p in pts),max(p[0] for p in pts),max(p[1] for p in pts)
boxes={p:bbox(i,s) for p,(i,s) in syms.items()}
def groupbox(g):
 bs=[boxes[p] for p in g['members']];pw=float(reader.pages[g['sheet']].mediabox.width)/mm;ph=float(reader.pages[g['sheet']].mediabox.height)/mm
 left=24 if g['code']=='S19' else 13 if g['code'] in ['P08','P09','P10'] else 7
 top=14 if g['code'] in ['P08','P09','P10'] else 7
 return [max(8,min(b[0] for b in bs)-left),max(8,min(b[1] for b in bs)-top),min(pw-8,max(b[2] for b in bs)+9),min(ph-8,max(b[3] for b in bs)+9)]
def overlay(i,gs):
 page=reader.pages[i];w,h=map(float,[page.mediabox.width,page.mediabox.height]);buf=io.BytesIO();c=canvas.Canvas(buf,pagesize=(w,h));c.setStrokeColor(BLUE)
 for g in gs:
  x1,y1,x2,y2=g['box'];xx=x1*mm;yy=h-y2*mm;ww=(x2-x1)*mm;hh=(y2-y1)*mm
  c.setLineWidth(.85);c.roundRect(xx,yy,ww,hh,2*mm,stroke=1,fill=0)
  tw=pdfmetrics.stringWidth(g['code'],'ArialB',9)+10;c.setFillColor(BLUE);c.roundRect(xx+1,yy+hh-14,tw,13,2,stroke=0,fill=1);c.setFillColor(colors.white);c.setFont('ArialB',9);c.drawString(xx+6,yy+hh-10.5,g['code'])
 c.save();return PdfReader(io.BytesIO(buf.getvalue())).pages[0]
def render_page(pg,path,target=1800):
 w=PdfWriter();w.add_page(pg);b=io.BytesIO();w.write(b);doc=pdfium.PdfDocument(b.getvalue());p=doc[0];scale=min(target/p.get_width(),2000/p.get_height());p.render(scale=scale).to_pil().save(path);p.close();doc.close()
for g in GROUPS:
 g['box']=groupbox(g);i=g['sheet'];pg=PdfReader(io.BytesIO(PDF_BYTES)).pages[i];pg.merge_page(overlay(i,[g]));x1,y1,x2,y2=g['box'];pw=float(pg.mediabox.width)/mm;ph=float(pg.mediabox.height)/mm
 crop=RectangleObject([max(0,x1-12)*mm,max(0,ph-y2-6)*mm,min(pw,x2+12)*mm,min(ph,ph-y1+6)*mm]);pg.mediabox=crop;pg.cropbox=crop
 g['image']='images/'+g['code']+'.png';
 if '--reuse-images' not in sys.argv:render_page(pg,O/g['image'])
 print('image',g['code'],flush=True)
for i in range(len(NAMES)):
 pg=PdfReader(io.BytesIO(PDF_BYTES)).pages[i];pg.merge_page(overlay(i,[g for g in GROUPS if g['sheet']==i]));
 if '--reuse-images' not in sys.argv:render_page(pg,I/('feuille'+str(i)+'.png'),2400)
 if '--qa-native' in sys.argv:native[i].render(scale=1.25).to_pil().save(O/('page'+str(i)+'.png'))
# Exact reference index, including a distinct entry for each native symbol unit.
with (O/'index_composants.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f,delimiter=';');w.writerow(['Repère','Unité','Valeur','Groupe','Feuille'])
 for p,gs in sorted(seen.items()):w.writerow([p[0],p[1],comps[p[0]].findtext('value'),gs[0],NAMES[syms[p][0]]])
styles={
 'title':ParagraphStyle('title',fontName='ArialB',fontSize=25,leading=30,textColor=INK,spaceAfter=12),
 'h1':ParagraphStyle('h1',fontName='ArialB',fontSize=16,leading=20,textColor=INK,spaceAfter=9),
 'body':ParagraphStyle('body',fontName='Arial',fontSize=9.7,leading=14,textColor=INK,spaceAfter=7),
 'small':ParagraphStyle('small',fontName='Arial',fontSize=8,leading=11,textColor=MUTED,spaceAfter=6),
 'role':ParagraphStyle('role',fontName='ArialB',fontSize=10.5,leading=15,textColor=BLUE,spaceAfter=8),
 'note':ParagraphStyle('note',fontName='Arial',fontSize=9,leading=13,textColor=INK,backColor=colors.HexColor('#eef4f8'),borderPadding=7,spaceBefore=6,spaceAfter=10),
}
def esc(s):return html.escape(str(s))
def P(s,kind='body'):return Paragraph(esc(s),styles[kind])
def imageflow(path,mw=178*mm,mh=90*mm):
 from PIL import Image as PILImage
 with PILImage.open(path) as im:w,h=im.size
 q=min(mw/w,mh/h);return Image(str(path),w*q,h*q)
def reftext(g):
 out=[]
 for t in g['refs']:
  ref,_,u=t.partition('@');out.append(t+' : '+comps[ref].findtext('value'))
 return ' ; '.join(out)
story=[];page_for={};sheet_page={}
def page_header(c,doc):
 c.setStrokeColor(colors.HexColor('#d5e0e7'));c.line(16*mm,282*mm,194*mm,282*mm);c.setFont('Arial',8);c.setFillColor(MUTED);c.drawString(16*mm,286*mm,'CARTE DE SÉCURITÉ RF  /  GUIDE DES SCHÉMAS  /  03.11.2026');c.drawString(16*mm,11*mm,f'Révision : {component_count} repères • vues issues des schémas natifs');c.drawRightString(194*mm,11*mm,str(doc.page))
class GuideDoc(SimpleDocTemplate):
 def afterFlowable(self,f):
  if hasattr(f,'anchor_code'):
   self.canv.bookmarkPage(f.anchor_code);self.canv.addOutlineEntry(f.anchor_title,f.anchor_code,level=f.anchor_level,closed=False)
   page_for[f.anchor_code]=self.page

def heading(text,anchor,level=1):
 p=P(text,'h1');p.anchor_code=anchor;p.anchor_title=text;p.anchor_level=level;return p
story += [P('Guide de la carte de sécurité RF','title'),P('3 novembre 2026 · '+count_line,'role'),P('Les illustrations sont régénérées depuis les sept feuilles KiCad actuelles. Chaque groupe est encadré et expliqué ; la recherche HTML et l’index permettent de retrouver un repère.'),P('La voie rapide matérielle compare les prélèvements J1/J2 à quatre seuils réglés par DAC. Les gammes ×1/×10, le verrou à acquittement physique, le watchdog et les deux contacts d’arrêt d’urgence participent à la coupure. La Nucleo calcule les moyennes de puissance à partir des tensions RMS.'),P('Cette révision inclut le support Nucleo, le pré-régulateur 6,5 V, l’étirement OV_TRIP et le pont RMS 4,99 kΩ / 20 kΩ. Les descriptions suivent ces valeurs actuelles. Aucun schéma ni PCB n’est modifié pour produire ce guide.'),P('ERC configuré : '+str(erc_count)+' violation(s). L’export KiCad signale aussi des doublons de repères cachés d’alimentation ; ils sont conservés et listés dans le rapport. La validation électrique et acoustique sur banc reste nécessaire.','note'),P(f'Les {component_count} repères comprennent notamment le connecteur de service J5 non monté et les fixations. Le nombre de références U provient de la netlist ; il ne compte pas séparément chaque porte d’un même boîtier.','small'),PageBreak()]
story += [heading('Firmware et voies de mesure','firmware',0),P('Le firmware STM32F401RE est développé et compilé : acquisition ADC1 avec DMA, deux moyennes numériques sur J1, seuils DAC, sélection des gammes, watchdogs, protocole série et contrôle du blanking.'),P('ADC1 interne : PA0 = RMS J1 et PA1 = RMS J2, 200 000 paires/s nominales. MCP3208 externe : CH0/CH1 = RMS J1/J2 ; CH2/CH3 = seuils haut/bas J1 ; CH4/CH5 = seuils haut/bas J2 ; CH6 = +5 V/2 ; CH7 = +3,3 V/2. Le MCP3208 effectue un scan nominal de 8 ms.'),P('La fenêtre courte est configurable de 1 à 1 000 ms ; la fenêtre longue est de 10 s. Le calcul porte sur le carré de la tension RMS calibrée et inclut une borne conservatrice basée sur le plafond programmé et le temps GATE. Les ADC ne numérisent pas directement la porteuse RF.'),P('Les trois images du firmware ont été compilées et les onze tests Python ont passé le 2 novembre. Les tests C complémentaires restent bloqués par Windows. Aucune image n’a été flashée et les délais des interruptions n’ont pas été mesurés sur carte. Le profil fourni est synthétique ; la production refuse de l’utiliser.','note'),P('Les coefficients du profil doivent correspondre au schéma actuel, notamment au pont RMS maintenant proche de 0,80 et au montage Nucleo réintégré. Le rapport matériel antérieur à ces changements ne suffit pas à qualifier cette révision. Les diagnostics PC et la procédure de banc sont dans firmware/stm32f401/README.md et ACCEPTATION_BANC.md.','small'),PageBreak()]

# Overview and individual groups, with a fixed page boundary for each explanation.
for i in range(len(NAMES)):
 story.append(heading(str(i+1)+'. '+TITLES[i],'sheet'+str(i),0));story.append(imageflow(I/('feuille'+str(i)+'.png'),178*mm,116*mm));story.append(Spacer(1,4*mm))
 for g in [g for g in GROUPS if g['sheet']==i]:story.append(P(g['code']+' — '+g['title'],'small'))
 story.append(P('Les pages suivantes reprennent chaque cadre séparément, avec la liste exacte des composants et l’explication de leur rôle.','small'));story.append(PageBreak())
 for g in [g for g in GROUPS if g['sheet']==i]:
  h=heading(g['code']+' — '+g['title'],g['code'],1);body=[P(g['role'],'role')]
  body += [P(t) for t in g['details']]
  body += [P('Signaux : '+g['signals'])] if g['signals'] else []
  if g['formula']:body.append(P(g['formula'],'role'))
  if g['note']:body.append(P(g['note'],'note'))
  body.append(P('Composants — '+reftext(g),'small'))
  if g['source']:body.append(Paragraph('Fabricant : <link href="'+esc(g['source'])+'" color="#145e91">fiche officielle</link>',styles['small']))
  textheight=sum(f.wrap(178*mm,1000)[1]+f.getSpaceBefore()+f.getSpaceAfter() for f in [h]+body)
  imageheight=min(105*mm,max(42*mm,252*mm-textheight-8*mm))
  story += [h,imageflow(O/g['image'],178*mm,imageheight),Spacer(1,3*mm)]+body+[PageBreak()]
# Index compact, one physical component may list several groups if its units are split.
story += [heading(f'Index des {component_count} repères','index',0),P(f'Rechercher un repère dans la version HTML permet d’accéder à son groupe. L’index CSV couvre {len(syms)} unités de symbole.','small')]
for prefix in ['U','J','R','C','D','Q','RV','SW','TP','H']:
 refs=[r for r in comps if ''.join(c for c in r if not c.isdigit())==prefix];refs.sort(key=lambda r:int(''.join(c for c in r if c.isdigit())))
 if not refs:continue
 head=P(prefix+' — '+str(len(refs))+' repères','role');head.keepWithNext=True;story.append(head)
 cells=[]
 for ref in refs:
  codes=sorted({code for p,gs in seen.items() if p[0]==ref for code in gs})
  links=', '.join('<link href="#'+code+'" color="#145e91">'+code+'</link>' for code in codes)
  cells.append(Paragraph('<b>'+esc(ref)+'</b> · '+links,styles['small']))
 rows=[cells[i:i+3]+['']*(3-len(cells[i:i+3])) for i in range(0,len(cells),3)]
 table=Table(rows,colWidths=[178*mm/3]*3,hAlign='LEFT')
 table.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),0),('RIGHTPADDING',(0,0),(-1,-1),5),('TOPPADDING',(0,0),(-1,-1),1),('BOTTOMPADDING',(0,0),(-1,-1),1)]))
 story.append(table);story.append(Spacer(1,3*mm))

doc=GuideDoc(str(O/'guide_illustre_carte.pdf'),pagesize=(210*mm,297*mm),leftMargin=16*mm,rightMargin=16*mm,topMargin=21*mm,bottomMargin=19*mm,title='Carte de sécurité RF — Guide illustré des 57 groupes',author='Projet circuit_safety')
doc.build(story,onFirstPage=page_header,onLaterPages=page_header)
# Searchable standalone guide, images kept as ordinary adjacent files.
nav='<a href="#firmware">Firmware et mesures ADC</a>'+''.join('<a href="#sheet'+str(i)+'">'+str(i+1)+'. '+esc(t)+'</a>' for i,t in enumerate(TITLES))
articles=[]
for i in range(len(NAMES)):
 articles.append('<section id="sheet'+str(i)+'"><h2>'+str(i+1)+'. '+esc(TITLES[i])+'</h2><a href="images/feuille'+str(i)+'.png" target="_blank"><img class="overview" src="images/feuille'+str(i)+'.png" alt="Vue annotée de la feuille"></a></section>')
 for g in [g for g in GROUPS if g['sheet']==i]:
  refs=' '.join(sorted({r for r,u in g['members']}));body=''.join('<p>'+esc(t)+'</p>' for t in g['details']);src='<a href="'+esc(g['source'])+'">Fiche fabricant officielle</a>' if g['source'] else ''
  articles.append('<article id="'+g['code']+'" data-search="'+esc((g['code']+' '+g['title']+' '+refs+' '+g['role']+' '+reftext(g)).lower())+'"><h3><span>'+g['code']+'</span> '+esc(g['title'])+'</h3><p class="role">'+esc(g['role'])+'</p><a href="'+g['image']+'" target="_blank"><img loading="lazy" src="'+g['image']+'" alt="Groupe '+g['code']+' encadré sur le schéma natif"></a>'+body+'<p><b>Signaux :</b> '+esc(g['signals'])+'</p>'+('<p class="formula">'+esc(g['formula'])+'</p>' if g['formula'] else '')+('<aside>'+esc(g['note'])+'</aside>' if g['note'] else '')+'<details open><summary>Composants du groupe</summary><p class="refs">'+esc(reftext(g))+'</p></details><p class="source">'+src+' · Guide PDF p. '+str(page_for[g['code']])+'</p></article>')
css='''*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:#f5f7fa;color:#183247;font:16px/1.6 system-ui,sans-serif}nav{position:fixed;width:260px;inset:0 auto 0 0;background:white;padding:28px 22px;border-right:1px solid #d8e2ea;overflow:auto}nav a{display:block;color:#145e91;text-decoration:none;margin:14px 0}main{max-width:1250px;margin-left:260px;padding:36px 42px}h1{font-size:34px;line-height:1.15}h2{font-size:26px;margin-top:45px}h3{font-size:22px;margin-top:0}h3 span{color:#145e91}article{background:white;padding:26px 30px;margin:26px 0;border:1px solid #dae3ea;border-radius:12px;scroll-margin-top:20px}img{width:100%;height:auto;display:block;border:1px solid #dce5eb;border-radius:5px;background:white}.role{color:#145e91;font-weight:650}.formula,aside{background:#eef4f8;padding:14px 18px;border-radius:5px}.refs,.source{font-size:13px;color:#526776}input{width:100%;padding:10px;border:1px solid #bacbd8;border-radius:5px}header p{max-width:78ch}.links a{display:inline-block;margin-right:20px;color:#145e91}.overview{margin:15px 0}#count{font-size:13px;color:#526776}details{margin-top:18px}summary{cursor:pointer;font-weight:600}@media(max-width:850px){nav{position:static;width:auto;border-bottom:1px solid #dae3ea}nav a{display:inline-block;margin:6px 12px 6px 0;font-size:14px}main{margin:0;padding:22px 15px}article{padding:20px 16px}h1{font-size:28px}}@media print{nav{display:none}main{margin:0}article{break-inside:avoid}}'''
intro='<header><h1>Guide de la carte de sécurité RF</h1><p>3 novembre 2026</p><p class="role">'+esc(count_line)+'</p><p>Illustrations régénérées depuis les sept feuilles KiCad actuelles : RMS, voies RF rapides, gammes, seuils, sécurités, alimentations et support Nucleo. Chaque groupe est encadré et expliqué.</p><aside>ERC configuré : '+str(erc_count)+' violation(s). KiCad signale aussi des doublons de repères cachés d’alimentation, listés dans le rapport. Les calibrations, les délais et les pannes réelles restent à vérifier sur banc.</aside><p class="links"><a href="schemas_compacts.pdf">Schémas PDF</a><a href="guide_illustre_carte.pdf">Guide PDF</a><a href="index_composants.csv">Index des composants</a><a href="guide_verification.json">Vérifications du guide</a><a href="../../docs/achats/BOM_achat_safety_20261102.xlsx">Nomenclature d’achat</a></p><p>Clique sur une image pour l’agrandir ou cherche un repère dans le menu.</p></header><section id="firmware"><h2>Firmware et mesures ADC</h2><p>Le firmware F401RE est développé et compilé : acquisition RMS, moyennes courte et 10 s sur J1, réglage des seuils, gammes, watchdogs et liaison PC. Les trois variantes compilent ; onze tests Python ont passé le 2 novembre. Les tests C complémentaires restent bloqués par Windows ; aucun essai sur carte n’a été effectué.</p><p><b>ADC1 interne :</b> PA0 = RMS J1 ; PA1 = RMS J2 ; 200 000 paires/s nominales avec DMA. <b>MCP3208 :</b> CH0/CH1 = RMS J1/J2 ; CH2/CH3 = seuils haut/bas J1 ; CH4/CH5 = seuils haut/bas J2 ; CH6 = +5 V/2 ; CH7 = +3,3 V/2. Scan externe nominal de 8 ms.</p><p>Le profil fourni est synthétique : la production reste inhibée. La calibration doit correspondre au pont RMS actuel à 0,80 et au montage Nucleo réintégré ; le bilan matériel antérieur ne qualifie pas ces changements.</p><p class="links"><a href="../../firmware/stm32f401/README.md">Sources et fonctionnement du firmware</a><a href="../../firmware/stm32f401/ACCEPTATION_BANC.md">Procédure de banc</a><a href="../firmware_20261102/firmware_stm32f401_20261102.zip">Paquet compilé du 2 novembre</a></p></section>' 
script='''const input=document.querySelector('input');input.addEventListener('input',()=>{let q=input.value.toLocaleLowerCase().trim(),n=0;document.querySelectorAll('article').forEach(a=>{let show=!q||a.dataset.search.includes(q);a.hidden=!show;if(show)n++});document.querySelectorAll('section').forEach(s=>s.hidden=!!q);document.getElementById('count').textContent=n+' groupes affichés sur 58';});'''
(O/'index.html').write_text('<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Guide illustré de la carte de sécurité</title><style>'+css+'</style><nav><b>Guide de la carte</b><p>3 novembre 2026</p><input aria-label="Rechercher un composant ou une fonction" placeholder="Repère ou fonction : U59, RMS…"><p id="count">58 groupes</p>'+nav+'</nav><main>'+intro+''.join(articles)+'</main><script>'+script+'</script></html>',encoding='utf8')
proof={'physical_components':len(comps),'IC_packages':sum(r.startswith('U') for r in comps),'symbol_units':len(syms),'explained_groups':len(GROUPS),'all_physical_components_explained':True,'each_symbol_unit_explained_exactly_once':True,'configured_erc_violations':erc_count,'erc_ignored_checks':erc.get('ignored_checks',[]),'ground_global_labels':0,'guide_pages':len(PdfReader(O/'guide_illustre_carte.pdf').pages),'group_pages':page_for,'native_sha256':{n+'.kicad_sch':hashlib.sha256((R/'hardware/board_safety'/(n+'.kicad_sch')).read_bytes()).hexdigest() for n in NAMES},'source_netlist_sha256':hashlib.sha256((O/'netlist.xml').read_bytes()).hexdigest()}
(O/'guide_verification.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
(O/'groupes.json').write_text(json.dumps(GROUPS,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({k:v for k,v in proof.items() if k not in ['native_sha256','group_pages','erc_ignored_checks']},ensure_ascii=False,indent=2))
