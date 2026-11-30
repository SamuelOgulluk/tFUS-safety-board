"""Binary protocol and PC adapter. Call renew() from the actual GUI supervision loop.
The receive thread never sends heartbeats; a stalled UI must lose its lease.
"""
from __future__ import annotations
import collections,json,secrets,struct,threading,time,zlib
SYNC=b'\xa5\x5a';VERSION=1;MAX_PAYLOAD=128
STATUS,SESSION,CONFIG,START,STOP,HEARTBEAT,CLEAR,ESTOP,PA_POWER=range(1,10)
MSG_STATUS,ACK,ERROR,MSG_TR,MSG_RAILS,MSG_DETECT,MSG_CONDITIONS=0x80,0x81,0x82,0x83,0x84,0x85,0x86
CONDITION_NAMES=('pwr5_ok','hw_supply_ok','wd_ok','gain_j1_ok','gain_j2_ok','trx_cut_ok','ov_ok','config_ok','clear_n','armed')
TR_FIELDS=('index','mcu_time_us','interval_us','rejected','dropped')
CONFIG_FIELDS=('profile_id','frequency_hz','duration_us','short_window_ms','forward_peak_w','reflected_peak_w','short_average_w','long_average_w','mi_max','isppa_max','ispta_max','host_timeout_ms')
CONFIG_FORMAT='<IIII7fI'
ADC_MONITOR_CHANNELS=('rms_j1','rms_j2','threshold_j1_hi','threshold_j1_lo','threshold_j2_hi','threshold_j2_lo','rail_5v_div2','rail_3v3_div2')
def encode(kind:int,seq:int,session:int,payload:bytes=b'')->bytes:
 if len(payload)>MAX_PAYLOAD:raise ValueError('Payload too large')
 body=struct.pack('<BBHII',VERSION,kind,len(payload),seq&0xffffffff,session&0xffffffff)+payload
 return SYNC+body+struct.pack('<I',zlib.crc32(body))
class Decoder:
 def __init__(self):self.buffer=bytearray();self.errors=0
 def feed(self,data:bytes):
  self.buffer.extend(data);frames=[]
  while True:
   i=self.buffer.find(SYNC)
   if i<0:
    self.buffer[:]=self.buffer[-1:] if self.buffer[-1:]==b'\xa5' else b'';break
   if i:del self.buffer[:i]
   if len(self.buffer)<14:break
   version,kind,n,seq,sid=struct.unpack_from('<BBHII',self.buffer,2)
   if version!=1 or n>MAX_PAYLOAD:self.errors+=1;del self.buffer[:1];continue
   end=18+n
   if len(self.buffer)<end:break
   body=bytes(self.buffer[2:14+n]);crc=struct.unpack_from('<I',self.buffer,14+n)[0]
   if zlib.crc32(body)!=crc:self.errors+=1;del self.buffer[:1];continue
   frames.append((kind,seq,sid,bytes(self.buffer[14:14+n])));del self.buffer[:end]
  return frames

def decode_status(p:bytes):
 if len(p)!=96:raise ValueError('Unexpected status size')
 words=struct.unpack_from('<10I',p);floats=struct.unpack_from('<6f',p,40);raw=struct.unpack_from('<8H',p,64);tail=struct.unpack_from('<4I',p,80)
 return dict(zip(('version','state','faults','profile_id','profile_flags','profile_usable','time_us','inputs','ranges','config_digest'),words),
             measurement_valid=bool(words[5]),pa_power_requested=bool(words[7]&128),pa_power_ready=bool(words[7]&256),rms_upper_w=floats[:2] if words[5] else (None,None),mean_upper_w=floats[2:4] if words[5] else (None,None),peak_limits_w=floats[4:6],adc_monitor=raw,adc_monitor_counts=dict(zip(ADC_MONITOR_CHANNELS,raw)),
             adc_age_us=tail[0],monitor_age_us=tail[1],history_ms=tail[2],configured=bool(tail[3]))
