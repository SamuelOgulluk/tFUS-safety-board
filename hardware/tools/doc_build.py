"""Assemble la documentation de carte : documentation/documentation_carte/Documentation_carte_RF_Safety.html puis PDF (Chrome)."""
import sys, re, html, json, pathlib, subprocess, collections
import xml.etree.ElementTree as E
sys.path.insert(0, 'hardware/tools')
from doc_groups_def import G
from doc_content import C

ROOT = pathlib.Path('.').resolve()
D = ROOT / 'documentation/documentation_carte'
IMG = 'images'
X = E.parse(D / 'work/net.xml')
COMP = {c.get('ref'): (c.findtext('value') or '', (c.findtext('footprint') or '').split(':')[-1]) for c in X.findall('./components/comp')}
SHEETNAME = {'board_safety': 'Alimentations', 'interverrouillage': 'Logique de securite', 'detection_rapide': 'Detection RF rapide',
             'mesures_rms': 'Mesures RMS', 'monitoring_adc': 'Acquisition ADC', 'interface_tomco': 'Interface Tomco',
             'coupure_transducteur': 'Coupure transducteur', 'support_nucleo': 'Nucleo et entree TR'}
def esc(s): return html.escape(str(s))
def key(r):
    m = re.match(r'([A-Z]+)(\d+)', r); return (m.group(1), int(m.group(2))) if m else (r, 0)

def md(text):
    """Convertisseur Markdown minimal (titres, tableaux, listes, gras, code)."""
    out, lines, i = [], text.split('\n'), 0
    def inline(s):
        s = esc(s)
        s = re.sub(r'`([^`]+)`', r'<code>\1</code>', s)
        s = re.sub(r'\*\*([^*]+)\*\*', r'<b>\1</b>', s)
        s = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'\1', s)
        return s
    while i < len(lines):
        l = lines[i]
        if l.startswith('|') and i + 1 < len(lines) and re.match(r'^\|[\s:|-]+\|$', lines[i + 1].strip()):
            hdr = [x.strip() for x in l.strip().strip('|').split('|')]
            out.append('<table class="t"><tr>' + ''.join(f'<th>{inline(h)}</th>' for h in hdr) + '</tr>')
            i += 2
            while i < len(lines) and lines[i].startswith('|'):
                row = [x.strip() for x in lines[i].strip().strip('|').split('|')]
                out.append('<tr>' + ''.join(f'<td>{inline(x)}</td>' for x in row) + '</tr>'); i += 1
            out.append('</table>'); continue
        m = re.match(r'^(#{1,4})\s+(.*)', l)
        if m:
            n = min(len(m.group(1)) + 1, 5); out.append(f'<h{n}>{inline(m.group(2))}</h{n}>')
        elif re.match(r'^\s*[-*]\s+', l):
            out.append('<ul>')
            while i < len(lines) and re.match(r'^\s*[-*]\s+', lines[i]):
                out.append('<li>' + inline(re.sub(r'^\s*[-*]\s+', '', lines[i])) + '</li>'); i += 1
            out.append('</ul>'); continue
        elif l.strip():
            out.append(f'<p>{inline(l)}</p>')
        i += 1
    return '\n'.join(out)

def comp_table(refs):
    rows = collections.OrderedDict()
    for r in sorted(refs, key=key):
        if r not in COMP: continue
        v, f = COMP[r]
        rows.setdefault((v, f), []).append(r)
    out = '<table class="t"><tr><th>Reperes</th><th>Valeur</th><th>Boitier</th></tr>'
    for (v, f), rs in rows.items():
        out += f'<tr><td>{esc(", ".join(rs))}</td><td>{esc(v)}</td><td>{esc(f)}</td></tr>'
    return out + '</table>'

def bullets(items):
    return '<ul>' + ''.join(f'<li>{esc(x)}</li>' for x in items) + '</ul>'

