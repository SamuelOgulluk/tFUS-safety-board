"""Rebuild the existing cost report using only observed vendor prices.
No allowances, estimates or historical prices enter the displayed subtotal.
"""
from pathlib import Path
from decimal import Decimal as D, ROUND_HALF_UP
import csv,json,html,copy,sys,xml.etree.ElementTree as E
from collections import defaultdict
BASE=Path(__file__).resolve().parents[2];OUT=BASE/'output/budget'
cat=json.loads((OUT/'prix_fournisseurs_verifies.json').read_text(encoding='utf8'))
selection=json.loads((OUT/'selection_achat.json').read_text(encoding='utf8'))
bom=list(csv.DictReader((BASE/'documentation/bom_schematic_live.csv').open(encoding='utf8')))
net=E.parse(BASE/(sys.argv[1] if len(sys.argv)>1 else 'tmp/power_average.xml')).getroot()
assert {r['Reference']:r['Value'] for r in bom}=={c.get('ref'):c.findtext('value') for c in net.findall('./components/comp')}
assert set(selection)=={b['Reference'] for b in bom}
money=lambda v:format(D(v).quantize(D('.01'),rounding=ROUND_HALF_UP),'f')
def family(ref):
 return 'Points de test' if ref.startswith('TP') else 'Condensateurs' if ref.startswith('C') else 'Résistances' if ref.startswith('R') else 'Connectique / boutons' if ref.startswith(('J','SW')) else 'Relais' if ref in ['U4','U5'] else 'Circuits intégrés' if ref.startswith('U') else 'Discrets'
groups={}
for b in bom:
 ref=b['Reference'];sel=selection[ref]
 key=(sel['kind'],sel['mpn'],sel['url'])
 if key not in groups:
  groups[key]=dict(Perimetre='Carte',Categorie=family(ref),References=[],Quantite=0,MPN_propose=sel['mpn'],URL=sel['url'],Fournisseur='Mouser' if 'mouser' in sel['url'] else 'DigiKey' if 'digikey' in sel['url'] else 'Finder' if 'findernet' in sel['url'] else 'PCB',Nature=sel['kind'],Commentaire=sel['note'],Valeurs_schema=set(),Empreintes_schema=set())
 r=groups[key];r['References'].append(ref);r['Quantite']+=1;r['Valeurs_schema'].add(b['Value']);r['Empreintes_schema'].add(b['Footprint'])
rows=list(groups.values())
def price(r):
 q=r['Quantite'];kind=r['Nature'];r.update(Prix_unitaire_1_USD='',Palier_quantite='',Prix_unitaire_USD='',Total_USD='',Quantite_minimum='',Cout_lot_minimum_USD='',Stock='',Statut_prix='',Date_consultation='2026-10-23',Inclus_sous_total=False)
 if kind=='prix_reel':
  c=cat[r['URL']];assert c['currency']=='USD' and c['date']=='2026-10-23'
  # First quote per quantity from the observed CT/tube table; Digi-Reel later duplicates are ignored upstream.
  breaks={int(n):D(v) for n,v in c['breaks'].items()};assert 1 in breaks
  tier=max(n for n in breaks if n<=q)
  r.update(Prix_unitaire_1_USD=str(breaks[1]),Palier_quantite=tier,Prix_unitaire_USD=str(breaks[tier]),Total_USD=money(q*breaks[tier]),Quantite_minimum=1,Stock=c['stock'],Statut_prix='Prix catalogue vérifié',Inclus_sous_total=True)
  if c.get('arrival'):r['Commentaire']+=' '+ '; '.join(c['arrival'])+'.'
  if c['stock']=='In-Stock: 0':r['Statut_prix']='Prix vérifié — rupture'
 elif kind=='MOQ':
  sel=selection[r['References'][0]]
  r.update(Palier_quantite=sel['moq'],Prix_unitaire_USD=sel['unit_quote'],Quantite_minimum=sel['moq'],Cout_lot_minimum_USD=money(D(sel['unit_quote'])*sel['moq']),Stock='Non stocké — devis délai',Statut_prix='Prix réel au lot — pas à quantité1')
 elif kind=='PCB':r.update(Prix_unitaire_1_USD='0',Prix_unitaire_USD='0',Total_USD='0.00',Stock='Sans objet',Statut_prix='Inclus dans le PCB')
 else:r.update(Stock='Non confirmé',Statut_prix='Non chiffré — aucun prix inventé')
