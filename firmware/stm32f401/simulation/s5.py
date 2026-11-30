from scen import *
import sys
fixed = sys.argv[1] == 'fixed'
res = []
for k in range(10):
    r = Run(bench=True, fixed=fixed); s = r.s
    r.go(40); r.cmd('SESSION'); r.wait_ack('SESSION'); r.go(10, hb_ms=50); r.poke_ready(); r.go(30, hb_ms=50)
    off = k * 50
    r.t += off; s.run_until(r.t)
    f0 = len(r.faultlog)
    r.cmd('CONFIG', CONFIG_PAYLOAD); ok, ms = r.wait_ack('CONFIG', 300)
    r.go(150, hb_ms=50)
    res.append((off, ok, [x[2] for x in r.faultlog[f0:] if x[2]]))
    print(off, ok, r.faultlog[f0:]); sys.stdout.flush()
print('echecs :', sum(1 for _, ok, f in res if f or not ok), '/', len(res))
