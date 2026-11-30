import unittest,sys,queue,threading,time,struct,json,zlib
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'tools'))
from safety_client import SafetyClient,Decoder,encode,CONFIG_FORMAT,CONFIG_FIELDS,config_from_gui,decode_status
class SerialModel:
 def __init__(self):self.q=queue.Queue();self.closed=False;self.sid=0;self.seq=0;self.state=1;self.digest=0;self.commands=[];self.fail_read=False;self.rx_config=None;self.usable=1
 def reply(self,kind,p):self.seq+=1;self.q.put(encode(kind,self.seq,self.sid,p))
 def status(self):
  p=struct.pack('<10I6f8H4I',1,self.state,0,1396789809,2,self.usable,1234,0,0,self.digest,0.,0.,0.,0.,2.,2.,*([0]*8),0,0,10000,int(self.state in [2,3,4,5]));self.reply(0x80,p)
 def write(self,f):
  assert f[:2]==b'\xa5\x5a' and zlib.crc32(f[2:-4])==struct.unpack('<I',f[-4:])[0]
  version,cmd,n,seq,sid=struct.unpack_from('<BBHII',f,2);assert version==1 and len(f)==18+n
  p=f[14:-4];self.commands.append((cmd,p));result=0
  if cmd==1:self.status();return len(f)
  if cmd==2:self.sid=sid
  elif cmd==3:self.rx_config=struct.unpack(CONFIG_FORMAT,p);self.digest=zlib.crc32(p);self.state=2
  elif cmd==4:
   if self.state==4 and struct.unpack('<I',p)[0]==self.digest:self.state=5
   else:result=1
  elif cmd==5:self.state=1
  elif cmd==7:self.state=1
  self.reply(0x82 if result else 0x81,struct.pack('<5I',cmd,result,self.digest,self.state,0));return len(f)
 def read(self,n):
  if self.fail_read:raise IOError('Injected disconnect')
  try:return self.q.get(timeout=.01)
  except queue.Empty:return b''
 def close(self):self.closed=True
class ClientTests(unittest.TestCase):
 def setUp(self):self.model=SerialModel();self.client=SafetyClient('FAKE',allow_bench=True,serial_instance=self.model)
 def tearDown(self):self.client.close()
 def config(self):return json.loads((R/'profiles/bench_shot_example.json').read_text())
 def test_no_autonomous_heartbeat(self):
  n=len(self.model.commands);time.sleep(.08);self.assertEqual(len(self.model.commands),n);self.client.renew();self.assertEqual(self.model.commands[-1][0],6);n=len(self.model.commands);time.sleep(.08);self.assertEqual(len(self.model.commands),n)
 def test_invalid_calibration_does_not_display_zero_power(self):
  self.model.usable=0;s=self.client.status();self.assertFalse(s["measurement_valid"]);self.assertEqual(s["rms_upper_w"],(None,None))
 def test_monitor_channel_order(self):
  payload=bytearray(96);struct.pack_into('<8H',payload,64,101,202,303,404,505,606,707,808)
  status=decode_status(payload)
  expected={'rms_j1':101,'rms_j2':202,'threshold_j1_hi':303,'threshold_j1_lo':404,'threshold_j2_hi':505,'threshold_j2_lo':606,'rail_5v_div2':707,'rail_3v3_div2':808}
  self.assertEqual(status['adc_monitor_counts'],expected);self.assertEqual(status['adc_monitor'],tuple(expected.values()))
 def test_pa_power_status_bits(self):
  payload=bytearray(96);struct.pack_into('<I',payload,28,128)
  st=decode_status(payload);self.assertTrue(st['pa_power_requested']);self.assertFalse(st['pa_power_ready'])
  struct.pack_into('<I',payload,28,128|256)
  st=decode_status(payload);self.assertTrue(st['pa_power_requested']);self.assertTrue(st['pa_power_ready'])
 def test_actual_gui_units(self):
  limits={'limits':{'mi':{'max':1.9},'isppa':{'max':190,'unit':'W/cm2'},'ispta':{'max':720,'unit':'mW/cm2'}}}
  c=config_from_gui({'f0_mhz':.517,'duration_s':1},limits,profile_id=1396789809,forward_peak_w=2,reflected_peak_w=2,short_average_w=2,long_average_w=.1)
  self.assertEqual(c['frequency_hz'],517000);self.assertAlmostEqual(c['ispta_max'],.72);self.assertEqual(c['isppa_max'],190)
 def test_configuration_exact_layout(self):
  c=self.config();d=self.client.configure(c);self.assertEqual(d,self.model.digest);self.assertEqual(len(struct.pack(CONFIG_FORMAT,*(c[k] for k in CONFIG_FIELDS))),48);self.assertEqual(self.model.rx_config[:4],tuple(c[k] for k in CONFIG_FIELDS[:4]));self.assertEqual(self.model.state,2)
 def test_requires_physical_ready(self):
  d=self.client.configure(self.config())
  with self.assertRaises(RuntimeError):self.client.start(d)
  self.model.state=4;self.client.start(d);self.assertEqual(self.model.state,5);self.client.stop();self.assertEqual(self.model.state,1)
 def test_bench_opt_in(self):
  self.client.allow_bench=False
  with self.assertRaisesRegex(RuntimeError,'bench'):self.client.configure(self.config())
  self.assertFalse(any(cmd==3 for cmd,p in self.model.commands))
 def test_profile_identity(self):
  c=self.config();c['profile_id']=1
  with self.assertRaises(ValueError):self.client.configure(c)
 def test_reader_failure_stops_renewal(self):
  self.model.fail_read=True;time.sleep(.04)
  with self.assertRaises(IOError):self.client.renew()
 def test_close_sends_stop(self):
  self.client.close();self.assertEqual(self.model.commands[-1][0],5);self.assertTrue(self.model.closed)
 def test_decoder_noise_crc_and_fragmentation(self):
  d=Decoder();f=encode(1,42,123,b'123456789');bad=bytearray(f);bad[-1]^=1
  self.assertEqual(d.feed(b'noise'+bad+f[:7]),[]);v=d.feed(f[7:]);self.assertEqual(v,[(1,42,123,b'123456789')]);self.assertGreater(d.errors,0);self.assertEqual(zlib.crc32(b'123456789'),0xcbf43926)
if __name__=='__main__':
 result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ClientTests));(R/'build/tests/python_results.json').write_text(json.dumps({'tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'scope':'Python adapter with independent serial model; does not execute blocked native C server'},indent=2));sys.exit(not result.wasSuccessful())
