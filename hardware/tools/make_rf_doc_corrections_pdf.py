"""Replace erroneous PDF pages, preserving original drawings as raster crops.
No white-over-text redaction: old erroneous page text is removed, not merely covered.
"""
from pathlib import Path
from io import BytesIO
import sys
from pypdf import PdfReader,PdfWriter
import pypdfium2 as pdfium
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph,Frame,Spacer
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from xml.sax.saxutils import escape
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'hardware/tools'))
from doc_content import C
source=Path.home()/'Downloads/Documentation_carte_RF_Safety.pdf'
OUT=ROOT/'documentation/documentation_carte/Documentation_carte_RF_Safety_corrigee.pdf'
original=PdfReader(source);render=pdfium.PdfDocument(str(source));W,H=map(float,(original.pages[0].mediabox.width,original.pages[0].mediabox.height))
style=ParagraphStyle('body',fontName='Helvetica',fontSize=9,leading=12,spaceAfter=5)
title=ParagraphStyle('title',parent=style,fontName='Helvetica-Bold',fontSize=17,leading=21,spaceAfter=12)
sub=ParagraphStyle('sub',parent=style,fontName='Helvetica-Bold',fontSize=11,leading=14,spaceAfter=7)
def para(text,sty=style):return Paragraph(escape(text),sty)
def place(c,items,x,y,w,h):
    flow=list(items);Frame(x,y,w,h,leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0).addFromList(flow,c)
    if flow:raise ValueError('Corrected page content overflows')
def page_pdf(kind,index=None):
    stream=BytesIO();c=canvas.Canvas(stream,pagesize=(W,H))
    if kind in ('P3','P5','P6'):
        img=render[index].render(scale=2).to_pil();top=img.crop((0,0,img.width,round((H-330)*2)))
        c.drawImage(ImageReader(top),0,330,width=W,height=H-330)
        content=C[kind]
        p=para(content['role']);_,height=p.wrap(W-48,70);p.drawOn(c,24,315-height)
        ymax=305-height
        left=[para('Fonctionnement et calculs',sub)]+[para('- '+s) for s in content['how']]+[para('Parametres reglables',sub)]+[para('- '+s) for s in content['reglages']]
        right=[para('Temps caracteristiques',sub)]+[para('- '+s) for s in content['temps']]+[para('Points de vigilance',sub)]+[para('- '+s) for s in content['vigilance']]
        place(c,left,24,38,(W-72)/2,ymax-38);place(c,right,W/2+12,38,(W-72)/2,ymax-38)
        c.setFont('Helvetica',8);c.drawString(24,18,kind+' - 2/2 - texte corrige le 13/11/2026 ; schema conserve')
    elif kind=='summary':
        items=[para('Alimentations : fonctionnement corrige',title),
          para('Chaine : 12 V -> protections P1 -> convertisseur 6,5 V / 0,5 A P2 -> eFuse U83 -> LDO 5 V + eFuse U84 ; et LDO 3,3 V + eFuse U85.'),
          para('STOP_N et sorties FLT',sub),
          para("EN/UVLO des trois eFuses rejoint chaque rail brut. FLT rejoint STOP_N ; STOP_N agit sur MR du superviseur U18 puis sur l'interverrouillage RF. Il ne coupe pas directement les trois rails. Le TPS259630 n'a pas de broche MR."),
          para("Une simple sous-tension ou limitation de courant n'active pas FLT. Une surtension OVLO ou surchauffe peut activer FLT (TI TPS2596, tableau 3)."),
          para('Limites nominales et budget partage',sub),
          para('U83 : 451,7 mA ; U84 : 400,4 mA ; U85 : 125,9 mA. Ces limites ont des tolerances. Les courants des deux LDO aval et leurs courants propres se cumulent sur U83 ; les maxima des rails aval ne sont pas simultanement disponibles.'),
          para('Courants de demarrage',sub),
          para("C167/C169/C171 de 33 nF reglent la montee des sorties des eFuses. Seules les capacites aval sont concernees : C162 en amont de U83 n'est pas chargee via sa limitation de pente. Les capacites d'entree 12 V restent a qualifier au branchement a chaud."),
          para('Avant toute validation',sub),
          para('Mesurer les courants maximaux et les appels de courant avec la Nucleo et les trois convertisseurs isoles ; verifier les rails, les references et la temperature des LDO. Les sorties Out, CONFIG_VALID et GATE doivent rester dans leur etat sur au demarrage. Ne pas relever les limites pour masquer un demarrage en limitation.'),
          para('Le budget et la thermique reels restent non mesures. Voir output/corrections_20261113 pour les formulaires et verifications. Les simulations fonctionnelles ne remplacent pas ces mesures.')]
        place(c,items,28,35,W-56,H-65)
    else:
        items=[para('Corrections du 13 novembre 2026',title),
          para('Cette edition corrige la synthese des alimentations et les textes P3, P5 et P6. Les pages concernees ont ete remplacees ; les schemas et le PCB ne sont pas modifies.'),
          para('Les anciens resultats de simulation conserves dans ce document correspondent a leurs modeles et dates propres. Ils ne sont pas une validation de la carte reelle.'),
          para('Resultats complementaires',sub),
          para('97 scenarios de sous-systemes et 400 000 tirages analytiques sont disponibles dans hardware/simulation/ltspice/stress_20261113. Neuf cas du circuit complet ont ensuite ete verifies avec des macros fonctionnelles de demarrage et de logique, distinctes des modeles fournisseurs RF.'),
          para('Le modele de conversion U97 comportait une entree auxiliaire AND incorrectement a zero ; cette erreur de simulation est corrigee sans changement du KiCad. Le scenario nominal doit rester passant pour que les essais de coupure ne soient pas des succes artificiels avec une GATE toujours basse.'),
          para('Ce qui reste a mesurer',sub),
          para('Consommations et demarrages reels, etalonnage des deux voies et gammes, comportement des 15 V isoles, retards GATE/RF, parasites et tenue HT, tension admissible et impedance du transducteur, thermique et comportements avec USB Nucleo.'),
          para("Aucune calibration reelle n'a ete inventee. Les profils d'exemple restent non qualifies ; aucun seuil de protection n'a ete augmente pour supprimer les declenchements."),
          para('Sources : datasheet TI TPS2596 (tableau 3 et equation Ilim), netlist KiCad du 13/11/2026 et journaux LTspice du projet.')]
        place(c,items,28,35,W-56,H-65)
    c.showPage();c.save();stream.seek(0);return PdfReader(stream).pages[0]
writer=PdfWriter();writer.add_page(page_pdf('notice'))
replace={5:'summary',11:'P3',15:'P5',17:'P6'}
for i,p in enumerate(original.pages):writer.add_page(page_pdf(replace[i],i) if i in replace else p)
with OUT.open('wb') as f:writer.write(f)
check=PdfReader(OUT);text='\n'.join(p.extract_text() or '' for p in check.pages)
assert len(check.pages)==len(original.pages)+1
assert "l'entree MR est reliee a STOP_N" not in text
assert 'un declenchement de l\'eFuse coupe aussi les autres rails via STOP_N' not in text
print(OUT,'pages',len(check.pages))
review=ROOT/'output/corrections_20261113/pdf_review';review.mkdir(exist_ok=True)
new=pdfium.PdfDocument(str(OUT))
for i in (0,6,12,16,18):new[i].render(scale=1.4).to_pil().save(review/f'page_{i+1}.png')
