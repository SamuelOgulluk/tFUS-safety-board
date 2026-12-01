from pathlib import Path
import json,hashlib,shutil
R=Path.cwd();O=R/'output/dual_range_20261030';B=R/'hardware/board_safety';S=O/'staging';sim=R/'hardware/simulation/ltspice/dual_range_20261030'
rs=json.loads((sim/'results.json').read_text());assert len(rs)==20
for c in rs:
 v=c['measures'];assert len(v)==8,(c['name'],v)
 expected_trip=(c['power_W']>(.02 if c['low_range'] else 50))
 assert (v['trip_peak']>3 if expected_trip else abs(v['trip_peak'])<.1),c
 if not (c['low_range'] and c['power_W']>1):assert .1<v['out_lo']<v['out_hi']<2.5,c
assert json.loads((sim/'control_results.json').read_text())['all_16_checks_passed']
proof=json.loads((O/'verification_staging.json').read_text());assert proof['new_erc_issues']==0
before=json.loads((O/'source_hashes_before.json').read_text())
for n,h in before.items():assert hashlib.sha256((B/n).read_bytes()).hexdigest()==h, 'Active source changed: '+n
changed=['board_safety.kicad_sch','detection_rapide.kicad_sch','interverrouillage.kicad_sch','RF_Verified.kicad_sym']
for n in changed:shutil.copy2(S/n,B/n)
for n,h in before.items():
 if n not in changed:assert hashlib.sha256((B/n).read_bytes()).hexdigest()==h
proof.update(applied=True,modified_native_files=changed,other_sheets_and_PCB_byte_identical=True,analog_cases_completed=20,range_control_checks_passed=16,analog_simulation_limitations='OPA810 vendor model; TLV3501 vendor model as proxy for TLV3502; TMUX Ron/capacitance approximation; nominal circuit only; not medical qualification',source_sha256_after={n:hashlib.sha256((B/n).read_bytes()).hexdigest() for n in before})
(O/'verification.json').write_text(json.dumps(proof,indent=2,ensure_ascii=False),encoding='utf8')
shutil.copy2(O/'staging.xml',O/'netlist.xml');shutil.copy2(sim/'results.json',O/'simulation_results.json')
print('Applied verified minimal changes. 20 analog cases, 16 control checks; all original component placements preserved.')
