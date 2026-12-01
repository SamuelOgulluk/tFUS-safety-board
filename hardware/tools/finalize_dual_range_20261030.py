from pathlib import Path
import json,hashlib,sys,xml.etree.ElementTree as E,shutil,csv
sys.path.insert(0,'hardware/tools');import kicad_edit as k
B=Path('hardware/board_safety');O=Path('output/dual_range_20261030');G=Path('output/guide_actuel');A=Path('archives/before_dual_range_20261030')
def graph(p):return {frozenset((v.get('ref'),v.get('pin')) for v in n.findall('node')) for n in E.parse(p).findall('./nets/net')}
assert graph(G/'netlist.xml')==graph(O/'staging.xml')
oldhash=json.loads((O/'source_hashes_before.json').read_text());guidehash=json.loads((O/'guide_sources_before_build.json').read_text())
assert all(hashlib.sha256((B/n).read_bytes()).hexdigest()==h for n,h in guidehash.items())
changed={'board_safety.kicad_sch','detection_rapide.kicad_sch','interverrouillage.kicad_sch','RF_Verified.kicad_sym'}
assert all(hashlib.sha256((B/n).read_bytes()).hexdigest()==h for n,h in oldhash.items() if n not in changed)
for p in B.glob('*.kicad_sch'):
 r=k.parse(p.read_text(encoding='utf8'));ar=k.parse((A/p.name).read_text(encoding='utf8'));rs={str(k.get(z,'uuid')[1]):z for z in k.kids(r,'symbol')}
 for z in k.kids(ar,'symbol'):
  if str(k.prop(z,'Reference')[2]).startswith('#'):continue
  zz=rs[str(k.get(z,'uuid')[1])];assert k.get(z,'at')==k.get(zz,'at');assert k.get(z,'mirror')==k.get(zz,'mirror')
proof=json.loads((O/'verification.json').read_text(encoding='utf8'));proof['final_layout_original_components_preserved']=True;proof['final_netlist_matches_simulated_design']=True;proof['source_sha256_after']={n:hashlib.sha256((B/n).read_bytes()).hexdigest() for n in oldhash};(O/'verification.json').write_text(json.dumps(proof,indent=2,ensure_ascii=False),encoding='utf8')
shutil.copy2(G/'netlist.xml',O/'netlist.xml');shutil.copy2(G/'erc.json',O/'erc_after.json')
gproof=json.loads((G/'guide_verification.json').read_text(encoding='utf8'));gproof['guide_generation_native_files_unchanged']=True;gproof['engineering_change_verification']='../dual_range_20261030/verification.json';(G/'verification.json').write_text(json.dumps(gproof,indent=2,ensure_ascii=False),encoding='utf8')
(G/'source_hashes_before.json').write_text(json.dumps(guidehash,indent=2),encoding='utf8')
# Refresh the technical BOM; supplier prices are intentionally not fabricated or modified.
x=E.parse(G/'netlist.xml');rows=[]
for c in x.findall('./components/comp'):
 ref=c.get('ref');sp=c.find('sheetpath');rows.append([ref,c.findtext('value'),c.findtext('footprint'),sp.get('names') if sp is not None else ''])
with Path('documentation/bom_schematic_live.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f,delimiter=';');w.writerow(['Reference','Value','Footprint','Sheet']);w.writerows(rows)
Path('documentation/guide_carte_illustre.md').write_text('''# Guide illustré actuel — deux gammes RF

- [Guide HTML avec recherche](../output/guide_actuel/index.html).
- [Guide PDF, 64 pages](../output/guide_actuel/guide_illustre_carte.pdf).
- [Schémas PDF, six feuilles](../output/guide_actuel/schemas_compacts.pdf).
- [Index des 290 composants et 318 unités de symbole](../output/guide_actuel/index_composants.csv).
- [Deux gammes RF : fonctionnement, équations et limites](gammes_rf_001_100W_20261030.md).
- [Vérification de la modification matérielle](../output/dual_range_20261030/verification.json).

49 groupes sont illustrés à partir des schémas natifs. La disposition des composants existants est conservée. La modification se limite aux voies rapides, aux broches libres de l’interface STM32 et aux deux entrées libres de la sécurité. Le PCB et les autres feuilles sont inchangés. Aucun firmware n’est développé.

Les 20 cas analogiques et les 16 points de contrôle logiques donnent les résultats attendus dans leurs modèles respectifs. Ces essais ne qualifient pas la carte pour la fabrication médicale. Trois anomalies ERC préexistantes subsistent : VDD de U63, U64 et U65. La précision des RMS à 0,01 W reste à caractériser, et la directivité du coupleur limite la distinction de faibles réflexions sous forte puissance incidente.

La BOM technique est actualisée ; le budget fournisseur n’a pas été recalculé dans cette modification. Les schémas/simulations historiques ne représentent pas cette nouvelle révision. Les équations RMS restent dans [la note pour le futur firmware](transfert_rms_pour_firmware_stm32.md).
''',encoding='utf8')
print('FINAL CHECK: all original positions preserved; unchanged sheets and PCB identical; graph verified; technical BOM updated.')
