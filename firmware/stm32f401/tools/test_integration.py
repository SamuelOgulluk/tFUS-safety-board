"""End-to-end: actual C parser/application <-> Python GUI adapter over fake serial.
No MCU or analog hardware is emulated by this transport harness.
"""
from pathlib import Path
import sys,subprocess,threading,queue,json,time,unittest
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'tools'));sys.path.insert(0,str(R));import build
from safety_client import SafetyClient,Decoder,encode
B=R/'build/tests';build.generate(R/'profiles/bench_example.json',B/'profile.c')
EXE=B/'native_server.exe'
build.run([build.ZIG,'cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-Iinclude','tests/native_server.c','src/safety_core.c','src/integrity.c','src/crc32.c','src/wire.c','src/app.c',B/'profile.c','-o',EXE])
class NativeSerial:
 def __init__(self):
  self.proc=subprocess.Popen([str(EXE)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1);self.lock=threading.Lock();self.rx=queue.Queue();self.closed=False
 def command(self,line):
  with self.lock:
   self.proc.stdin.write(line+'\n');self.proc.stdin.flush()
   while True:
    line=self.proc.stdout.readline().strip()
    if line=='END':return
    if line.startswith('F '):self.rx.put(bytes.fromhex(line[2:]))
    elif not line:raise RuntimeError('Native server exited unexpectedly')
 def write(self,data):self.command('X '+data.hex());return len(data)
 def read(self,n):
  try:return self.rx.get(timeout=.02)
  except queue.Empty:return b''
 def step(self,n):self.command('T '+str(n))
 def ack(self):self.command('A')
 def close(self):
  if not self.closed:self.closed=True;self.proc.stdin.close();self.proc.wait(timeout=2);self.proc.stdout.close()
class Integration(unittest.TestCase):
 def setUp(self):self.serial=NativeSerial();self.client=SafetyClient('FAKE',allow_bench=True,serial_instance=self.serial)
 def tearDown(self):self.client.close()
 def config(self):return json.loads((R/'profiles/bench_shot_example.json').read_text())
 def ready(self):
  digest=self.client.configure(self.config());self.serial.step(40);self.assertEqual(self.client.status()['state'],3);self.serial.ack();self.assertEqual(self.client.status()['state'],4);return digest
 def test_roundtrip_ranges_manual_ack_and_stop(self):
  self.assertEqual(self.client.status()['state'],1);d=self.ready();self.client.start(d);self.assertEqual(self.client.status()['state'],5);self.client.stop();self.assertEqual(self.client.status()['state'],1)
 def test_tr_report_reaches_python(self):
  self.serial.command('R 3 123456 20000 1 0');time.sleep(.1);ev=self.client.tr_events()
  self.assertEqual(len(ev),1);self.assertEqual([ev[0][k] for k in ('index','mcu_time_us','interval_us','rejected','dropped')],[3,123456,20000,1,0]);self.assertEqual(self.client.tr_events(),[])
 def test_emergency_stop_latches_until_clear(self):
  d=self.ready();self.client.start(d);self.client.emergency_stop();s=self.client.status();self.assertEqual(s['state'],6);self.assertEqual(s['faults'],1<<17);self.assertFalse(s['configured'])
  with self.assertRaises(RuntimeError):self.client.configure(self.config())
  self.client.clear_fault();self.assertEqual(self.client.status()['state'],1)
 def test_host_timeout_stops(self):
  d=self.ready();self.client.start(d);self.serial.step(251);s=self.client.status();self.assertEqual(s['state'],6);self.assertTrue(s['faults']&(1<<4))
 def test_profile_requires_explicit_bench_opt_in(self):
  self.client.allow_bench=False
  with self.assertRaisesRegex(RuntimeError,'bench'):self.client.configure(self.config())
  self.assertFalse(self.client.status()['configured'])
 def test_crc_error_removes_permit(self):
  d=self.ready();self.client.start(d);bad=bytearray(encode(6,100,self.client.session));bad[-1]^=1;self.serial.write(bad);s=self.client.status();self.assertEqual(s['state'],6);self.assertTrue(s['faults']&(1<<5))
 def test_wrong_digest_does_not_start(self):
  d=self.ready()
  with self.assertRaises(RuntimeError):self.client.start(d^1)
  self.assertEqual(self.client.status()['state'],4)
 def test_shot_deadline_and_no_auto_restart(self):
  c=self.config();c['duration_us']=50;d=self.client.configure(c);self.serial.step(40);self.serial.ack();self.client.start(d);self.serial.step(1);s=self.client.status();self.assertEqual(s['state'],1);self.assertFalse(s['configured'])
 def test_serial_decoder_resync(self):
  d=Decoder();f=encode(1,1,1,b'abc');bad=bytearray(f);bad[-1]^=1;frames=d.feed(b'junk'+bad+f);self.assertEqual(len(frames),1);self.assertEqual(frames[0][3],b'abc');self.assertGreater(d.errors,0)
if __name__=='__main__':
 result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Integration));(B/'integration_results.json').write_text(json.dumps({'tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors)},indent=2));sys.exit(not result.wasSuccessful())