def config_from_gui(protocol:dict,limits:dict,*,profile_id:int,forward_peak_w:float,reflected_peak_w:float,
                    short_average_w:float,long_average_w:float,short_window_ms:int=100):
 """Adapter for GUI_tfus/python/safety.py units. Electrical bounds require actual calibration.
 Does not turn diagnostic-water limits into validated transcranial limits.
 """
 spec=limits['limits'];unit=spec['ispta']['unit'].replace('²','2')
 if spec['isppa']['unit'].replace('²','2')!='W/cm2':raise ValueError('Unsupported ISPPA unit')
 if unit=='mW/cm2':ispta=float(spec['ispta']['max'])/1000.0
 elif unit=='W/cm2':ispta=float(spec['ispta']['max'])
 else:raise ValueError('Unsupported ISPTA unit')
 return dict(profile_id=profile_id,frequency_hz=round(float(protocol['f0_mhz'])*1e6),
             duration_us=round(float(protocol['duration_s'])*1e6),short_window_ms=short_window_ms,
             forward_peak_w=forward_peak_w,reflected_peak_w=reflected_peak_w,
             short_average_w=short_average_w,long_average_w=long_average_w,
             mi_max=float(spec['mi']['max']),isppa_max=float(spec['isppa']['max']),ispta_max=ispta,host_timeout_ms=250)

