from pathlib import Path
from html import escape
from PIL import Image, ImageDraw, ImageFont
import math

OUT = Path(__file__).resolve().parents[1] / 'docs' / 'schemas'
OUT.mkdir(parents=True, exist_ok=True)
FONT = 'C:/Windows/Fonts/segoeui.ttf'
BOLD = 'C:/Windows/Fonts/segoeuib.ttf'
INK='#183046'; MUTED='#536578'; RF='#176D9C'; STOP='#AD423B'; BORDER='#BCCAD5'

class Sheet:
    def __init__(self, name, title, subtitle, w=1500, h=1000):
        self.name=name; self.w=w; self.h=h
        self.im=Image.new('RGB',(w,h),'#FFFFFF'); self.d=ImageDraw.Draw(self.im)
        self.svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><rect width="100%" height="100%" fill="white"/>']
        self.text(45,35,title,30,INK,True)
        self.text(45,80,subtitle,18,MUTED)
    def text(self,x,y,t,size=20,color=INK,bold=False,center=False):
        font=ImageFont.truetype(BOLD if bold else FONT,size)
        self.d.text((x,y),t,font=font,fill=color,anchor='mt' if center else 'lt')
        self.svg.append(f'<text x="{x}" y="{y+size}" font-family="Segoe UI, sans-serif" font-size="{size}" font-weight="{700 if bold else 400}" fill="{color}" text-anchor="{"middle" if center else "start"}">{escape(t)}</text>')
    def box(self,x,y,w,h,title,sub='',fill='#F4F7FA',color=INK):
        self.d.rounded_rectangle((x,y,x+w,y+h),radius=10,fill=fill,outline=BORDER,width=2)
        self.svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{BORDER}" stroke-width="2"/>')
        lines=title.split('\n'); subs=sub.split('\n') if sub else []
        yy=y+(h-len(lines)*27-len(subs)*23)/2-2
        for t in lines:self.text(x+w/2,yy,t,21,color,True,True);yy+=27
        for t in subs:self.text(x+w/2,yy,t,17,MUTED,False,True);yy+=23
    def wire(self,pts,color=RF,dash=False,arrow=True):
        self.d.line(pts,fill=color,width=3)
        self.svg.append(f'<polyline points="{" ".join(f"{x},{y}" for x,y in pts)}" fill="none" stroke="{color}" stroke-width="3"'+(' stroke-dasharray="8 5"' if dash else '')+'/>')
        if arrow:
            x,y=pts[-1]; a,b=pts[-2]; angle=math.atan2(y-b,x-a)
            p=[(x,y),(x-12*math.cos(angle)+5*math.sin(angle),y-12*math.sin(angle)-5*math.cos(angle)),(x-12*math.cos(angle)-5*math.sin(angle),y-12*math.sin(angle)+5*math.cos(angle))]
            self.d.polygon(p,fill=color);self.svg.append(f'<polygon points="{" ".join(f"{a},{b}" for a,b in p)}" fill="{color}"/>')
    def dot(self,x,y):
        self.d.ellipse((x-5,y-5,x+5,y+5),fill=RF);self.svg.append(f'<circle cx="{x}" cy="{y}" r="5" fill="{RF}"/>')
    def end(self):
        self.text(45,self.h-42,'Schéma fonctionnel proposé • Composants nommés sans références • Validation électrique et acoustique à réaliser',16,MUTED)
        self.svg.append('</svg>');s=''.join(self.svg)
        (OUT/(self.name+'.svg')).write_text(s,encoding='utf-8');self.im.save(OUT/(self.name+'.png'))
        return s

sheets=[]
s=Sheet('01-pipeline','1. Le trajet du signal','Bleu : trajet RF. Rouge : commandes d’arrêt. Chaque étage de sécurité est détaillé sur une page séparée.',1500,690)
items=[(45,160,'Générateur\nde formes d’onde','200 kHz à 2 MHz'),(330,160,'SAFETY1','Switch RF absorptif\nFaible puissance'),(615,160,'Amplificateur RF','Maximum provisoire\n120 W'),(900,160,'SAFETY2','Barrières bidirectionnelles\n+ charges de décharge'),(1185,160,'Adaptation LC\n+ transducteur','Réseau d’accord\nCâble + piezo')]
for x,y,t,u in items:s.box(x,y,240,140,t,u)
for x in [285,570,855,1140]:s.wire([(x,230),(x+45,230)])
s.box(490,435,520,95,'Détection + verrouillage matériels','E-Stop • RF réelle • puissance • durée • température',fill='#FBF1F0')
s.wire([(610,435),(610,360),(450,360),(450,300)],STOP,True)
s.wire([(890,435),(890,360),(1020,360),(1020,300)],STOP,True)
s.text(300,330,'Bloque l’excitation',18,STOP)
s.text(1040,345,'Isole le transducteur',18,STOP)
s.text(45,580,'Safety1 et Safety2 ont des fonctions complémentaires : la coupure patient ne dépend pas du succès de l’inhibition de l’ampli.',19)
sheets.append(('Vue d’ensemble',s.end()))