for r in rows:price(r)
# External equipment is separate from the board; the undefined harness has no price.
extras=[('STM32','NUCLEO-F401RE','https://www.digikey.com/en/products/detail/stmicroelectronics/NUCLEO-F401RE/4695525','Carte STM32 externe ; ST-Link inclus.'),('USB','3021003-03','https://www.digikey.com/en/products/detail/qualtek/3021003-03/1531289','USB-A vers Mini-B, longueur3 pieds ; vérifier connectique PC.'),('ALIM','GST18A12-P1J','https://www.digikey.com/en/products/detail/mean-well-usa-inc/GST18A12-P1J/7703607','12V/1.5A externe optionnel ; cordon secteur et adaptation bornier non inclus.')]
for ref,part,url,note in extras:
 r=dict(Perimetre='Externe',Categorie='Complément de banc',References=[ref],Quantite=1,MPN_propose=part,URL=url,Fournisseur='DigiKey',Nature='prix_reel',Commentaire=note,Valeurs_schema=set(),Empreintes_schema=set());price(r);rows.append(r)
r=dict(Perimetre='Externe',Categorie='Câblage',References=['FAISCEAUX'],Quantite=1,MPN_propose='À définir',URL='',Fournisseur='',Nature='non_chiffre',Commentaire='Longueurs, embouts et montage non fixés ; ancienne allocation50 USD supprimée. Devis après définition.',Valeurs_schema=set(),Empreintes_schema=set());price(r);rows.append(r)
for r in rows:
 r['References']=', '.join(r['References']);r['Valeurs_schema']=' / '.join(sorted(r['Valeurs_schema']));r['Empreintes_schema']=' / '.join(sorted(r['Empreintes_schema']))
cards=[r for r in rows if r['Perimetre']=='Carte'];priced=[r for r in cards if r['Inclus_sous_total']]
subtotal=sum(D(r['Total_USD']) for r in priced);external=sum(D(r['Total_USD']) for r in rows if r['Perimetre']=='Externe' and r['Inclus_sous_total'])
pieces=sum(r['Quantite'] for r in priced);npieces=sum(r['Quantite'] for r in cards if r['Nature'] in ['MOQ','non_chiffre'])
assigned=[x.strip() for r in cards for x in r['References'].split(',')];assert len(assigned)==len(set(assigned))==298
summary=dict(date='2026-10-23',references=298,pieces_avec_prix_quantite_carte=pieces,pieces_hors_sous_total=npieces,pastilles_PCB=30,sous_total_catalogue_carte_USD=str(subtotal),sous_total_avec_nucleo_USD=str(subtotal+D('19.07')),complements_chiffres_USD=str(external),total_complet_USD=None,estimations_USD='0',prix_historiques_USD='0',pret_a_commander=False)
# Alternatives have real prices too, but are never silently substituted or included in the subtotal.
alt=cat['https://www.digikey.com/en/products/detail/finder-relays-inc/34-81-7-005-9024/10822332']
alternatives=[dict(references='U4, U5',mpn='34.81.7.005.9024',url=alt['url'],price_1_USD=alt['breaks']['1'],qty=2,total_USD=money(D(alt['breaks']['1'])*2),note='Autre variante Finder, prix réel mais substitution NON validée pour 34.81.7.005.7048. Exclue du sous-total.')]
(OUT/'budget_data.json').write_text(json.dumps(dict(summary=summary,rows=rows,alternatives=alternatives),ensure_ascii=False,indent=2),encoding='utf8')
with (OUT/'nomenclature_chiffree.csv').open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter=';');w.writeheader();w.writerows(rows)
# One row per schematic reference is also available for direct reference lookup.
individual=[]
for r in cards:
 for ref in r['References'].split(', '):individual.append(dict(Reference=ref,MPN=r['MPN_propose'],Prix_unitaire_USD=r['Prix_unitaire_USD'],Palier_quantite=r['Palier_quantite'],Quantite_groupe=r['Quantite'],Quantite_minimum=r['Quantite_minimum'],URL=r['URL'],Statut=r['Statut_prix'],Date=r['Date_consultation']))
