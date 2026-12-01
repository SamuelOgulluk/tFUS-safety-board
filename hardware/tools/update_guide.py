"""Regenerate the current illustrated guide; never edit native KiCad or firmware files."""
from pathlib import Path
import os,sys,subprocess,hashlib,json,shutil
R=Path(__file__).resolve().parents[2];O=R/'output/guide_actuel';O.mkdir(parents=True,exist_ok=True)
cli=os.environ.get('KICAD_CLI') or shutil.which('kicad-cli') or 'C:/Program Files/KiCad/10.0/bin/kicad-cli.exe'
inputs=[p for p in (R/'hardware/board_safety').iterdir() if p.is_file() and p.suffix in ['.kicad_sch','.kicad_pcb','.kicad_sym','.kicad_pro']]
before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
for args in [['sch','export','netlist','--format','kicadxml','-o',str(O/'netlist.xml')],['sch','erc','--format','json','--units','mm','--exit-code-violations','-o',str(O/'erc.json')],['sch','export','pdf','-o',str(O/'schemas_compacts.pdf')]]:
 p=subprocess.run([cli,*args,str(R/'hardware/board_safety/board_safety.kicad_sch')],cwd=R,capture_output=True,text=True)
 print(p.stdout);print(p.stderr);p.check_returncode()
 subprocess_note=p.stdout+p.stderr
 if 'netlist' in args:(O/'export_log.txt').write_text(subprocess_note,encoding='utf8')
for script in ['build_illustrated_guide.py','verify_guide.py']:subprocess.run([sys.executable,str(R/'hardware/tools'/script)],cwd=R,check=True)
assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in before.items()),'Native sources changed during generation; rebuild before publishing'
print('Guide actualise : '+str(O/'index.html'))
