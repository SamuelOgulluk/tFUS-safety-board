"""Native KiCad PDF crops, with comparison labels; circuit graphics are never redrawn."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import pypdfium2 as pdfium
ROOT=Path(__file__).resolve().parents[1];O=ROOT/'output/hardware_fix_20261113/screens'
MM=72/25.4
FONT=Path('C:/Windows/Fonts/arial.ttf');BOLD=Path('C:/Windows/Fonts/arialbd.ttf')
def font(n,bold=False):return ImageFont.truetype(str(BOLD if bold else FONT),n)
before=pdfium.PdfDocument(O/'schema_avant.pdf');after=pdfium.PdfDocument(O.parent/'schema_corrige.pdf')
pb=pdfium.PdfDocument(O/'pcb_avant.pdf');pa=pdfium.PdfDocument(O/'pcb_apres.pdf')
tb=pdfium.PdfDocument(O/'traces_avant.pdf');ta=pdfium.PdfDocument(O/'traces_apres.pdf')
def crop(doc,page,rect,width):
    p=doc[page];w,h=p.get_size();x0,y0,x1,y1=rect
    scale=width/((x1-x0)*MM)
    return p.render(scale=scale,crop=(x0*MM,h-y1*MM,w-x1*MM,y0*MM)).to_pil().convert('RGB')
def canvas(w,h,title,subtitle=''):
    im=Image.new('RGB',(w,h),'#f1f4f8');d=ImageDraw.Draw(im)
    d.text((24,16),title,font=font(28,True),fill='#152535')
    if subtitle:d.text((24,53),subtitle,font=font(19),fill='#465a70')
    return im
def box(im,rect,region,color='#e36c13'):
    x0,y0,x1,y1=region;w,h=im.size;conv=lambda x,y:((x-x0)/(x1-x0)*w,(y-y0)/(y1-y0)*h)
    d=ImageDraw.Draw(im);a,b=conv(rect[0],rect[1]);c,e=conv(rect[2],rect[3]);d.rectangle((a,b,c,e),outline=color,width=4)
def labels(im,y=85,w=620):
    d=ImageDraw.Draw(im)
    for x,t,col in [(24,'AVANT','#697583'),(48+w,'APRÈS','#126a48')]:d.text((x,y),t,font=font(24,True),fill=col)
def panel_pair(left,right,title,subtitle,out,width=620):
    im=canvas(width*2+72,max(left.height,right.height)+132,title,subtitle);labels(im,w=width)
    im.paste(left,(24,120));im.paste(right,(48+width,120));im.save(O/out)

r=(52,182,105,261);a=crop(before,7,r,620);b=crop(after,7,r,620)
for im in [a,b]:
    for center in [200.66,241.3]:box(im,(60,center-12,98,center+17),r)
panel_pair(a,b,'Schéma : U95 et U96','74LVC1G32 (OU) → 74LVC1G86 (XOR), mêmes broches','01_schema_xor_avant_apres.png')

rows=[('R176 — grille série : 100 kΩ → 10 kΩ',7,(178,55,219,86),(190.5,69.85)),
      ('R180 — grille dérivation : 100 kΩ → 10 kΩ',7,(178,131,219,162),(190.5,146.05)),
      ('R188 — grille charge fictive : 100 kΩ → 10 kΩ',7,(337,192,378,223),(351.79,207.01)),
      ('R186 — toujours 100 kΩ ; numéros 1/2 inversés sur le schéma',0,(116,140,145,170),(130.81,154.94))]
width=620;prepared=[]
for title,page,r,pt in rows:
    a=crop(before,page,r,width);b=crop(after,page,r,width)
    for im in [a,b]:box(im,(pt[0]-4.8,pt[1]-7,pt[0]+7,pt[1]+7),r)
    prepared.append((title,a,b))
height=120+sum(max(a.height,b.height)+52 for _,a,b in prepared)
im=canvas(1312,height,'Schéma : résistances','Décharge des grilles renforcée ; R186 : alignement de la numérotation avec le PCB')
labels(im);d=ImageDraw.Draw(im);y=120
for title,a,b in prepared:
    d.text((24,y),title,font=font(22,True),fill='#152535');y+=34
    im.paste(a,(24,y));im.paste(b,(668,y));y+=max(a.height,b.height)+18
im.save(O/'02_schema_resistances_avant_apres.png')

r=(188,73,270,112);width=1500;im0=crop(ta,0,r,width)
im=canvas(width+48,im0.height+244,'PCB actuel : emplacement des cinq composants modifiés','Pistes dessus/dessous affichées ; plans masqués sur cette vue pour rendre les pistes lisibles.')
im.paste(im0,(24,90));d=ImageDraw.Draw(im)
items=[('A','U95',(198.2525,87.9325),'#ffad32'),('A','U96',(198.2525,81.4325),'#ffad32'),
 ('B','R176',(222.15,106.7575),'#42d4f4'),('C','R180',(219.2375,85.7575),'#aaff70'),('D','R188',(267.8,90),'#f494e1')]
for tag,ref,(x,y),color in items:
    px=24+(x-r[0])/(r[2]-r[0])*im0.width;py=90+(y-r[1])/(r[3]-r[1])*im0.height
    radius=34 if ref.startswith('U') else 24
    d.ellipse((px-radius,py-radius,px+radius,py+radius),outline=color,width=5)
    d.text((px-radius-8,py-radius-34),tag,font=font(28,True),fill=color,stroke_width=1,stroke_fill='#152535')
y=im0.height+110
for j,(text,color) in enumerate([('A  U95 / U96 : OU → XOR ; boîtiers identiques','#b65a00'),('B  R176 : 100 kΩ → 10 kΩ','#00677a'),('C  R180 : 100 kΩ → 10 kΩ','#3b651a'),('D  R188 : 100 kΩ → 10 kΩ','#8e2c79')]):
    d.text((24+(j%2)*750,y+(j//2)*35),text,font=font(23,True),fill=color)
d.text((24,y+85),'Les pistes et les positions des composants sont inchangées.',font=font(23,True),fill='#152535')
im.save(O/'03_pcb_composants_reperes.png')

r=(191.5,77,204.5,92.5);a=crop(tb,0,r,620);b=crop(ta,0,r,620)
panel_pair(a,b,'Routage autour de U95 / U96','Avant / après : mêmes pistes, mêmes pads et mêmes positions. Seule la référence logique change.','04_pistes_avant_apres.png')

r=(121.7,26.9,124.3,29.5);a=crop(pb,0,r,620);b=crop(pa,0,r,620)
panel_pair(a,b,'Plans de cuivre : exemple autour du via ARMED_MON','Très fort zoom : les plans sont recalculés autour du via ; aucun déplacement de piste ou de via.','05_plans_cuivre_avant_apres.png')
print('Saved five native KiCad image comparisons',O)
