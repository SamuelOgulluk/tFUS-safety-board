"""Generate a read-only calibration object; no automatic approval or clinical calibration."""
from pathlib import Path
import json,math,hashlib,argparse
REQ=['electrical_calibration','acoustic_calibration','pulse_response','worst_case_stop_latency','timebase_and_capture','rail_and_threshold_readback']
def generate(source,out):
 p=Path(source);c=json.loads(p.read_text(encoding='utf-8-sig'));qualified=c.get('qualified') is True
 if qualified and not all(c.get('qualification',{}).get(k) is True for k in REQ):raise ValueError('Qualified builds need all explicit bench/acoustic qualification records')
 if not c.get('calibration_id') or not isinstance(c['id'],int) or not 0<c['id']<2**32:raise ValueError('Missing profile identity')
 def val(x):
  if isinstance(x,list):return '{'+','.join(val(y) for y in x)+'}'
  if isinstance(x,bool):raise ValueError('Boolean in a numeric calibration field')
  if not isinstance(x,(int,float)) or not math.isfinite(x):raise ValueError('Non-finite calibration coefficient')
  return format(x,'.10g')+('f' if '.' in format(x,'.10g') or 'e' in format(x,'.10g') else '.0f')
 integer={'id','frequency_hz','response_guard_us','capture_edge_guard_us'}
 skip={'qualified','calibration_id','notes','qualification'}
 text='#include "safety_core.h"\n/* '+c['calibration_id']+'; qualified='+str(qualified)+' */\nconst fw_calibration fw_profile={\n'
 for k,v in c.items():
  if k in skip:continue
  text+=' .'+k+'='+((str(v)+'u') if k in integer else val(v))+',\n'
 text+=' .flags='+('FW_CAL_QUALIFIED' if qualified else 'FW_CAL_BENCH')+'\n};\n'
 Path(out).write_text(text,encoding='ascii')
 return {'source':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'qualified':qualified,'id':c['id'],'calibration_id':c['calibration_id']}
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('source');a.add_argument('output');n=a.parse_args();print(json.dumps(generate(n.source,n.output),indent=2))
