"""Synchronise the existing procurement report; never invent new prices."""
from pathlib import Path
from decimal import Decimal as D, ROUND_HALF_UP
import csv,json,copy,re,html,xml.etree.ElementTree as E

base=Path('output/budget');backup=Path('tmp/before_corrections_20261026/output/budget')
# The backup follows the original directory name; accept the recorded layout.
if not backup.is_dir():backup=Path('tmp/before_corrections_20261026/budget')
assert backup.is_dir()
selection=json.loads((backup/'selection_achat.json').read_text(encoding='utf8'))
catalog=json.loads((base/'prix_fournisseurs_verifies.json').read_text(encoding='utf8'))
old=E.parse('tmp/revue_schema_20261026.xml').getroot();new=E.parse('tmp/corrections_20261026.xml').getroot()
oc={c.get('ref'):c for c in old.findall('./components/comp')};nc={c.get('ref'):c for c in new.findall('./components/comp')}
urls={
 'U7':'https://www.ti.com/lit/ds/symlink/tps7a26.pdf',
 'U51':'https://www.ti.com/lit/ds/symlink/tlv9032.pdf',
 'U59':'https://www.analog.com/media/en/technical-documentation/data-sheets/AD734.pdf',
 'U61':'https://www.ti.com/lit/ds/symlink/opa2192.pdf',
 'U62':'https://www.analog.com/media/en/technical-documentation/data-sheets/3261fb.pdf',
 'U63':'https://www.ti.com/lit/ds/symlink/tps3702.pdf','U64':'https://www.ti.com/lit/ds/symlink/tps3702.pdf',
 'U65':'https://www.ti.com/lit/ds/symlink/tps3700.pdf','U66':'https://www.ti.com/lit/ds/symlink/sn74ahct1g14.pdf',
 'C128':'https://www.wima.de/wp-content/uploads/media/e_WIMA_MKS_4.pdf',
 'D3':'https://assets.nexperia.com/documents/data-sheet/BAV199.pdf'}
invalidated=[]
for ref,c in nc.items():
 oldc=oc.get(ref)
 props=lambda comp:{p.get('name'):p.get('value') for p in comp.findall('property')}
 changed=oldc is None or any(oldc.findtext(k)!=c.findtext(k) for k in ['value','footprint']) or any(props(oldc).get(k)!=props(c).get(k) for k in ['Tolerance','TCR_requirement'])
 if ref=='C81':
  selection[ref]=dict(kind='non_chiffre',mpn='GRM188R71H104JA93J',url='https://www.digikey.com/en/products/detail/murata-electronics/GRM188R71H104JA93J/7927538',note='100 nF, 50 V, X7R, 5%, 0603 : remplace la proposition 16 V incompatible avec la specification >=25 V. Prix et conditionnement a verifier.')
  invalidated.append(ref)
 elif changed:
  invalidated.append(ref)
  if ref.startswith('TP'):selection[ref]=dict(kind='PCB',mpn='Pastille de test',url='',note='Pastille integree au futur PCB.')
  else:
   value=c.findtext('value');note='Ajout ou correction du 26/10 : ancien prix retire ; aucun nouveau prix suppose. '
   if ref.startswith('R'):note+='Selection exacte : '+value+', 0603, 0.1%, TCR <=10 ppm/K et tolerance totale <=0.2% a qualifier.'
   elif ref.startswith('C'):note+='Verifier tolerance, tension, capacite effective/fuite et correspondance mecanique avant achat.'
   selection[ref]=dict(kind='non_chiffre',mpn=value if ref.startswith(('U','D')) else 'A selectionner : '+value,url=urls.get(ref,''),note=note)
   if ref=='C128':selection[ref]['mpn']='MKS4C051005F00JSSD';selection[ref]['note']+=' Candidat catalogue WIMA : 10uF 63V 5%, 26.5x8.5x18.5mm, pas22.5mm. Offre distributeur exacte a confirmer.'
assert set(selection)==set(nc)
(base/'selection_achat.json').write_text(json.dumps(selection,ensure_ascii=False,indent=2),encoding='utf8')
money=lambda x:format(D(x).quantize(D('.01'),rounding=ROUND_HALF_UP),'f')
groups={}
for ref,c in nc.items():
 s=selection[ref];key=s['kind'],s['mpn'],s['url']
 if key not in groups:groups[key]=dict(Perimetre='Carte',References=[],Quantite=0,MPN_propose=s['mpn'],URL=s['url'],Nature=s['kind'],Commentaire=s['note'],Valeurs_schema=set(),Prix_unitaire_USD='',Total_USD='',Date_consultation='',Inclus_sous_total=False,Statut_prix='Non chiffre - prix non verifie pour cette selection')
 r=groups[key];r['References'].append(ref);r['Quantite']+=1;r['Valeurs_schema'].add(c.findtext('value'))
rows=list(groups.values())
for r in rows:
 if r['Nature']=='prix_reel':
  quote=catalog[r['URL']];breaks={int(k):D(v) for k,v in quote['breaks'].items()};q=r['Quantite'];tier=max(k for k in breaks if k<=q)
  r.update(Prix_unitaire_USD=str(breaks[tier]),Total_USD=money(q*breaks[tier]),Date_consultation=quote['date'],Inclus_sous_total=True,Statut_prix='Prix catalogue observe - '+quote['stock'])
 elif r['Nature']=='PCB':r.update(Total_USD='0.00',Statut_prix='Pastille du futur PCB - aucun composant achete')
 r['References']=', '.join(sorted(r['References']));r['Valeurs_schema']=' / '.join(sorted(r['Valeurs_schema']))