class SafetyClient:
 def __init__(self,port:str,*,allow_bench:bool=False,serial_instance=None):
  if serial_instance is None:
   import serial
   serial_instance=serial.Serial(port,115200,timeout=.02,write_timeout=.1)
  self.serial=serial_instance;self.allow_bench=allow_bench;self.session=secrets.randbits(32) or 1;self.sequence=0
  self._send_lock=threading.Lock();self._request_lock=threading.Lock();self._cv=threading.Condition();self._replies=collections.deque(maxlen=64)
  self._tr=collections.deque(maxlen=256);self.latest=None;self.rails=None;self.detect=None;self.conditions=None;self.status_at=0.;self.error=None;self._last_renew=0.;self._closing=False
  self._reader=threading.Thread(target=self._receive,name='safety-serial-reader',daemon=True);self._reader.start()
  self.request(SESSION)
 def _send(self,kind,payload=b''):
  with self._send_lock:
   self.sequence=(self.sequence+1)&0xffffffff
   frame=encode(kind,self.sequence,self.session,payload)
   if self.serial.write(frame)!=len(frame):raise IOError('Partial serial write')
 def _receive(self):
  decoder=Decoder()
  try:
   while not self._closing:
    data=self.serial.read(256)
    for kind,seq,sid,p in decoder.feed(data):
     if sid!=self.session:continue
     with self._cv:
      if kind==MSG_STATUS:self.latest=decode_status(p);self.status_at=time.monotonic()
      elif kind==MSG_TR and len(p)==20:
       self._tr.append(dict(zip(TR_FIELDS,struct.unpack('<5I',p)),pc_time=time.monotonic()))
      elif kind==MSG_RAILS and len(p)==28:
       v=struct.unpack('<7I',p[:28]);self.rails=dict(bad_mask=v[0],nucleo_vdda_mv=v[1],v12_mv=v[2],v6v5_mv=v[3],v5_mv=v[4],v3v3_mv=v[5],age_us=v[6],pc_time=time.monotonic())
      elif kind==MSG_DETECT and len(p)==12:
       v=struct.unpack('<IiI',p);self.detect=dict(v_det_hi_mv=v[0],half_window_mv=v[1],age_us=v[2],pc_time=time.monotonic())
      elif kind==MSG_CONDITIONS and len(p)==12:
       m,ch,age=struct.unpack('<3I',p);self.conditions=dict(ok_mask=m,changes=ch,age_us=age,ok={n:bool(m>>i&1) for i,n in enumerate(CONDITION_NAMES)},failed=[n for i,n in enumerate(CONDITION_NAMES[:8]) if not m>>i&1],pc_time=time.monotonic())
      elif kind in (ACK,ERROR) and len(p)==20:
       command,result,digest,state,faults=struct.unpack('<5I',p)
       if command!=HEARTBEAT:self._replies.append((command,result,digest,state,faults))
      self._cv.notify_all()
  except Exception as exc:
   if not self._closing:self.error=exc
 def tr_events(self):
  """Return and clear the MRI TR trigger reports (monitoring only; the board never gates RF on them).
  Each item: index (1-based since boot), mcu_time_us (board clock), interval_us (since the previous TR, 0 for the first),
  rejected and dropped (cumulative edge counters), pc_time (time.monotonic() when received)."""
  with self._cv:
   events=list(self._tr);self._tr.clear()
  return events
 def renew(self):
  """Call >=20 Hz in the supervising GUI/task; never from an independent timer that outlives it."""
  if self.error:raise IOError('Serial reader failed') from self.error
  t=time.monotonic()
  if t-self._last_renew>=.045:self._send(HEARTBEAT);self._last_renew=t
 def request(self,command,payload=b'',timeout=.2):
  with self._request_lock:
   self._send(command,payload);end=time.monotonic()+timeout
   with self._cv:
    while time.monotonic()<end:
     for item in tuple(self._replies):
      if item[0]==command:
       self._replies.remove(item)
       if item[1]:raise RuntimeError(f'Command {command} rejected; state={item[3]}, faults=0x{item[4]:x}')
       return item
     if self.error:raise IOError('Serial link failed') from self.error
     self._cv.wait(min(.02,max(0.,end-time.monotonic())))
   raise TimeoutError(f'No reply to command {command}; no automatic retry')
 def status(self,timeout=.2):
  before=time.monotonic();self._send(STATUS)
  with self._cv:
   end=before+timeout
   while self.status_at<before and time.monotonic()<end:self._cv.wait(.02)
   if self.status_at<before:raise TimeoutError('No fresh board status')
   return dict(self.latest)
 def configure(self,config:dict):
  self.renew();s=self.status()
  if not s['profile_usable']:raise RuntimeError('Firmware profile does not permit operation')
  if not(s['profile_flags']&1) and not self.allow_bench:raise RuntimeError('Synthetic bench profile: explicit allow_bench required')
  if config['profile_id']!=s['profile_id']:raise ValueError('Wrong calibration profile')
  p=struct.pack(CONFIG_FORMAT,*(config[k] for k in CONFIG_FIELDS));return self.request(CONFIG,p)[2]
 def start(self,digest:int):self.renew();return self.request(START,struct.pack('<I',digest))
 def stop(self):return self.request(STOP)
 def emergency_stop(self):
  """Latched stop (fault STOP): outputs off at once, configuration refused until clear_fault()."""
  return self.request(ESTOP)
 def clear_fault(self):return self.request(CLEAR)
 def pa_power(self,on:bool):
  """Close (True) or open (False) the mains contactor of the RF amplifier through PA_PWR_REQ (PC10).
  Procedure: power down = RF off (stop), then unblank/disable/shutdown, then power off (pa_power(False)), then AC off;
  power up is the reverse. Opening is always accepted; closing is refused in fault, while firing, or without the output.
  START (unblank) is refused until the contactor has been closed for 2 s (FW_PA_SETTLE_US): see status 'pa_power_ready'."""
  return self.request(PA_POWER,b'\x01' if on else b'\x00')
 def close(self):
  if self._closing:return
  try:self._send(STOP)
  except Exception:pass
  self._closing=True;self._reader.join(timeout=.5);self.serial.close()
 def __enter__(self):return self
 def __exit__(self,*exc):self.close()

def main():
 import argparse
 p=argparse.ArgumentParser(description='STM32 safety adapter: monitor by default; never starts without --start and physical ACK.')
 p.add_argument('--port',required=True);p.add_argument('--config');p.add_argument('--bench',action='store_true');p.add_argument('--start',action='store_true');p.add_argument('--seconds',type=float,default=30)
 a=p.parse_args()
 if a.start and not a.config:p.error('--start requires --config')
 with SafetyClient(a.port,allow_bench=a.bench) as client:
  end=time.monotonic()+a.seconds;digest=None;started=False;next_print=0
  while time.monotonic()<end:
   client.renew();s=client.status()
   if s['faults']:raise RuntimeError(f"Board fault 0x{s['faults']:x}; stopped")
   if a.config and digest is None and s['state']==1:digest=client.configure(json.load(open(a.config,encoding='utf-8-sig')))
   if a.start and digest is not None and s['state']==4 and not started:client.start(digest);started=True
   if started and s['state']==1:break
   if time.monotonic()>=next_print:print(json.dumps(s),flush=True);next_print=time.monotonic()+.2
   time.sleep(.02)
if __name__=='__main__':main()