CSS = """
@page{size:A4 landscape;margin:8mm}
body{font-family:Arial,Helvetica,sans-serif;font-size:9.5pt;color:#222;margin:0}
.pg{page-break-after:always;position:relative;min-height:186mm}.fx{height:186mm;overflow:hidden}
h1{font-size:22pt;margin:0 0 4mm 0;color:#14325c}h2{font-size:15pt;margin:0 0 3mm 0;color:#14325c;border-bottom:2px solid #14325c;padding-bottom:1mm}
h3{font-size:11.5pt;margin:3mm 0 1mm 0;color:#14325c}h4,h5{font-size:10pt;margin:2mm 0 1mm 0}
.tag{display:inline-block;background:#14325c;color:#fff;padding:1mm 3mm;border-radius:2mm;font-size:9pt;margin-right:3mm}
.sub{color:#666;font-size:9pt}
table.t{border-collapse:collapse;font-size:8.5pt;margin:1mm 0}table.t td,table.t th{border:1px solid #bbb;padding:1mm 2mm;text-align:left;vertical-align:top}
table.t th{background:#e9eef5}
img.sch{max-width:100%;max-height:58mm;border:1px solid #bbb;display:block;margin:0 auto}
.row{display:flex;gap:5mm}.col{flex:1}
img.pcb{max-width:100%;border:1px solid #bbb;display:block;margin-bottom:2mm}
ul{margin:0 0 1mm 4mm;padding:0 0 0 3mm}li{margin-bottom:.7mm}
.box{border-left:4px solid #14325c;background:#f3f6fa;padding:1.5mm 3mm;margin:2mm 0}.warn{border-left-color:#c0392b;background:#fdf1ef}
.foot{position:absolute;bottom:0;right:0;font-size:8pt;color:#888}
code{background:#eee;padding:0 1mm}
.toc td{border:none;padding:0.3mm 3mm}
.cover{text-align:center;padding-top:50mm}
"""

def page(inner, foot='', fx=False):
    return f'<div class="pg{" fx" if fx else ""}">{inner}<div class="foot">{esc(foot)}</div></div>'

def group_pages(g):
    c = C[g['id']]
    head = f'<h2><span class="tag">{g["id"]}</span>{esc(g["title"])}</h2><div class="sub">Feuille : {esc(SHEETNAME[g["sheet"]])} - reperes : {esc(", ".join(sorted(g["refs"], key=key)))}</div>'
    schs = sorted((D / IMG).glob(f'{g["id"]}_schema*.png'))
    rows = collections.OrderedDict()
    for r in sorted(g['refs'], key=key):
        if r in COMP: rows.setdefault(COMP[r], []).append(r)
    items = list(rows.items())
    half = (len(items) + 1) // 2
    nrow = max(half, 1)
    avail = 186 - 28 - 12 - nrow * 5.4 - 8
    nr = (len(schs) + 1) // 2 if len(schs) > 1 else 1
    mh = max(30, min(125, avail / nr))
    if len(schs) > 1:
        p1 = head + '<h3>Schema</h3><div style="display:flex;flex-wrap:wrap;gap:2mm;justify-content:center">' + ''.join(f'<img class="sch" style="max-width:49%;max-height:{mh:.0f}mm;margin:0" src="{IMG}/{x.name}">' for x in schs) + '</div>'
    else:
        p1 = head + '<h3>Schema</h3>' + ''.join(f'<img class="sch" style="max-height:{mh:.0f}mm;margin-bottom:1mm" src="{IMG}/{x.name}">' for x in schs)
    def tbl(its):
        t = '<table class="t"><tr><th>Reperes</th><th>Valeur</th><th>Boitier</th></tr>'
        for (v, f), rs in its:
            t += f'<tr><td>{esc(", ".join(rs))}</td><td>{esc(v)}</td><td>{esc(f)}</td></tr>'
        return t + '</table>'
    p1 += '<h3>Composants du groupe</h3><div class="row"><div class="col">' + tbl(items[:half]) + '</div><div class="col">' + (tbl(items[half:]) if items[half:] else '') + '</div></div>'
    p2 = head
    p2 += f'<div class="row"><div class="col"><h3>Position sur la carte (rouge)</h3><img class="pcb" src="{IMG}/{g["id"]}_carte.png"></div>'
    p2 += f'<div class="col"><h3>Zoom</h3><img class="pcb" style="max-height:64mm;width:auto;max-width:100%" src="{IMG}/{g["id"]}_zoom.png"></div></div>'
    p2 += f'<div class="box"><b>Role.</b> {esc(c["role"])}</div>'
    p2 += '<div class="row"><div class="col"><h3>Fonctionnement et calculs</h3>' + bullets(c['how']) + '<h3>Parametres reglables</h3>' + bullets(c['reglages']) + '</div>'
    p2 += '<div class="col"><h3>Temps caracteristiques</h3>' + bullets(c['temps']) + '<h3>Points de vigilance</h3><div class="box warn">' + bullets(c['vigilance']) + '</div></div></div>'
    return page(p1, f'{g["id"]} - 1/2', True) + page(p2, f'{g["id"]} - 2/2', True)

def read(p): return (ROOT / p).read_text(encoding='utf8')