with (OUT/'prix_par_repere.csv').open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.DictWriter(f,fieldnames=list(individual[0]),delimiter=';');w.writeheader();w.writerows(individual)

esc=lambda x:html.escape(str(x),quote=True)
fmt=lambda v:('—' if v=='' or v is None else money(v)+' $')
style="""body{font:15px/1.5 system-ui;background:#f3f5f8;color:#162339;margin:0}main{max-width:1500px;margin:auto;padding:28px}h1{font-size:28px;margin-bottom:6px}h2{font-size:20px}small,.muted{color:#526078}.tiles{display:flex;flex-wrap:wrap;gap:20px;margin:24px 0}.tile{flex:1;min-width:220px;padding:18px;background:white;border:1px solid #dbe1e9;border-radius:8px}.num{font-size:28px;font-weight:650;color:#145da0}section{background:white;border:1px solid #dbe1e9;border-radius:8px;padding:20px;margin-bottom:20px}.alert{background:#fff5dc;border-color:#e4c874}a{color:#075bb0}table{border-collapse:collapse;width:100%;font-size:13px}th,td{padding:10px 8px;text-align:left;border-bottom:1px solid #e1e5eb;vertical-align:top}th{background:#eaf0f7;position:sticky;top:0}td.ref{min-width:130px;max-width:270px;overflow-wrap:anywhere}.money{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}.scroll{overflow:auto;max-height:800px}.pending{background:#fff6df}.tools{display:flex;flex-wrap:wrap;gap:12px;margin:16px 0}input,select,button{padding:9px 12px;font:inherit;border:1px solid #bac6d6;border-radius:5px}.source{max-width:360px;overflow-wrap:anywhere}li{margin-bottom:7px}@media print{.tools{display:none}.scroll{max-height:none;overflow:visible}th{position:static}main{padding:0}body{background:white}}"""
report=f"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Prix fournisseurs vérifiés — carte SAR</title><style>{style}</style></head><body><main><h1>Prix réels des composants — carte SAR</h1><p class="muted">Relevé du 23 octobre2026 · USD · quantité pour une carte · DigiKey/Mouser · 298 repères couverts</p>
<section class="alert"><strong>Audit matériel du 23/10 : carte non libérée pour fabrication ou usage médical.</strong><p>Coupleur non choisi, marges d'alimentation et protection moyenne à reprendre, quatre empreintes de connecteurs à corriger. Les prix fournisseurs ne constituent pas une validation de la sélection. <a href="../../docs/audit_medical_20261023.md">Lire les constats et calculs de l'audit</a>.</p></section>
<div class="tiles"><div class="tile">Sous-total des lignes chiffrées<div class="num">{fmt(subtotal)}</div><small>{pieces} pièces sur268, à prix catalogue observé. Certaines sont en rupture.</small></div><div class="tile">Avec la Nucleo<div class="num">{fmt(subtotal+D('19.07'))}</div><small>Mêmes exclusions : deux relais et C128. PCB et câblage exclus.</small></div><div class="tile">Prix estimés dans ce bilan<div class="num">Aucun</div><small>Les provisions et anciens prix non revérifiés ont été retirés.</small></div></div>
<section class="alert"><h2>Le total complet reste ouvert</h2><p><strong>Le précédent total293,52 USD était une estimation ; il est remplacé par un sous-total sourcé.</strong> Les trois pièces ci-dessous ne sont pas comptées comme si elles coûtaient zéro :</p><ul>
<li><strong>U4/U5 — Finder34.81.7.005.7048 :</strong> référence retrouvée au catalogue fabricant, aucun prix public exact retrouvé chez DigiKey/Mouser. Devis à demander. La variante9024 à26,58 USD est différente et reste exclue.</li>
<li><strong>C128 — WIMA100 µF film :</strong> prix réel Mouser35,07 USD/pièce, mais uniquement au minimum280 pièces (lot9819,60 USD). Aucun prix à quantité1 confirmé. Exclu du sous-total pour une carte.</li></ul><p>Un prix catalogue vérifié ne garantit pas un stock ni une commande immédiate. Les ruptures et variantes proposées sont indiquées ligne par ligne. Les prix publics peuvent évoluer ; il ne s’agit pas d’un devis ferme.</p></section>
<section><h2>Nomenclature : un lien produit et un prix observé</h2><p>Les pièces identiques sont regroupées pour appliquer le bon palier à la quantité totale. <strong>« Prix pour la quantité »</strong> est le tarif réellement affiché au palier applicable ; le total de ligne est arrondi au centime. Bande coupée ou tube, sans frais Digi-Reel. Une case « — » signifie absence de prix applicable, jamais0 USD.</p><div class="tools"><input id="q" aria-label="Rechercher un repère ou une pièce" placeholder="U28, R130, 100pF…"><select id="scope"><option value="">Tous les périmètres</option><option>Carte</option><option>Externe</option></select><select id="status"><option value="">Tous les statuts</option><option value="prix_reel">Prix vérifiés</option><option value="non_chiffre">Sans prix</option><option value="MOQ">Minimum de commande</option></select><button onclick="window.print()">Imprimer / PDF</button><a href="nomenclature_chiffree.csv" download>CSV regroupé</a><a href="prix_par_repere.csv" download>CSV par repère</a></div><p id="count" class="muted"></p><div class="scroll"><table><thead><tr><th>Périmètre / repères</th><th>Référence et fiche directe</th><th>Qté carte</th><th>Prix à1 USD</th><th>Palier</th><th>Prix pour la quantité USD</th><th>Total inclus USD</th><th>Stock / statut / remarque</th></tr></thead><tbody>"""
for r in rows:
 link=f'<a href="{esc(r["URL"])}" target="_blank" rel="noopener">{esc(r["MPN_propose"])}</a>' if r['URL'] else esc(r['MPN_propose'])
 status=f'{esc(r["Stock"])}<br><strong>{esc(r["Statut_prix"])}</strong><br>{esc(r["Commentaire"])}'
 if r['Nature']=='MOQ':status+=f'<br><strong>MOQ{r["Quantite_minimum"]} ; lot minimum : {fmt(r["Cout_lot_minimum_USD"])}</strong>'
 report+=f'<tr data-scope="{esc(r["Perimetre"])}" data-status="{esc(r["Nature"])}" class="{"pending" if r["Nature"] in ["non_chiffre","MOQ"] else ""}"><td class="ref">{esc(r["Perimetre"])} · {esc(r["Categorie"])}<br><strong>{esc(r["References"])}</strong></td><td class="source">{link}<br><small>{esc(r["Fournisseur"])} · {esc(r["Valeurs_schema"])}<br>Relevé : {esc(r["Date_consultation"])}</small></td><td>{r["Quantite"]}</td><td class="money">{fmt(r["Prix_unitaire_1_USD"])}</td><td>{r["Palier_quantite"]}</td><td class="money">{esc(r["Prix_unitaire_USD"] or "—")}</td><td class="money">{fmt(r["Total_USD"])}</td><td class="source">{status}</td></tr>'
report+='</tbody></table></div></section><section><h2>Variante de relais : prix réel, substitution non validée</h2>'
for a in alternatives:report+=f'<p><a href="{esc(a["url"])}">Finder{esc(a["mpn"])}</a> : {fmt(a["price_1_USD"])} à l’unité, soit {fmt(a["total_USD"])} pour2. {esc(a["note"])}</p>'
report+="""</section><section><h2>Périmètre et vérifications</h2><ul><li>Chaque repère actif apparaît exactement une fois : 265 pièces avec un tarif applicable, trois pièces hors sous-total, et30 pastilles de test intégrées au PCB.</li><li>Les propositions d’achat pour les composants génériques respectent la valeur et la spécification indiquées ; elles ne modifient pas le schéma. Les remplacements U1/J6/J7 et la mécanique des connecteurs restent à valider.</li><li>Empreintes erronées préexistantes : C32/C33/C34, J3/J8, J4/J5. Le chiffrage ne les corrige pas et ne valide pas la fabrication.</li><li>Les faisceaux non définis, PCB, assemblage, taxes, port et droits restent hors sous-total. Les anciennes allocations de câblage et PCB ne sont plus additionnées aux prix réels.</li><li>Choisir les offres directes DigiKey/Mouser. Agrément fabricant distinct d’un éventuel agrément achats institutionnel ; ce dernier n’est pas vérifié.</li></ul><p>Sources : netlist du schéma actuel et nomenclature298 repères, comparées automatiquement ; prix enregistrés avec URL, date et paliers. Les versions précédentes sont conservées dans archive/.</p></section></main><script>const all=[...document.querySelectorAll('tbody tr')];function filter(){const q=document.getElementById('q').value.toLowerCase(),s=document.getElementById('scope').value,p=document.getElementById('status').value;let n=0;all.forEach(r=>{r.hidden=!!((q&&!r.textContent.toLowerCase().includes(q))||(s&&r.dataset.scope!==s)||(p&&r.dataset.status!==p));if(!r.hidden)n++});document.getElementById('count').textContent=n+' lignes affichées sur '+all.length}['q','scope','status'].forEach(id=>document.getElementById(id).addEventListener('input',filter));filter();</script></body></html>"""
# Correct spacing in explanatory prose without altering identifiers or numeric source data.
for a,b in [('octobre2026','octobre 2026'),('sur268','sur 268'),('total293','total 293'),('Finder34','Finder 34'),('variante9024','variante 9024'),('à26','à 26'),('WIMA100','WIMA 100'),('Mouser35','Mouser 35'),('minimum280','minimum 280'),('lot9819','lot 9819'),('quantité1','quantité 1'),('jamais0','jamais 0'),('MOQ280','MOQ 280'),('pour2','pour 2'),('et30','et 30'),('nomenclature298','nomenclature 298')]:report=report.replace(a,b)
(OUT/'bilan_economique.html').write_text(report,encoding='utf8')
md=f"""# Prix fournisseurs vérifiés — carte SAR

