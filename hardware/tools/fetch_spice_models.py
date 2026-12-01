from pathlib import Path
import urllib.request,zipfile,io,json,hashlib,shutil
p=Path(__file__).resolve().parents[2]/'hardware/simulation/ltspice/models'
manifest=[]
for name,code in [('OPA810','SBOMB73'),('OPA192','SBOM860'),('TLV903X','SNOM723'),('TLV3501','SBOMBU6')]:
 url='https://www.ti.com/lit/zip/'+code
 data=urllib.request.urlopen(url,timeout=45).read();(p/(name+'.zip')).write_bytes(data)
 z=zipfile.ZipFile(io.BytesIO(data));dest=p/name;dest.mkdir(exist_ok=True)
 saved=[]
 for n in z.namelist():
  if not n.endswith('/') and Path(n).suffix.lower() in ['.lib','.cir','.mod','.txt','.tsm']:
   (dest/Path(n).name).write_bytes(z.read(n));saved.append(Path(n).name)
 manifest.append(dict(name=name,url=url,sha256=hashlib.sha256(data).hexdigest(),files=saved))
 print(name,len(data),saved)
local=Path.home()/'AppData/Local/LTspice/lib/sub'
for name in ['AD734.lib','LTC3261.sub','LTC6993-2.sub']:
 data=(local/name).read_bytes();(p/name).write_bytes(data)
 manifest.append(dict(name=name,source=str(local/name),sha256=hashlib.sha256(data).hexdigest(),kind='bundled manufacturer model'))
(p/'sources.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
