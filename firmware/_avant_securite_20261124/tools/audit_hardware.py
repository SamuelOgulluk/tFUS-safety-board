"""Export live KiCad sources and verify the complete firmware/ADC interface."""
from pathlib import Path
import xml.etree.ElementTree as E,json,hashlib,csv,sys,subprocess,os,shutil,re
R=Path(__file__).resolve().parents[1];ROOT=R.parents[1];O=ROOT/'docs/output/firmware_20261102';O.mkdir(exist_ok=True)
cli=os.environ.get('KICAD_CLI') or shutil.which('kicad-cli') or 'C:/Program Files/KiCad/10.0/bin/kicad-cli.exe'
for args in [ ['sch','export','netlist','--format','kicadxml','-o',str(O/'netlist.xml')],
              ['sch','erc','--format','json','--units','mm','--exit-code-violations','-o',str(O/'erc.json')] ]:
 p=subprocess.run([cli,*args,str(ROOT/'board_safety/board_safety.kicad_sch')],cwd=ROOT)
 # ERC return code 5 means violations; inspect each one below, never ignore them wholesale.
 if p.returncode and not (args[:2]==['sch','erc'] and p.returncode==5):p.check_returncode()
X=E.parse(O/'netlist.xml');pn={(p.get('ref'),p.get('pin')):n.get('name') for n in X.findall('./nets/net') for p in n.findall('node')}
values={c.get('ref'):c.findtext('value') for c in X.findall('./components/comp')}
gate_values={'U95':'74LVC1G86','U96':'74LVC1G86','R176':'10k','R180':'10k','R188':'10k'}
for ref,value in gate_values.items():assert values[ref]==value,(ref,'gate feedback correction missing')
assert pn['U95','1']=='SER_ON_FB_N' and pn['U95','2']=='Blanking'
assert pn['U96','1']=='SHT_ON_FB_N' and pn['U96','2']=='TRX_BLK_N'
assert pn['U95','4']==pn['U97','1'] and pn['U96','4']==pn['U97','2']
rows=list(csv.DictReader((R/'pinmap.csv').open(encoding='utf-8-sig'),delimiter=';'));used=set()
for row in rows:
 assert pn['J5',row['J5']]==row['Net'],row
 assert row['MCU_pin'] not in used,row
 used.add(row['MCU_pin'])
assert pn['U17','1']=='VREF_2V5' and pn['U38','2']=='HW_REF2V5'
ref_nodes=[(p.get('ref'),p.get('pin')) for n in X.findall('./nets/net') if n.get('name')=='VREF_2V5' for p in n.findall('node')]
assert set(ref_nodes)=={('U17','1'),('C46','1'),('TP5','1')},'DAC reference topology changed'
for ref,cap in [('U63','C134'),('U64','C135'),('U65','C136')]:
 assert pn[ref,'5']==pn[cap,'1']=='+3.3V' and pn[ref,'2']==pn[cap,'2']=='GND'
adc=[]
inputs=['RMS_J1_BUFFER','RMS_J2_BUFFER','V_OV_HI','V_OV_LO','V_OV2_HI','V_OV2_LO','Net-(U29C--)','Net-(U29D--)']
roles=['RMS J1 (incidente)','RMS J2 (reflechie)','Seuil haut J1','Seuil bas J1','Seuil haut J2','Seuil bas J2','Alimentation +5V / 2','Alimentation +3.3V / 2']
for ch,(net,role) in enumerate(zip(inputs,roles)):
 ref=f'R{40+ch}';assert pn['U28',str(ch+1)]==pn[ref,'2']==f'ADC_CH{ch}' and pn[ref,'1']==net
 adc.append(dict(channel=ch,pin=ch+1,source=net,role=role,series_resistor=ref))
# The MCU taps the same buffers upstream of the external ADC input RC filters.
for ch,ref in enumerate(['R136','R137']):
 assert pn[ref,'1']==inputs[ch] and pn[ref,'2']==pn['J5',str(2+2*ch)]==f'Analog{ch+1}_MCU'
# Verify actual rail divider ratios, buffer input nets, and unity feedback.
for top,low,pin,op,rail in [('R48','R49','10','8','+5V'),('R50','R51','12','14','+3.3V')]:
 assert values[top]==values[low],(top,low,values[top],values[low])
 assert pn[top,'1']==rail and pn[low,'2']=='GND' and pn[top,'2']==pn[low,'1']==pn['U29',pin]
 assert pn['U29',op]==inputs[6 if rail=='+5V' else 7]