subtotal=sum(D(r['Total_USD']) for r in rows if r['Inclus_sous_total'])
priced=sum(r['Quantite'] for r in rows if r['Inclus_sous_total']);pads=sum(r['Quantite'] for r in rows if r['Nature']=='PCB')
pending=len(nc)-priced-pads
summary=dict(date_schema='2026-10-26',date_prix_conserves='2026-10-23',references=len(nc),pieces_avec_prix_quantite_carte=priced,pieces_hors_sous_total=pending,pastilles_PCB=pads,sous_total_catalogue_carte_USD=str(subtotal),total_complet_USD=None,pret_a_commander=False,prix_estimes_USD='0',prix_invalides=invalidated)
(base/'budget_data.json').write_text(json.dumps(dict(summary=summary,rows=rows),ensure_ascii=False,indent=2),encoding='utf8')
with (base/'nomenclature_chiffree.csv').open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter=';');w.writeheader();w.writerows(rows)
individual=[]
for r in rows:
 for ref in r['References'].split(', '):individual.append(dict(Reference=ref,MPN=r['MPN_propose'],Prix_unitaire_USD=r['Prix_unitaire_USD'],URL=r['URL'],Statut=r['Statut_prix'],Date=r['Date_consultation']))
with (base/'prix_par_repere.csv').open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.DictWriter(f,fieldnames=list(individual[0]),delimiter=';');w.writeheader();w.writerows(individual)
esc=lambda s:html.escape(str(s),quote=True)
oldhtml=(backup/'bilan_economique.html').read_text(encoding='utf8');style=re.search(r'<style>(.*?)</style>',oldhtml,re.S).group(1)
report=f'''<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>Budget synchronise aux schemas du 26 octobre</title><style>{style}</style></head><body><main>
<h1>Composants et prix verifies</h1><p>Schemas du 26 octobre 2026 : {len(nc)} reperes. Prix conserves : releves DigiKey/Mouser du 23 octobre 2026, USD.</p>
<section class="alert"><strong>Le cout complet reste ouvert.</strong><p>Les anciens prix des composants modifies ont ete retires. {pending} pieces restent sans prix applicable confirme ; elles ne sont pas comptees comme gratuites. La colonne lien donne la page fournisseur existante ou la fiche fabricant lorsqu'une offre exacte reste a trouver.</p><p>Carte non liberee pour usage medical : calibration, qualification des composants et essais de defauts restent necessaires. Le PCB experimental n'entre pas dans cette verification.</p><a href="../../docs/corrections_schemas_20261026.md">Corrections et limites de validation</a></section>
<div class="tiles"><div class="tile">Sous-total catalogue documente<div class="num">{money(subtotal)} $</div><small>{priced} pieces avec prix observe ; {pending} pieces non chiffrees et {pads} pastilles.</small></div><div class="tile">Total complet<div class="num">Non disponible</div><small>Aucun prix estime ajoute. PCB, montage, faisceaux, frais et materiel externe exclus.</small></div></div>
<p><a href="nomenclature_chiffree.csv">CSV groupe</a> · <a href="prix_par_repere.csv">CSV par repere</a></p>
<section><input id="q" placeholder="Rechercher un repere ou un composant" style="width:90%"><div class="scroll"><table><thead><tr><th>Reperes / quantite</th><th>Composant / lien</th><th>Prix unitaire USD</th><th>Total inclus USD</th><th>Statut / date / remarque</th></tr></thead><tbody>'''
for r in rows:
 link=f'<a href="{esc(r["URL"])}">{esc(r["MPN_propose"])}</a>' if r['URL'] else esc(r['MPN_propose'])
 report+=f'<tr><td>{esc(r["References"])}<br>{r["Quantite"]} piece(s)</td><td>{link}<br>{esc(r["Valeurs_schema"])}</td><td>{esc(r["Prix_unitaire_USD"] or "—")}</td><td>{esc(r["Total_USD"] or "—")}</td><td>{esc(r["Statut_prix"])}<br>{esc(r["Date_consultation"])}<br>{esc(r["Commentaire"])}</td></tr>'
report+='''</tbody></table></div></section></main><script>document.getElementById('q').addEventListener('input',e=>document.querySelectorAll('tbody tr').forEach(r=>r.hidden=!r.textContent.toLowerCase().includes(e.target.value.toLowerCase())))</script></body></html>'''
(base/'bilan_economique.html').write_text(report,encoding='utf8')
(base/'README.md').write_text(f'''# Budget synchronise aux schemas du 26 octobre 2026

{len(nc)} reperes : {priced} pieces avec prix catalogue observe le 23 octobre, {pending} non chiffrees, {pads} pastilles. Sous-total partiel : **{money(subtotal)} USD**. Total complet non disponible ; aucun nouveau prix estime.

Les prix des composants modifies sont retires jusqu'a verification de leur nouvelle selection. Le budget concerne les composants de la carte ; materiel externe, PCB, assemblage et faisceaux exclus.

[Bilan](bilan_economique.html) · [Prix par repere](prix_par_repere.csv).
''',encoding='utf8')
print(json.dumps(summary,ensure_ascii=False,indent=2))
