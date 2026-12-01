from pathlib import Path
import urllib.request,json,zipfile,hashlib,shutil
R=Path.cwd();F=R/'firmware/stm32f401';F.mkdir(parents=True,exist_ok=True);T=R/'firmware/.tools';T.mkdir(exist_ok=True)
index=json.load(urllib.request.urlopen('https://ziglang.org/download/index.json',timeout=30));pkg=index['0.14.1']['x86_64-windows'];dest=T/'zig.zip'
if not (T/'zig/zig.exe').exists():
 urllib.request.urlretrieve(pkg['tarball'],dest)
 assert hashlib.sha256(dest.read_bytes()).hexdigest()==pkg['shasum']
 with zipfile.ZipFile(dest) as z:
  root=z.namelist()[0].split('/')[0];z.extractall(T)
 shutil.move(str(T/root),T/'zig')
print('Zig compiler ready',flush=True)
V=F/'vendor';V.mkdir(exist_ok=True);manifest=[]
repos={'st':'https://api.github.com/repos/STMicroelectronics/cmsis-device-f4/commits/master','arm':'https://api.github.com/repos/ARM-software/CMSIS_5/commits/5.9.0'}
shas={'st':'9192c7b9df75a142f2027ab266601fe061fc00b3','arm':'2b7495b8535bdcb306dac29b9ded4cfb679d7e5c'}
files=[('st','Include/stm32f401xe.h','stm32f401xe.h'),('st','Include/system_stm32f4xx.h','system_stm32f4xx.h'),('st','Source/Templates/gcc/startup_stm32f401xe.s','startup_stm32f401xe.s'),('st','LICENSE.md','LICENSE_ST.md')]
files += [('arm','CMSIS/Core/Include/'+n,n) for n in ['core_cm4.h','cmsis_version.h','cmsis_compiler.h','cmsis_gcc.h','cmsis_armclang.h','mpu_armv7.h']]
files += [('arm','LICENSE.txt','LICENSE_CMSIS.txt')]
for repo,path,out in files:
 base='STMicroelectronics/cmsis-device-f4' if repo=='st' else 'ARM-software/CMSIS_5';url=f'https://raw.githubusercontent.com/{base}/{shas[repo]}/{path}'
 try:data=urllib.request.urlopen(url,timeout=30).read()
 except Exception:
  if out=='LICENSE_ST.md':url=f'https://raw.githubusercontent.com/{base}/{shas[repo]}/LICENSE';data=urllib.request.urlopen(url,timeout=30).read()
  else:raise
 (V/out).write_bytes(data);manifest.append({'file':out,'url':url,'sha256':hashlib.sha256(data).hexdigest()})
(V/'manifest.json').write_text(json.dumps({'revisions':shas,'files':manifest,'compiler':pkg},indent=2))
B=R/'hardware/board_safety';(F/'schematic_hashes_before.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in B.glob('*.kicad*')},indent=2))
print('CMSIS and ST startup downloaded; sources pinned',shas)