s=Sheet('02-safety1','2. Safety1 — couper l’excitation de l’amplificateur','Le trajet RF est en haut. La commande d’arrêt est en bas. Le switch doit bloquer la transmission hors tension.',1500,790)
s.box(55,180,250,115,'Sortie du générateur','RF faible puissance')
s.box(510,165,350,145,'Switch RF absorptif','Interrupteur RF\n+ terminaison interne 50 Ω')
s.box(1110,180,300,115,'Entrée de l’amplificateur','Ligne nominale 50 Ω')
s.wire([(305,237),(510,237)]);s.wire([(860,237),(1110,237)])
s.box(510,490,350,100,'Buffer / driver logique','Commande du switch RF',fill='#FBF1F0')
s.box(55,490,290,100,'Défaut mémorisé','Issu des canaux de sécurité',fill='#FBF1F0')
s.wire([(345,540),(510,540)],STOP,True);s.wire([(685,490),(685,310)],STOP,True)
s.box(1060,470,350,140,'Superviseur d’alimentation','Sous-tension → inhibition\nPolarisation de grille / commande\nvers l’état bloqué',fill='#FBF1F0')
s.wire([(1060,540),(860,540)],STOP,True)
s.text(60,345,'En émission : RF transmise vers l’ampli.',21)
s.text(60,385,'À l’arrêt : transmission bloquée.',21)
s.text(60,420,'Terminaison 50 Ω côté générateur.',21)
s.text(60,655,'Le burst et le duty cycle sont surveillés sur la RF réellement produite après l’ampli (page 4).',20)
sheets.append(('Safety1',s.end()))

s=Sheet('03-safety2','3. Safety2 — isoler le transducteur et commuter vers les charges','Traits bleus : connexions RF, indépendamment de l’état des switches. Les branches de décharge sont à dimensionner.',1500,1150)
# Main path: x=420. Dump branches: x=1070. All junctions explicitly dotted.
s.box(260,125,320,85,'Sortie de l’amplificateur')
s.box(260,255,320,105,'Coupleur directionnel double','Mesures incident / réfléchi')
s.wire([(420,210),(420,255)])
s.wire([(420,360),(420,460)])
s.dot(420,410)
s.box(260,460,320,100,'Interrupteur bidirectionnel','Barrière patient 1 • GaN candidat')
s.box(260,620,320,100,'Interrupteur bidirectionnel','Barrière patient 2 • GaN candidat')
s.wire([(420,560),(420,620)])
s.box(260,820,320,95,'Capteur de RF résiduelle','Vérifie l’efficacité de la coupure')
s.wire([(420,720),(420,820)]);s.dot(420,775)
s.box(260,960,320,105,'Adaptation LC + transducteur','Avec mesure tension / courant')
s.wire([(420,915),(420,960)])
s.box(890,460,360,100,'Interrupteur bidirectionnel','Branche de décharge A')
s.box(890,620,360,100,'Charge résistive 50 Ω','Pleine puissance continue\nDissipateur + sonde thermique')
s.wire([(420,410),(1070,410),(1070,460)])
s.wire([(1070,560),(1070,620)])
s.box(890,820,360,95,'Interrupteur bidirectionnel','Branche d’amortissement B')
s.box(890,960,360,105,'Résistance d’amortissement','Impédance / énergie à calculer\navec le LC, le câble et le piezo')
s.wire([(420,775),(1070,775),(1070,820)])
s.wire([(1070,915),(1070,960)])
s.text(900,365,'A : absorbe la puissance de l’ampli',19,RF)
s.text(885,735,'B : amortit l’énergie stockée côté charge',19,RF)
s.text(65,390,'Pick-off tension',18)
s.wire([(420,390),(190,390)],RF,False,False)
s.text(660,495,'Driver flottant 1',18,STOP)
s.wire([(650,535),(580,535)],STOP,True)
s.text(660,655,'Driver flottant 2',18,STOP)
s.wire([(650,690),(580,690)],STOP,True)
s.text(650,885,'Chaque switch : driver flottant',17,MUTED)
s.text(650,911,'+ alimentation isolée dédiée.',17,MUTED)
s.text(65,1080,'À ajouter autour des switches : écrêtage des surtensions + réseaux d’amortissement. Retours RF communs non dessinés.',18)
sheets.append(('Safety2',s.end()))

s=Sheet('04-commandes','4. Les composants qui détectent un défaut et commandent l’arrêt','Surveillance de la RF réelle après l’ampli. La supervision PC ne peut pas annuler un arrêt matériel.',1500,1190)
# Detection lanes separated; no crossing sensor paths.
rows=[(150,'Coupleur directionnel\n+ atténuateurs de mesure','Détecteurs RF\nincident / réfléchi','Comparateurs\nréflexion / puissance'),(310,'Diviseur de tension HF\n+ capteur de courant','Détecteur de crête\n+ mesure de puissance','Comparateurs\nsurtension / puissance'),(470,'Détecteur de présence RF\naprès amplificateur','Timer anti-CW\n+ compteur duty cycle','Comparaison durée\n+ moyenne glissante')]
for y,a,b,c in rows:
    s.box(45,y,340,115,a);s.box(445,y,340,115,b);s.box(845,y,340,115,c)
    s.wire([(385,y+57),(445,y+57)]);s.wire([(785,y+57),(845,y+57)])
    s.wire([(1185,y+57),(1300,y+57)],STOP,True,False)
