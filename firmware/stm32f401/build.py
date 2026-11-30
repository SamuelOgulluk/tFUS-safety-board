"""Reproducible C firmware and native tests. Compiler is pinned by setup_firmware_toolchain.py."""
from pathlib import Path
import os,sys,subprocess,json,argparse,hashlib,struct
R=Path(__file__).resolve().parent;ROOT=R.parents[1];ZIG=Path(os.environ.get('SAFETY_ZIG',str(ROOT/('firmware/.tools/zig/zig.exe' if os.name=='nt' else 'firmware/.tools/zig/zig'))))
sys.path.insert(0,str(R/'tools'));from calibration_profile import generate
os.environ['ZIG_GLOBAL_CACHE_DIR']=str(ROOT/'firmware/.tools/cache')
os.environ['ZIG_LOCAL_CACHE_DIR']=str(R/'build/.zig-cache')
def run(args):
 print('BUILD '+str(args[-1]),flush=True);subprocess.run([str(a) for a in args],cwd=R,env=os.environ,check=True)
def build(bench=False,uart=2,profile=None):
 B=R/'build'/(('bench' if bench else 'production')+('_uart1' if uart==1 else ''));B.mkdir(parents=True,exist_ok=True)
 meta=generate(profile or R/'profiles/bench_example.json',B/'profile.c')
 flags=['-target','thumb-freestanding-eabihf','-mcpu=cortex_m4+vfp4d16sp','-mfloat-abi=hard',
        '-std=c11','-O2','-g','-ffreestanding','-fno-builtin','-fno-math-errno','-fno-unwind-tables','-fno-asynchronous-unwind-tables',
        '-ffunction-sections','-fdata-sections','-fstack-usage','-Wall','-Wextra','-Werror','-Wno-misleading-indentation',
        '-Iinclude','-Ivendor',f'-DFW_ALLOW_BENCH={int(bench)}',f'-DFW_HOST_UART={uart}']
 objects=[]
 for src in [*map(lambda n:R/'src'/n,['safety_core.c','integrity.c','crc32.c','flow_monitor.c','wire.c','devices.c','app.c','board.c','main.c','runtime.c']),B/'profile.c',R/'vendor/startup_stm32f401xe.s']:
  obj=B/(src.stem+'.o');run([ZIG,'cc',*(flags[:5]+['-g'] if src.suffix=='.s' else flags),'-c',src,'-o',obj]);objects.append(obj)
 elf=B/'circuit_safety.elf';run([ZIG,'cc',*flags[:5],'-nostdlib',*objects,'-Wl,-T,stm32f401re.ld','-Wl,--gc-sections','-Wl,-e,Reset_Handler','-o',elf])
 run([ZIG,'objcopy','-O','binary',elf,B/'circuit_safety.bin'])
 meta.update(bench=bench,uart=uart,compiler='Zig 0.14.1 / clang 19.1.7',binary_size=(B/'circuit_safety.bin').stat().st_size,
             binary_sha256=hashlib.sha256((B/'circuit_safety.bin').read_bytes()).hexdigest())
 (B/'build.json').write_text(json.dumps(meta,indent=2));print(json.dumps(meta,indent=2));return B
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--bench',action='store_true');p.add_argument('--uart',type=int,choices=[1,2],default=2);p.add_argument('--profile');a=p.parse_args();build(a.bench,a.uart,a.profile)
