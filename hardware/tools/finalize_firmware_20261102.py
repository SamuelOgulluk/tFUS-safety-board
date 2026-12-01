"""Package the corrected firmware and record evidence without overstating validation."""
from pathlib import Path
import json,hashlib,zipfile,shutil
R=Path(__file__).resolve().parents[2];F=R/'firmware/stm32f401';B=F/'build';O=R/'output/firmware_20261102';O.mkdir(exist_ok=True)
def read(p):return json.loads(p.read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
old=read(R/'output/firmware_20261030/verification.json');hw=read(B/'hardware_audit.json');res=read(B/'resource_summary.json');py=read(B/'tests/python_results.json');native=read(B/'tests/native_latest_attempt.json')
assert hw['erc_issues']==0 and hw['only_three_power_symbols_added'] and hw['other_sheets_and_PCB_unchanged']
assert len(res)==3 and all(x['all_required_vectors_connected'] for x in res) and py['tests']==11 and py['failures']==py['errors']==0
core={name:sha(F/'src'/name)==old['source_hashes']['src'+chr(92)+name] for name in ['safety_core.c','wire.c','devices.c','app.c']};assert all(core.values())
for v in res:
 assert sha(B/v['variant']/'circuit_safety.bin')==v['sha256']
proof={'date':'2026-11-02','target':'NUCLEO-F401RE / STM32F401RE','flashed':False,'physical_RF_test_performed':False,
 'hardware_interface':hw,'arm_images':res,'python_adapter_tests':py,
 'historical_native_core_result':old['native_core_last_completed'],
 'core_implementation_SHA256_unchanged_since_historical_pass':core,
 'changed_target_files_not_executed_on_MCU':['src/board.c','src/main.c'],
 'native_latest_attempt':native,'pending_native_checks':['additional cross-shot C regression','seven Python/native C integration cases'],
 'target_fixes':['refresh timestamp after DMA block retrieval','preserve subsequent capture flags; check overcapture after CCR reads; resynchronize after capture fault','disable SPI before changing clock mode'],
 'qualification':{'real_electrical_calibration':False,'real_acoustic_calibration':False,'on_target_timing':False,'production_image_accepts_synthetic_profile':False},
 'source_hashes':{str(p.relative_to(F)):sha(p) for d in ['src','include','profiles','tools','tests','vendor'] for p in (F/d).rglob('*') if p.is_file() and '__pycache__' not in p.parts},
 'all_required_checks_passed':False,
 'limits':['Windows policy 4551 blocks new native test executables','target interrupt fixes are compiled but not exercised on STM32','bench timing, analog fault injection and calibration remain required']}
(B/'verification.json').write_text(json.dumps(proof,indent=2,ensure_ascii=False),encoding='utf8');shutil.copy2(B/'verification.json',O/'verification.json')
include=[]
for p in F.rglob('*'):
 if not p.is_file() or '__pycache__' in p.parts:continue
 rel=p.relative_to(F)
 if rel.parts[0]=='build':
  if p.suffix.lower() not in ['.elf','.bin','.json'] or '.zig-cache' in rel.parts:continue
 include.append(p)
include += [R/'hardware/tools/setup_firmware_toolchain.py',R/'hardware/tools/finalize_firmware_20261102.py',R/'documentation/firmware_compatibilite_hardware_20261102.md',R/'firmware/README.md',O/'netlist.xml',O/'erc.json']
zpath=O/'firmware_stm32f401_20261102.zip'
with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED) as z:
 for p in include:z.write(p,p.relative_to(R))
manifest={'zip':zpath.name,'sha256':sha(zpath),'files':len(include),'size_bytes':zpath.stat().st_size}
(O/'package_manifest.json').write_text(json.dumps(manifest,indent=2))
with zipfile.ZipFile(zpath) as z:
 assert z.testzip() is None
 assert not any(n.endswith(('.exe','.dll')) for n in z.namelist())
print(json.dumps({'erc_issues':hw['erc_issues'],'only_three_power_symbols_added':True,'core_unchanged':core,'images_compiled':len(res),'python_tests_passed':py['tests'],'native_tests_blocked':native['blocked'],'package':manifest},indent=2))
