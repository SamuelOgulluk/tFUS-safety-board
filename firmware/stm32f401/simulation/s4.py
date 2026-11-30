from scen import *
import time, sys, random
def setup(fixed=True):
    r = Run(); s = r.s
    r.go(60); r.cmd('SESSION'); r.wait_ack('SESSION'); r.cmd('CLEAR'); r.wait_ack('CLEAR'); r.go(20, hb_ms=50)
    return r
def report(name, r, f0, fr0, tx0, n0, secs):
    s = r.s
    print(name, '| defauts:', r.faultlog[f0:], '| ring TX max', r.ring_max, '| boucle max %.0f us' % (max(d for d,_ in s.iter_log[n0:])/MHZ),
          '| TX %.0f o/s' % ((len(s.tx_bytes)-tx0)/secs), '| trames', dict(collections.Counter(hex(f[1]) for f in r.frames[fr0:])))
    sys.stdout.flush()
def run_case(name, kind, param, secs=1.2):
    r = setup(); s = r.s
    f0=len(r.faultlog); fr0=len(r.frames); tx0=len(s.tx_bytes); n0=len(s.iter_log); r.ring_max = 0
    t = r.t
    if kind == 'status':
        period = 1e6/param
        k = 0
        while k*period < secs*1e6:
            r.seq += 1
            s.host_send(host_frame(CMD['STATUS'], b'', r.seq, r.sid), at_us=t + k*period); k += 1
    elif kind == 'garbage':
        random.seed(1)
        s.host_send(bytes(random.randrange(256) for _ in range(int(11520*secs))), at_us=t)
    elif kind == 'badcmd':
        for k in range(int(secs*640)):
            r.seq += 1
            s.host_send(host_frame(99, b'', r.seq, r.sid), at_us=t)
    r.go(int(secs*1000), hb_ms=50 if kind != 'garbage' else None)
    report(name, r, f0, fr0, tx0, n0, secs)
if __name__ == '__main__':
    for arg in sys.argv[1:]:
        kind, p = arg.split(':'); run_case(arg, kind, float(p))
