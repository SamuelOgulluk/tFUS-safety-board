from scen import *
import time, sys
r = Run()
t0=time.time()
r.go(40)
r.cmd('SESSION'); r.wait_ack('SESSION')
r.cmd('CLEAR'); r.wait_ack('CLEAR')
r.go(20)
s=r.s
c0 = s.cycles; p0 = dict(s.prof); i0 = dict(s.isr_cycles); n_it=len(s.iter_log); n_lat=len(s.adc_lat); fr0=len(r.frames); tx0=len(s.tx_bytes)
r.go(3000, hb_ms=50)
dt = s.cycles - c0
print('SIM 3 s en %.0f s ; crash=%s ; etat %s' % (time.time()-t0, s.crash, r.faultlog[-1]))
it=[d/MHZ for d,_ in s.iter_log[n_it:]]; it.sort()
print('periode boucle principale : moy %.1f us  p99 %.1f  p99.9 %.1f  max %.1f' % (sum(it)/len(it), it[int(.99*len(it))], it[int(.999*len(it))], it[-1]))
lat=sorted(x for x,_ in s.adc_lat[n_lat:]); print('latence bloc ADC (budget 500 us, F_TIMING a 600) : moy %.0f max %.0f' % (sum(lat)/len(lat), lat[-1]))
print('iterations les plus longues :')
for d,c in sorted(s.iter_log[n_it:], key=lambda x:-x[0])[:6]: print('  %.0f us : %s' % (d/MHZ, sorted(c)))
per={}
for d,c in s.iter_log[n_it:]:
    for f in c: per[f]=max(per.get(f,0),d)
print('duree max de l iteration contenant :', {k: round(v/MHZ) for k,v in sorted(per.items(), key=lambda x:-x[1])})
print('CPU par fonction :')
for k,v in sorted(((k, s.prof[k]-p0.get(k,0)) for k in s.prof), key=lambda x:-x[1])[:12]: print('  %-26s %5.2f %%' % (k, 100*v/dt))
print('ISR (%% CPU): %s' % {k: round(100*(v-i0.get(k,0))/dt,2) for k,v in s.isr_cycles.items()})
fr=r.frames[fr0:]; print('trames : %s ; octets TX/s %.0f (liaison : 11520)' % (dict(collections.Counter(hex(f[1]) for f in fr)), (len(s.tx_bytes)-tx0)/3.0))
print('pile max %d o ; ring TX max %d/512 ; WDI : %d fronts, ecarts %s' % (0x20018000-s.min_sp, r.ring_max, len(s.wdi_edges), sorted(set(b-a for a,b in zip(s.wdi_edges[-200:], s.wdi_edges[-199:])))[:1]+sorted(set(b-a for a,b in zip(s.wdi_edges[-200:], s.wdi_edges[-199:])))[-1:]))
print('defauts :', r.faultlog)