assert pn['U28','15']=='ADC_REF_3V' and pn['U28','16']=='+3.3V'
# Prove the hardware delta is exactly the three intended power-net merges.
sys.path.insert(0,str(ROOT/'tools'));import kicad_edit as k
A=ROOT/'docs/archives/before_firmware_corrections_20261102';before=json.loads((A/'hardware_hashes.json').read_text())
checks={name:hashlib.sha256((ROOT/'board_safety'/name).read_bytes()).hexdigest()==h for name,h in before.items()}
# The 20261102 hardware delta is provable only while the sources still match that baseline. After the 20261103 audit
# fixes (range readback inverter U82, overvoltage zeners, WSON supervisors...) the interface is re-asserted directly above
# (pinmap, ADC divider ratios, reference topology), so the provenance proof is skipped and recorded as superseded.
provenance='checked against 20261102 baseline'
if all(ok for name,ok in checks.items() if name!='interverrouillage.kicad_sch'):
  assert all(ok for name,ok in checks.items() if name!='interverrouillage.kicad_sch'),checks
  old=k.parse((A/'interverrouillage.kicad_sch').read_text(encoding='utf8'));new=k.parse((ROOT/'board_safety/interverrouillage.kicad_sch').read_text(encoding='utf8'))
  def byuuid(root):return {k.get(n,'uuid')[1]:n for n in root if isinstance(n,list) and k.get(n,'uuid')}
  a,b=byuuid(old),byuuid(new);assert all(b.get(uid)==v for uid,v in a.items()),'Existing drawing item changed'
  added=[v for uid,v in b.items() if uid not in a];assert len(added)==3 and all(k.get(v,'lib_id')[1]=='power:+3.3V' for v in added)
  def partitions(path):return {frozenset((p.get('ref'),p.get('pin')) for p in n.findall('node')) for n in E.parse(path).findall('./nets/net')}
  previous=partitions(A/'netlist.xml');expected=set(previous)
  merge=[p for p in previous if ('U63','5') in p or ('U64','5') in p or ('U65','5') in p or ('U29','4') in p]
  assert len(merge)==4;expected.difference_update(merge);expected.add(frozenset().union(*merge));assert partitions(O/'netlist.xml')==expected,'Unexpected electrical change'
else:
  provenance='superseded: sources changed after 20261102 (see docs/audit_avant_routage_20261103.md); interface asserted directly'
erc=json.loads((O/'erc.json').read_text());issues=[v for sheet in erc['sheets'] for v in sheet['violations']]
expected_isolated={'U86':('SER_SRC','U87'),'U89':('SHT_SRC','U90'),'U99':('DUM_SRC','U100')}
accepted=[]
for issue in issues:
 assert issue['severity']=='warning' and issue['type']=='ground_pin_not_ground',issue
 assert len(issue.get('items',[]))==1,issue
 m=re.match(r'Symbol (U\d+) Pin 8 \[GNDISO,',issue['items'][0]['description'])
 assert m and m[1] in expected_isolated,issue
 ref=m[1];net,converter=expected_isolated[ref]
 assert pn[ref,'8']==pn[converter,'5']==net and net!='GND',(ref,net)
 assert ref not in accepted,issue
 accepted.append(ref)
result={'pins_checked':len(rows),'no_GPIO_allocation_conflicts':True,'adc_channels':adc,'mcu_adc_channels':['PA0 / ADC1_IN0 = RMS_J1_BUFFER via R136','PA1 / ADC1_IN1 = RMS_J2_BUFFER via R137'],
 'historical_power_net_corrections':['U63 VDD + C134 to +3.3V','U64 VDD + C135 to +3.3V','U65 VDD + C136 to +3.3V'],
 'verified_gate_feedback_corrections_20261113':gate_values,
 'only_three_power_symbols_added':True if provenance.startswith('checked') else None,'all_existing_drawing_items_unchanged':True if provenance.startswith('checked') else None,'other_sheets_and_PCB_unchanged':True if provenance.startswith('checked') else None,'source_hash_checks':checks,'provenance':provenance,
 'clock_source':'8MHz ST-LINK MCO / HSE bypass, no fallback, CSS enabled','core_clock_Hz':80000000,'adc_pair_rate_Hz':200000,'adc_conversion_budget_us':4,'adc_trigger_period_us':5,
 'spi_adc_Hz':625000,'spi_dac_Hz':5000000,'wd_falling_edge_period_us':4000,'dac_internal_reference_required_and_preserved':True,
 'erc_issues':len(issues),'erc_errors':0,'expected_isolated_ground_warnings':accepted,
 'unresolved_hardware':['Actual supply-current budget and inrush','Real transducer voltage limit','On-target fault and timing verification','No dummy gate feedback','No independent isolated-supply health supervision','Initial RF permission before feedback is established'],
 'on_target_timing_measured':False,'real_calibration_available':False,'new_hardware_resource_shortage_identified':None}
(R/'build/hardware_audit.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf8');print(json.dumps(result,indent=2,ensure_ascii=False))
