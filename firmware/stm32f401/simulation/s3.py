from scen import *
import time, sys
def tr_flood(period_us, secs=1.5, fixed=True):
    r = Run(); s = r.s
    r.go(60); r.cmd('SESSION'); r.wait_ack('SESSION'); r.cmd('CLEAR'); r.wait_ack('CLEAR'); r.go(20, hb_ms=50)
    f0 = len(r.faultlog); fr0 = len(r.frames); tx0 = len(s.tx_bytes)
    s.tr_period = period_us; s.tr_next = s.cycles + 1000*MHZ; s.refresh_next()
    n0 = len(s.iter_log)
    r.go(int(secs*1000), hb_ms=50)
    faults = r.faultlog[f0:]
    rj = s.rd32(s.sym['tr_rejected']); dr = s.rd32(s.sym['tr_dropped'])
    types = collections.Counter(hex(f[1]) for f in r.frames[fr0:])
    status = [f for f in r.frames[fr0:] if f[1] == 0x80]
    return dict(period_ms=period_us/1000, tr_events=s.tr_log, faults=faults, ring_max=r.ring_max, tx_Bps=(len(s.tx_bytes)-tx0)/secs,
                tr_frames=types.get('0x83', 0), status_frames=len(status), tr_rejected=rj, tr_dropped=dr,
                loop_max_us=max(d for d,_ in s.iter_log[n0:])/MHZ)
if __name__ == '__main__':
    for p in [float(x) for x in sys.argv[1:]]:
        t0 = time.time()
        d = tr_flood(p*1000)
        print(d, 'wall %.0fs' % (time.time()-t0)); sys.stdout.flush()
