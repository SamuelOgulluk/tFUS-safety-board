from scen import *
import time, zlib, sys
r = Run(bench=True); s = r.s
t0 = time.time()
r.go(40)
r.cmd('SESSION'); r.wait_ack('SESSION')
r.cmd('CLEAR'); r.wait_ack('CLEAR')
r.go(10, hb_ms=50)
r.poke_ready()
r.go(30, hb_ms=50)
print('etat apres poke :', r.faultlog[-1])
# --- configuration
n_it = len(s.iter_log); n_lat = len(s.adc_lat)
r.cmd('CONFIG', CONFIG_PAYLOAD); ok, ms = r.wait_ack('CONFIG', 500)
print('CONFIG ack =', ok, 'en %.1f ms' % (ms or -1))
worst = max(s.iter_log[n_it:], key=lambda x: x[0])
print('  iteration la plus longue pendant CONFIG : %.0f us %s' % (worst[0]/MHZ, sorted(worst[1])))
print('  latence bloc ADC max : %.0f us' % max(x for x,_ in s.adc_lat[n_lat:]))
print('  etats :', r.faultlog[-3:])
sys.stdout.flush()
r.go(120, hb_ms=50)     # PREPARING -> WAIT_ACK
r.cmd('PA_POWER', b'\x01'); print('PA_POWER', r.wait_ack('PA_POWER'))
r.go(2100, hb_ms=50)
s.pin('C', 3, 1)        # SW2 : arme
r.go(60, hb_ms=50)
print('etat :', r.faultlog[-1])
# --- tir : 100 ms, impulsions de 50 us a 1 kHz
digest = zlib.crc32(CONFIG_PAYLOAD) & U32
n_it = len(s.iter_log); n_lat = len(s.adc_lat); c0 = s.cycles; i0 = dict(s.isr_cycles); p0 = dict(s.prof)
r.cmd('START', struct.pack('<I', digest)); 
schedule_pulse_train(r, r.t + 5000, 90, 1000, 50)
ok, ms = r.wait_ack('START', 100); print('START ack =', ok, '(%.1f ms)' % (ms or -1))
r.go(220, hb_ms=50)
dt = s.cycles - c0
it = sorted(d/MHZ for d,_ in s.iter_log[n_it:])
print('pendant le tir : periode boucle moy %.1f max %.0f us ; latence ADC max %.0f us' % (sum(it)/len(it), it[-1], max(x for x,_ in s.adc_lat[n_lat:])))
print('ISR (%% CPU) : %s' % {k: round(100*(v-i0.get(k,0))/dt,2) for k,v in s.isr_cycles.items()})
print('etats :', r.faultlog[-6:])
print('crash', s.crash, 'wall %.0f s' % (time.time()-t0))
