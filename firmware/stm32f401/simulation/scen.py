import os
os.environ['UC_IGNORE_REG_BREAK'] = '1'
import struct, statistics, collections
from fwemu import *

CMD = dict(STATUS=1, SESSION=2, CONFIG=3, START=4, STOP=5, HEARTBEAT=6, CLEAR=7, ESTOP=8, PA_POWER=9)


class Run:
    def __init__(self, cpi=1.0, bench=False, fixed=False):
        base = os.path.join(S, 'fwfix', 'stm32f401') if fixed else FW
        self.s = Sim(cpi=cpi, elf=os.path.join(base, 'build', 'bench' if bench else 'production', 'circuit_safety.elf'))
        self.seq = 100
        self.sid = 1
        self.rxparse = {'buf': bytearray(), 'pos': 0}
        self.frames = []        # (t_us, type, seq, payload)
        self.faultlog = []
        self.ring_max = 0
        self.last = (None, None)
        self.t = 0
        self.tx_seen = 0

    # --- pas de temps de 1 ms avec observation
    def go(self, dt_ms, hb_ms=None, label=None, observe=True):
        s = self.s
        end = self.t + dt_ms * 1000
        step = 1000
        nexthb = getattr(self, 'nexthb', 0)
        while self.t < end and s.crash is None:
            self.t += step
            if hb_ms and self.t >= nexthb:
                self.cmd('HEARTBEAT')
                nexthb = self.t + hb_ms * 1000
            s.run_until(self.t)
            if observe:
                self.observe()
        self.nexthb = nexthb
        return s.crash

    def observe(self):
        s = self.s
        try:
            st = s.hw_state()
        except KeyError:
            return
        key = (st['state'], st['faults'])
        if key != self.last:
            self.faultlog.append((self.t, STATES[st['state']], [n for i, n in enumerate(FAULTS) if st['faults'] >> i & 1]))
            self.last = key
        self.ring_max = max(self.ring_max, s.ring_fill())
        self.parse_tx()

    def parse_tx(self):
        s = self.s
        b = self.rxparse['buf']
        while self.tx_seen < len(s.tx_bytes):
            t, x = s.tx_bytes[self.tx_seen]
            self.tx_seen += 1
            b.append(x)
            # resynchronisation simple
            while b and b[0] != 0xA5:
                b.pop(0)
            if len(b) >= 6:
                n = b[4] | (b[5] << 8)
                if len(b) >= 18 + n:
                    fr = bytes(b[:18 + n])
                    del b[:18 + n]
                    self.frames.append((t, fr[3], struct.unpack_from('<I', fr, 6)[0], fr[14:14 + n]))

    def cmd(self, name, payload=b'', seq=None, sid=None):
        self.seq += 1
        fr = host_frame(CMD[name], payload, seq if seq is not None else self.seq, sid if sid is not None else self.sid)
        return self.s.host_send(fr, at_us=self.t)

    def wait_ack(self, cmd_name, tmax_ms=300):
        n0 = len(self.frames)
        t0 = self.t
        while self.t - t0 < tmax_ms * 1000 and self.s.crash is None:
            self.go(1)
            for fr in self.frames[n0:]:
                if fr[1] in (0x81, 0x82) and struct.unpack_from('<I', fr[3], 0)[0] == CMD[cmd_name]:
                    ok = fr[1] == 0x81
                    return ok, (self.t - t0) / 1000.0
        return None, None

    def poke_ready(self):
        """Simule 20 s de silence et d'historique vide sans les attendre : champs du coeur ecrits directement."""
        s = self.s
        o = s.offsets()
        b = s.sym['core']
        now = s.now_us
        s.wr32(b + o['history_ticks'], 10000)
        s.wr32(b + o['quiet_since_us'], (now - 20_000_000) & U32)
        s.uc.mem_write(b + o['history_uncertain'], b'\x00')
        s.uc.mem_write(b + o['quiet_tracking'], b'\x01')
        s.uc.mem_write(b + o['bins_uj'], bytes(4 * 10000))
        s.uc.mem_write(b + o['long_uj'], bytes(8))
        s.uc.mem_write(b + o['short_uj'], bytes(8))

    def summary(self, since_cycles=0):
        s = self.s
        it = [b - a for a, b in zip(s.iter_times, s.iter_times[1:]) if a >= since_cycles]
        if not it:
            return None
        us = [x / MHZ for x in it]
        us.sort()
        return dict(n=len(us), mean=sum(us) / len(us), p99=us[int(len(us) * 0.99)], max=us[-1])


CONFIG_PAYLOAD = struct.pack('<IIII' + 'f' * 7 + 'I', 1396789809, 517000, 100000, 100, 0.5, 0.5, 0.5, 0.05, 1.0, 5.0, 0.5, 100)


def schedule_pulse_train(run, t_start_us, n, period_us, width_us, p0=0.2, p1=0.01):
    """GATE_IN/GATE_OUT + detecteur RF + RF_PRESENT : n impulsions"""
    s = run.s
    for k in range(n):
        t0 = t_start_us + k * period_us
        def rise(t0=t0):
            now = s.now_us
            s.pulse = (now, now + width_us, p0, p1)
            s.pin('B', 8, 1)
            if s.odr['B'] & (1 << 5):
                s.pin('B', 9, 1)
            s.pin('C', 6, 1)
            s.regs[0x40000810] = (1 << 3) | (1 << 4)       # CC3IF | CC4IF
            s.regs[0x4000083C] = now & 0xFFFF
            s.regs[0x40000840] = now & 0xFFFF
            s.pend.add('TIM4')
        def fall(t0=t0):
            now = s.now_us
            s.pin('B', 8, 0); s.pin('B', 9, 0); s.pin('C', 6, 0)
            s.regs[0x40000810] = (1 << 3) | (1 << 4)
            s.regs[0x4000083C] = now & 0xFFFF
            s.regs[0x40000840] = now & 0xFFFF
            s.pend.add('TIM4')
        s.schedule(t0, rise)
        s.schedule(t0 + width_us, fall)
