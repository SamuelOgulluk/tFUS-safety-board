from pathlib import Path
import json,hashlib,zipfile,shutil
R=Path.cwd();F=R/'firmware/stm32f401';B=F/'build';O=R/'output/firmware_20261030';O.mkdir(exist_ok=True)
last=json.loads((B/'tests/test_results.json').read_text());py=json.loads((B/'tests/python_results.json').read_text());res=json.loads((B/'resource_summary.json').read_text());hw=json.loads((B/'hardware_audit.json').read_text());blocked=json.loads((B/'tests/native_latest_attempt.json').read_text())
assert last['exit_code']==0 and py['errors']==0 and py['failures']==0 and len(res)==3 and hw['schematics_and_PCB_unchanged']
core_names=['safety_core.c','wire.c','devices.c','app.c'];unchanged={n:(F/'src'/n).stat().st_mtime<=(B/'tests/test_results.json').stat().st_mtime for n in core_names};assert all(unchanged.values())
proof={'target':'NUCLEO-F401RE / STM32F401RE','firmware_implemented':True,'flashed':False,'physical_RF_test_performed':False,
 'arm_images':res,'hardware_interface':hw,
 'native_core_last_completed':last,'core_implementation_files_unchanged_since_completed_native_run':unchanged,
 'native_last_run_scope':'C core, SPI mocks and protocol/application in one process; 100000 fuzz bytes; not an on-MCU test',
 'native_additional_tests':blocked,'python_adapter_tests':py,
 'advanced_static_analyzer':{'completed':False,'reason':'Zig analyzer invocation returned FileNotFound; strict -Wall -Wextra -Werror ARM compilation succeeded'},
 'qualification':{'real_electrical_calibration':False,'real_acoustic_calibration':False,'on_target_timing':False,'default_production_image_accepts_synthetic_profile':False},
 'source_hashes':{str(p.relative_to(F)):hashlib.sha256(p.read_bytes()).hexdigest() for d in ['src','include','profiles'] for p in (F/d).rglob('*') if p.is_file()},
 'remaining_hardware_issues':hw['unresolved_hardware']}
(B/'verification.json').write_text(json.dumps(proof,indent=2,ensure_ascii=False),encoding='utf8');shutil.copy2(B/'verification.json',O/'verification.json')
# Update the open guide's software status without regenerating or changing the native schematics.
G=R/'output/guide_actuel/index.html';text=G.read_text(encoding='utf8')
banner='<aside id="firmware-status"><b>Firmware STM32 disponible, non flashé.</b> Acquisition continue, deux moyennes et contrôle des gammes sont implémentés. Le profil de production reste inhibé sans calibration qualifiée. <a href="../../firmware/stm32f401/README.md">Fonctionnement et images compilées</a> · <a href="../../docs/firmware_compatibilite_hardware_20261030.md">Compatibilité et points restant à qualifier</a>.</aside>'
if 'id="firmware-status"' not in text:text=text.replace('</header>',banner+'</header>',1)
text=text.replace('Les moyennes de puissance restent à développer dans le futur firmware ;','Le firmware des moyennes est disponible et reste à qualifier sur carte ;')
G.write_text(text,encoding='utf8')
p=R/'documentation/guide_carte_illustre.md';s=p.read_text(encoding='utf8');s=s.replace('Aucun firmware n’est développé.','Le [firmware STM32](../firmware/stm32f401/README.md) est maintenant développé et compilé, sans flash ni qualification physique.');p.write_text(s,encoding='utf8')
p=R/'documentation/architecture_stm32_average_20261030.md';s=p.read_text(encoding='utf8');note='> Mise à jour firmware : 290 composants, 36 boîtiers IC et deux gammes RF. Le [firmware F401RE](../firmware/stm32f401/README.md) est implémenté et compilé ; il reste à calibrer, flasher et qualifier sur banc. Les sections de retrait analogique ci-dessous conservent leur contexte historique.\n\n';p.write_text(s if s.startswith(note) else note+s,encoding='utf8')
# Source package: retain licenses and ARM artifacts, omit downloaded compiler, caches, native Windows test executables and objects.
include=[]
for p in F.rglob('*'):
 if not p.is_file() or '__pycache__' in p.parts:continue
 rel=p.relative_to(F)
 if rel.parts[0]=='build':
  if p.suffix.lower() not in ['.elf','.bin','.json']:continue
  if '.zig-cache' in rel.parts:continue
 include.append(p)
include += [R/'hardware/tools/setup_firmware_toolchain.py',R/'documentation/firmware_compatibilite_hardware_20261030.md',R/'firmware/README.md']
zip_path=O/'firmware_stm32f401_20261030.zip'
with zipfile.ZipFile(zip_path,'w',zipfile.ZIP_DEFLATED) as z:
 for p in include:z.write(p,p.relative_to(R))
(O/'package_manifest.json').write_text(json.dumps({'zip':zip_path.name,'sha256':hashlib.sha256(zip_path.read_bytes()).hexdigest(),'files':len(include),'size_bytes':zip_path.stat().st_size},indent=2))
print(json.dumps({'images':[{k:r[k] for k in ['variant','flash_bytes','ram_static_bytes']} for r in res],'python_tests':py,'native_additional_blocked':blocked['blocked'],'schematics_unchanged':True,'package_files':len(include),'package_size_bytes':zip_path.stat().st_size},indent=2))
