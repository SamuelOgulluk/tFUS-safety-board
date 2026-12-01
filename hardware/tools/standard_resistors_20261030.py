from pathlib import Path
import json,xml.etree.ElementTree as E,shutil,hashlib,re
O=Path('output/standard_resistors_20261030');a=E.parse(O/'netlist_before.xml').getroot();b=E.parse(O/'staging_netlist.xml').getroot();changes=json.loads((O/'changes.json').read_text())
def parts(x):return {c.get('ref'):c for c in x.findall('./components/comp')}
def partitions(x):return {frozenset((p.get('ref'),p.get('pin')) for p in n.findall('node')) for n in x.findall('./nets/net')}
aa,bb=parts(a),parts(b);assert set(aa)==set(bb);assert partitions(a)==partitions(b)
for ref in aa:
 assert aa[ref].findtext('footprint')==bb[ref].findtext('footprint')
 expected=changes[ref][1] if ref in changes else aa[ref].findtext('value');assert bb[ref].findtext('value')==expected
 def tol(n):return next((p.get('value') for p in n.findall('property') if p.get('name')=='Tolerance'),None)
 assert tol(aa[ref])==tol(bb[ref]),ref
E96=[100,102,105,107,110,113,115,118,121,124,127,130,133,137,140,143,147,150,154,158,162,165,169,174,178,182,187,191,196,200,205,210,215,221,226,232,237,243,249,255,261,267,274,280,287,294,301,309,316,324,332,340,348,357,365,374,383,392,402,412,422,432,442,453,464,475,487,499,511,523,536,549,562,576,590,604,619,634,649,665,681,698,715,732,750,768,787,806,825,845,866,887,909,931,953,976]
E24=[100,110,120,130,150,160,180,200,220,240,270,300,330,360,390,430,470,510,560,620,680,750,820,910]
rows=[]
for ref,c in bb.items():
 if not re.fullmatch(r'R\d+',ref):continue
 val=c.findtext('value');v=float(val.lower().replace('k','e3').replace('m','e6'));norm=next((series for series,ls in [('E96',E96),('E24',E24)] if any(abs(v-n*10**d)<v*1e-8 for n in ls for d in range(-2,6))),None);assert norm,(ref,val)
 rows.append({'ref':ref,'value':val,'series':norm,'tolerance':tol(c),'footprint':c.findtext('footprint')})
def err(p):
 x=json.loads(p.read_text(encoding='utf8'));return {(v['type'],tuple(sorted(i.get('uuid','') for i in v['items']))) for s in x['sheets'] for v in s['violations'] if v['type']!='lib_symbol_issues'}
assert err(O/'erc_before.json')==err(O/'erc_staging.json')
S=Path('archives/before_standard_resistors_20261030');B=Path('hardware/board_safety')
for name in ['board_safety.kicad_sch','interverrouillage.kicad_sch']:
 assert (S/name).read_bytes()==(B/name).read_bytes();shutil.copy2(O/'staging'/name,B/name)
proof={'resistors_checked':len(rows),'all_resistors_E24_or_E96':True,'changed_references':changes,'component_count':len(bb),'net_partitions_identical':True,'footprints_identical':True,'tolerances_identical':True,'erc_unchanged_ignoring_staging_library_path_issues':True,'erc_existing_issue_count':62,'nominal_voltage_calculations':{'regulator_V_before':1.24*(1+30300/10000),'regulator_V_after':1.24*(1+30900/10200),'UV5_V_before':3.234*(1+493/1000),'UV5_V_after':3.234*(1+499/1000),'OV12_V_before':.4*(1+352000/10000),'OV12_V_after':.4*(1+348000/10000)},'resistor_inventory':rows,'native_source_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in B.glob('*.kicad_sch') if p.stem!='support_nucleo'}}
(O/'verification.json').write_text(json.dumps(proof,indent=2,ensure_ascii=False)+'\n',encoding='utf8');shutil.copy2(O/'staging_netlist.xml',O/'netlist.xml');print('Applied four verified values;',len(rows),'standard resistors; electrical graph, tolerances and footprints unchanged.')