Relevé du23/10/2026, USD, DigiKey/Mouser. Aucun prix estimé ou historique non revérifié dans les sommes.

- Sous-total catalogue de **{pieces} pièces sur268 : {fmt(subtotal)}**.
- Même sous-total avec NUCLEO-F401RE : **{fmt(subtotal+D('19.07'))}**.
- **Total complet non disponible** : deux relais exacts U4/U5 sans prix et C128 sans offre à quantité1. Ils ne sont pas considérés gratuits.
- C128 : tarif réel Mouser35,07 USD au minimum280, multiple140, soit9819,60 USD pour le lot minimal ; exclu du sous-total d’une carte.
- 298 repères couverts exactement une fois ; 30 sont des pastilles PCB. Les ruptures, propositions et variantes non validées sont signalées.

[Bilan détaillé et fiches produit](bilan_economique.html) · [CSV regroupé](nomenclature_chiffree.csv) · [Un lien par repère](prix_par_repere.csv).

Le tarif applicable tient compte de la quantité totale de chaque référence pour une carte. Les frais de port, taxes, droits, PCB, assemblage et faisceaux non définis sont exclus. Prix publics observés, pas un devis ferme ni une garantie de stock. Aucun achat ni changement de schéma.

Les précédents293,52 USD mélangeaient estimations et prix relevés ; cette version remplace ce montant par un sous-total de prix observés. Versions précédentes dans archive/.
"""
(OUT/'README.md').write_text(md,encoding='utf8')
print(json.dumps(summary,ensure_ascii=False,indent=2))
print('Verified catalogue prices only. All298 refs assigned; no estimated cost in subtotal.')
