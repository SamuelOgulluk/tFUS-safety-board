"""Preserve supplier files and make explicit, namespaced LTspice copies."""
from pathlib import Path
import re,json,hashlib
p=Path('hardware/simulation/ltspice/models')
def tina_text(path):
 data=path.read_bytes();lines=[]
 for m in re.finditer(rb'\x00{5}([\x01-\xfe])',data):
  n=m.group(1)[0]-1;s=data[m.end():m.end()+n]
  if len(s)==n and all(32<=c<127 or c in [9,13,10] for c in s):lines.append(s.decode('ascii'))
 start=next(i for i,x in enumerate(lines) if x.lower().startswith('* source'))
 end=max(i for i,x in enumerate(lines) if x.lower().startswith('.ends'))
 return '\n'.join(lines[start:end+1])+'\n'
def namespace(text,prefix):
 names=set(re.findall(r'^\s*\.(?:SUBCKT|MODEL)\s+(\S+)',text,re.I|re.M))
 for name in sorted(names,key=len,reverse=True):
  text=re.sub(r'(?<![\w+.-])'+re.escape(name)+r'(?![\w+.-])',prefix+name,text,flags=re.I)
 return text
sources=[('OPA810','OPA810/opa810_a.lib',False),('OPAx192','OPA192/OPAx192.LIB',False),
         ('TLV3501','TLV3501_PSPICE/tlv3501.lib',False),('TLV9032','TLV903X/TLV9032.TSM',True)]
manifest=[]
for name,file,is_tina in sources:
 src=p/file;text=tina_text(src) if is_tina else src.read_text(encoding='cp1252')
 if is_tina:
  notice=(p/'TLV903X_PSPICE/tlv9032.lib').read_text(encoding='cp1252').split('.SUBCKT')[0]
  # Only the plain copyright/disclaimer preamble, never encrypted model data.
  notice='\n'.join(notice.splitlines()[:36])+'\n'
  text=notice+text
 assert '.SUBCKT' in text.upper()
 prefix=name+'_'
 text='* Derived for local simulation: subcircuit/model names prefixed only.\n* Original supplier file retained alongside.\n'+namespace(text,prefix)
 dst=p/(name+'_LT.lib');dst.write_text(text,encoding='cp1252')
 manifest.append(dict(source=file,derived=dst.name,change='prefix subcircuit/model identifiers; '+('extract plain-text macro records from TINA container' if is_tina else 'no electrical changes'),sha256=hashlib.sha256(dst.read_bytes()).hexdigest()))
 print(name,re.findall(r'^\s*\.SUBCKT\s+([^\r\n]+)',text,re.I|re.M)[:1])
(p/'adaptations.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
