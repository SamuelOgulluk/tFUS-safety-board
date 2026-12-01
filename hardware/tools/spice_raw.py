"""Minimal uncompressed LTspice real transient reader (UTF16 headers supported)."""
from pathlib import Path
import re,numpy as np
def read(path):
 b=Path(path).read_bytes();enc='utf-16le' if b[:2]==b'T\x00' else 'cp1252'
 mark='Binary:\n'.encode(enc);idx=b.find(mark)
 if idx<0:raise ValueError('No binary data')
 head=b[:idx].decode(enc);nv=int(re.search(r'No. Variables:\s*(\d+)',head)[1]);npnt=int(re.search(r'No. Points:\s*(\d+)',head)[1]);names=re.findall(r'^\s*\d+\s+(\S+)\s+\S+\s*$',head,re.M)
 off=idx+len(mark);double='double' in re.search(r'Flags:([^\n]+)',head)[1]
 dt=np.dtype([('time','<f8'),('data','<f8' if double else '<f4',(nv-1,))]);avail=(len(b)-off)//dt.itemsize;npnt=min(npnt,avail)
 a=np.frombuffer(b,dtype=dt,count=npnt,offset=off)
 d={'time':a['time']}
 d.update({n.lower():a['data'][:,i] for i,n in enumerate(names[1:])})
 return d
if __name__=='__main__':
 import sys
 d=read(sys.argv[1]);print('points',len(d['time']),'last time',d['time'][-1])
 for t in [0,.005,.01,.05,.1,.2,.3,.4,.5,.65]:
  ix=int(np.searchsorted(d['time'],t));ix=min(ix,len(d['time'])-1)
  print(float(d['time'][ix]),{k:round(float(d[k][ix]),5) for k in ['v(v5)','v(neg12)','v(hw_ref2v5)','v(vrms_j1_raw)','v(avg_j1_square)','v(avg_j1_power_buffer)','v(wd_ok)','v(hw_supply_ok)','v(pwr5_ok)'] if k in d})