s.wire([(1300,207),(1300,770)],STOP,True,False)
s.box(45,630,340,115,'E-Stop NC + sondes thermiques','Superviseurs de rails\nWatchdog du contrôleur',fill='#FBF1F0')
s.box(445,630,340,115,'Portes logiques OU\n+ bascules de verrouillage','Deux canaux à rendre indépendants',fill='#FBF1F0')
s.wire([(1300,770),(800,770),(800,660),(785,660)],STOP,True)
s.wire([(385,687),(445,687)],STOP,True)
s.box(45,825,340,100,'Référence de tension + DAC','Seuils bornés + relecture')
s.box(445,825,340,100,'Microcontrôleur + ADC','Consignes / télémétrie\nWatchdog indépendant')
s.box(845,825,340,100,'Isolateurs numériques','Liaison de supervision PC')
s.wire([(445,875),(385,875)],MUTED,True)
s.wire([(845,875),(785,875)],MUTED,True)
s.text(45,945,'Le DAC fournit les seuils aux comparateurs ; les limites matérielles restent prioritaires.',18,MUTED)
s.box(845,630,340,115,'Bouton de réarmement manuel','Contrôles avant armement',fill='#FBF1F0')
s.wire([(845,720),(785,720)],STOP,True)
s.box(445,1020,740,100,'Drivers des interrupteurs + séquence de transfert','Safety1 • deux barrières patient • charges A/B • inhibit ampli en complément',fill='#FBF1F0')
s.wire([(785,700),(815,700),(815,990),(615,990),(615,1020)],STOP,True)
s.text(45,1030,'Alimentation AC/DC isolée',18)
s.text(45,1058,'+ DC/DC flottants des drivers',18)
s.text(45,1086,'+ maintien d’énergie à définir',18)
sheets.append(('Détection et commandes',s.end()))

sections=''.join(f'<section id="p{i}" class="page {"active" if i==0 else ""}">{svg}</section>' for i,(label,svg) in enumerate(sheets))
buttons=''.join(f'<button onclick="show({i})" class="{"active" if i==0 else ""}">{escape(label)}</button>' for i,(label,_) in enumerate(sheets))
html='''<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Pipeline RF — Safety1 et Safety2</title><style>body{margin:0;background:#edf1f4;color:#183046;font:16px 'Segoe UI',sans-serif}header{padding:20px 28px;background:white;border-bottom:1px solid #bccad5}h1{font-size:23px;margin:0 0 10px}nav{display:flex;gap:8px;flex-wrap:wrap}button{font:inherit;padding:10px 18px;border:1px solid #bccad5;border-radius:6px;background:white;cursor:pointer}button.active{background:#183046;color:white}.page{display:none;max-width:1500px;margin:20px auto;background:white}.page.active{display:block}svg{width:100%;height:auto;display:block}.note{max-width:1420px;margin:20px auto;padding:18px;background:white;line-height:1.6}@media print{header, .note{display:none}.page{display:block;break-after:page;margin:0}body{background:white}}</style><header><h1>Pipeline RF : composants et sécurités</h1><nav>'''+buttons+'''</nav></header>'''+sections+'''<div class="note"><strong>Comment lire :</strong> bleu = connexions RF / mesures ; rouge pointillé = commandes de sécurité ; gris = supervision. Les charges rejoignent le retour RF, qui n’est pas une terre de protection.<br><strong>État normal :</strong> Safety1 transmet ; les deux barrières patient conduisent ; les branches A/B sont bloquées.<br><strong>État de défaut visé :</strong> Safety1 bloque ; les barrières patient bloquent ; l’ampli est transféré vers A et l’énergie résiduelle est amortie par B. La séquence, les surtensions et le maintien de commande hors tension restent à dimensionner.<br><strong>Source :</strong> tableau « todo - Feuille 1.csv » et décisions du projet. Les références du tableau ne sont pas toutes qualifiées. Un monostable réarmable seul ne garantit pas l’anti-CW. Deux switches seuls ne démontrent pas l’indépendance des canaux. La coupure électrique n’est pas une garantie d’extinction acoustique immédiate.</div><script>function show(i){document.querySelectorAll('.page').forEach((p,j)=>p.classList.toggle('active',i===j));document.querySelectorAll('button').forEach((b,j)=>b.classList.toggle('active',i===j))}</script></html>'''
(OUT/'pipeline-securite.html').write_text(html,encoding='utf-8')
print(OUT/'pipeline-securite.html')