def build():
    out = []
    out.append(page('<div class="cover"><h1>Carte de securite RF tFUS</h1><h2 style="border:none">Documentation de conception, de verification et de simulation</h2>'
                    '<p>Chaine : amplificateur Tomco BT00100-AlphaS-CW vers transducteur ultrasonore focalise<br>Etat de la carte : projet KiCad du 13 novembre 2026 (4 couches, 248 x 109,5 mm)</p>'
                    '<p class="sub">Chaque groupe de composants est presente avec son extrait de schema, sa position sur la carte, ses parametres, ses temps caracteristiques et ses points de vigilance. '
                    'Les chiffres marques « a verifier » ne sont pas tires d\'une datasheet relue pendant la redaction. Aucune mesure sur carte reelle n\'a encore ete faite.</p></div>'))
    # sommaire
    toc = '<h2>Sommaire</h2><table class="toc">'
    cur = None
    for g in G:
        if g['sheet'] != cur:
            cur = g['sheet']; toc += f'<tr><td colspan="2"><b>{esc(SHEETNAME[cur])}</b></td></tr>'
        toc += f'<tr><td><span class="tag">{g["id"]}</span></td><td>{esc(g["title"])}</td></tr>'
    toc += '</table><p>Puis : <b>Simulations</b> (sequence de coupure, entree TR, coupure en pire cas, robustesse de la detection rapide, ADL5511), <b>Risques et verifications au banc</b>.</p>'
    out.append(page(toc))
    # architecture
    arch = '<h2>Architecture generale</h2><img class="sch" style="max-height:92mm" src="images/functional_diagram.png"><div class="sub">Synoptique fonctionnel (documentation/schemas/functional_diagram, mis a jour le 12/11/2026).</div>'
    arch += bullets(["Deux voies RF (J1 incident, J2 reflechi) sont mesurees par deux chaines : detection rapide par comparateurs (D1 a D7, quelques centaines de ns) et mesure RMS lente (M1, M2, A1 a A5) lue par le STM32.",
                     "La logique de securite (L1 a L12) combine alimentations, watchdog, presence RF, defauts de detection et etat des interrupteurs en CLEAR_N ; le verrou d'armement (L10) ne s'arme que par un appui sur le bouton.",
                     "Blanking = ARMED ET Out ET WD_OK ET CLEAR_N ET CONFIG_OK. Il commande : la GATE de l'amplificateur (T1), l'ouverture du chemin RF vers le transducteur avec fermeture de la charge fictive (C1 a C7) et le relais SHUTDOWN (T2).",
                     "Le STM32 (Nucleo F401RE) configure les seuils, surveille tout et lit le signal TR de l'IRM (N1).",
                     "Sequence de coupure retenue (reponse du support Tomco) : bloquer le RF d'abord, puis changer de charge ; le secteur peut etre coupe a tout moment mais aucun contacteur n'est implemente sur la carte."]) + '</div>'
    out.append(page(arch))
    arch = '<h2>Temps caracteristiques de bout en bout</h2>'
    arch += '<h3>Chaine de coupure et temps de reaction</h3><table class="t"><tr><th>Evenement</th><th>Duree</th><th>Origine</th></tr>'
    for a, b, c_ in [("GATE Tomco : retard a la descente / temps de descente", "150 ns / 100 ns", "datasheet Tomco DS006697C"),
                     ("Extinction du RF apres le front de GATE (hypothese de simulation)", "250 a 560 ns", "hypothese, a mesurer"),
                     ("SHUTDOWN : coupure du RF", "environ 2 us", "support Tomco"),
                     ("Charge fictive fermee apres Blanking", "82 ns", "simulation du 12/11"),
                     ("Interrupteur serie ouvert apres Blanking", "1136 ns (RF deja a 0 %)", "simulation du 12/11"),
                     ("Derivation amortie fermee apres Blanking", "1606 ns", "simulation du 12/11"),
                     ("Reprise : serie ferme / charge fictive ouverte", "1118 ns / 1616 ns", "simulation du 12/11"),
                     ("Watchdog : fenetre de frappe", "2,22 a 9,35 ms", "audit du 23/10 (a reverifier)"),
                     ("Anti-rebond du bouton d'armement (22 k x 1 uF)", "22 ms", "calcul"),
                     ("Filtre TRX_CUT_OK (47 k x 4,7 nF)", "221 us", "calcul"),
                     ("Delai de lecture TR (optocoupleur)", "0,1 us (nominal) a 3,5 us (pire cas)", "simulation du 12/11")]:
        arch += f'<tr><td>{esc(a)}</td><td>{esc(b)}</td><td>{esc(c_)}</td></tr>'
    arch += '</table>'
    out.append(page(arch))
    # alimentations
    pw = '<h2>Alimentations : chaine, capacites et pic de courant a la mise sous tension</h2><div class="row"><div class="col">'
    pw += bullets(["Chaine : 12 V -> PTC -> TVS -> P-MOSFET anti-inversion (P1) -> module 6,5 V 0,5 A (P2) -> eFuse +6V5 (P3) -> LDO 5 V (P4) -> eFuse +5V (P5) ; et +6V5 -> UA78M33 3,3 V -> eFuse +3,3V (P6).",
                   "Les sorties FLT des trois eFuses rejoignent STOP_N ; leurs EN/UVLO restent reliees aux rails bruts. STOP_N agit sur le superviseur U18 puis sur l'interverrouillage RF : il ne coupe pas directement les trois rails. Une simple limitation de courant ou sous-tension n'active pas FLT (TI TPS2596, tableau 3).",
                   "Attention : le module 6,5 V ne delivre que 0,5 A pour la carte entiere, y compris les trois convertisseurs isoles 5 V -> 15 V (U87, U90, U100) et les detecteurs RMS. Le courant reel n'a pas ete mesure : c'est le premier essai a faire (alimentation de laboratoire limitee en courant).",
                   "Ordre de grandeur du courant d'appel : I = C x dV/dt. Pour rester sous 100 mA, la montee de chaque rail doit durer au moins : +6V5 : 3,2 ms ; +5V : 4,5 ms ; +3,3V : 1,8 ms. La pente reelle des eFuse (C167/C169/C171 = 33 nF) est a lire dans la datasheet TPS259630 puis a mesurer au courant-metre."]) + '</div><div class="col">'
    pw += '<table class="t"><tr><th>Rail</th><th>Capacite totale sur le rail</th><th>Remarque</th></tr>'
    for r, cap, note in [("+12V", "20,1 uF", "C1, C2, C161 ; PTC en amont"), ("+6V5_RAW / +6V5", "10 uF / 49,5 uF", "dont C168 47 uF apres l'eFuse U83"),
                         ("+5V_RAW / +5V", "4,7 uF / 90,7 uF", "35 condensateurs dont C170 47 uF"), ("+3,3V", "53 uF", "43 condensateurs dont C172 47 uF"),
                         ("HW_REF2V5, VREF_2V5, ADC_REF_3V", "1 uF chacune", "references")]:
        pw += f'<tr><td>{esc(r)}</td><td>{esc(cap)}</td><td>{esc(note)}</td></tr>'
    pw += '</table><div class="box warn"><b>Verifier au banc, par ordre :</b> (1) courant total a vide et en fonctionnement ; (2) courbe de demarrage de +6V5, +5V, +3,3V avec une sonde de courant ; (3) tension aux bornes de F1 et Q6 au branchement a chaud ; (4) que STOP_N, Blanking et GATE restent bas pendant tout le demarrage.</div></div></div>'
    out.append(page(pw))
    for g in G:
        out.append(group_pages(g))
    # simulations
    sim = '<h2>Simulations LTspice</h2><div class="box">Les simulations ci-dessous utilisent des modeles de composants, des pilotes de grille et des detecteurs idealises ou comportementaux. Elles ne contiennent ni le PCB (inductances parasites, plans, couplages), ni le transducteur reel, ni le comportement exact de l\'amplificateur Tomco. Les etudes du 4 et du 6 novembre precedent le changement des retards du 12 novembre : leurs valeurs de delais (330 pF) sont remplacees par celles de la simulation du 12/11 ci-dessous.</div>'
    sim += '<h3>1. Sequence de coupure : blanking d\'abord, puis bascule de charge (12/11/2026, appliquee)</h3><img class="sch" style="max-height:130mm" src="images/sim_sequence_blanking.png">'
    out.append(page(sim))
    out.append(page('<h2>Sequence de coupure : resultats et consequences</h2>' + md(read('documentation/modification_sequence_blanking_20261112.md').split('## Origine')[1].split('## Ce qui a ete fait')[0])))
    out.append(page('<h2>Entree TR de l\'IRM : simulation de la lecture au niveau de la Nucleo</h2><img class="sch" style="max-height:115mm" src="images/sim_entree_tr.png">' + md(read('documentation/simulation_entree_tr_20261112.md').split('\n', 3)[3])))
    for t, f in [('Coupure du transducteur : etude du 4 novembre', 'documentation/simulation_coupure_transducteur_20261104.md'),
                 ('Coupure du transducteur : pire cas (6 novembre)', 'documentation/simulation_coupure_pire_cas_20261106.md'),
                 ('Detection rapide : robustesse (6 novembre)', 'documentation/simulation_robustesse_20261106.md'),
                 ('ADL5511 a 517 kHz, impulsions de 50 us', 'documentation/simulation_adl5511_517k_50us.md')]:
        body = md(read(f))
        extra = ''
        if '20261104' in f:
            extra = '<img class="sch" style="max-height:80mm" src="../../simulation/ltspice/coupure_transducteur_20261104/extinction_120W.png">'
        out.append(page(f'<h2>{esc(t)}</h2>{extra}<div style="column-count:2;column-gap:8mm;font-size:8.5pt">{body}</div>', f))
    # risques
    rk = '<h2>Risques et verifications au banc</h2><div style="column-count:2;column-gap:8mm">'
    rk += '<h3>Pics de courant et de tension : ce qui est protege et ce qui ne l\'est pas</h3>' + bullets([
        "Mise sous tension : les eFuse limitent la pente (C167, C169, C171) ; le point faible est le module 6,5 V a 0,5 A. A mesurer avant tout autre test.",
        "Branchement a chaud du 12 V : PTC + TVS 15 V ; ringing possible jusqu'a ~24 V sur le 12 V : mesurer.",
        "Coupure a 120 W : pic Vds de 411 a 428 V sur des MOSFET 600 V (marge 1,40 a 1,46 ; la regle des 70 % = 420 V est depassee de 8 V au pire cas) ; TVS D4 conduit a chaque coupure a pleine puissance (0,036 mJ au plus) : prevoir une TVS qui supporte des milliers de coupures.",
        "Reprise : pic de 145 V au noeud de sortie de l'ampli dans la simulation du 12/11 (131 V avant) : a mesurer.",
        "R174 (2 W) n'est protegee que par la sequence : jamais de fermeture de la derivation avec du RF present.",
        "DC-DC isoles non regules : 17 V a vide : compatible avec les grilles (20 V) et les STGAP2SCM (26 V) ; ne pas changer de MOSFET sans reverifier.",
        "Entrees RF J1/J2 : aucune protection dediee contre les decharges ou les surtensions n'apparait au schema (terminaison 75 ohm seulement) : a evaluer."])
    rk += '<h3>Isolation galvanique</h3>' + bullets([
        "Trois pilotes isoles + DC-DC 6,4 kVDC (C3, C4, C5, C6) : respecter la regle de 1,25 mm sur les nets haute tension.",
        "Entree TR : optocoupleur et zone sans cuivre sous le cote IRM ; isolation fonctionnelle, pas de niveau medical."])
    rk += '<h3>Logique et demarrage</h3>' + bullets([
        "Verifier l'etat a la mise sous tension : Out, CONFIG_VALID, Blanking, GATE, STOP_N tous bas jusqu'a la fin du demarrage.",
        "Watchdog : frappe toutes les 4 ms, fenetre 2,2 a 9,35 ms ; charger le STM32 (TR, ADC, UART) et verifier qu'aucune frappe n'est manquee.",
        "TPS3808G01 (U18, U44, U45) et LTC6993 (U46) : composants signales en rupture ou en delai long : verifier avant la commande."])
    rk += '<h3>Mesures a faire sur la premiere carte (ordre conseille)</h3><ol>' + ''.join(f'<li>{esc(x)}</li>' for x in [
        "Courant et tensions des rails a vide, mise sous tension avec alimentation limitee.",
        "Seuils des superviseurs (4,81 / 5,17 V sur le 5 V ; 2,97 V sur le 3,3 V ; fenetre 12 V).",
        "Watchdog (WD_OK) avec firmware actif puis bloque.",
        "Chaine RF rapide : injection d'un signal connu, mesure de TP1..TP4, du declenchement et du temps jusqu'a Blanking.",
        "Retards de commande des interrupteurs (grilles, deux sondes differentielles) et temps d'extinction du RF au Tomco.",
        "Charge fictive : dissipation et temperature a 100 W (la charge est a choisir).",
        "Entree TR : retard et gigue avec le vrai signal de l'IRM.",
        "Essai SHUTDOWN et arrets d'urgence (J18, J19)."]) + '</ol></div>'
    out.append(page(rk))
    html_doc = f'<html><head><meta charset="utf-8"><style>{CSS}</style></head><body>' + ''.join(out) + '</body></html>'
    (D / 'Documentation_carte_RF_Safety.html').write_text(html_doc, encoding='utf8')
    print('html ok', len(html_doc))

if __name__ == '__main__':
    build()
