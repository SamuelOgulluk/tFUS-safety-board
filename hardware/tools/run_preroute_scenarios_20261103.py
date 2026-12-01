"""Scenario suite for the 20261103 safety-chain verification. Every number comes from an LTspice run (decks under
hardware/simulation/ltspice/chain_20261103/decks); nothing is hard-coded as a result.  Usage: py run_chain_scenarios_20261103.py <group> [...]
Each group writes hardware/simulation/ltspice/chain_20261103/results/<group>.json (list of records)."""
import sys, json, math, traceback, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sim_preroute_20261103 import *
import numpy as np

RES = CH / 'results'
RES.mkdir(exist_ok=True)
T_EV = 0.36               # standard event time (board armed, Out high, gate request high since ~0.31 s)
LAT_LIMIT = 1e-6          # budget from documentation/revue_dimensionnement_20261102.md: < 1 us logic path
THR_TOL_DB = 1.0          # criterion on actual vs nominal threshold


def vtrip_of(p_w, rng):
    g = G_LO if rng else G_HI
    return g * 0.1 * math.sqrt(p_w)


def std(name, **kw):
    sc = default_scen(name)
    for k, v in kw.items():
        sc[k] = v
    return sc


def run_it(sc, timeout=120):
    t0 = time.time()
    p, r = run_scen(sc, timeout=timeout)
    if not r['completed']:
        return None, r
    return Raw(p.with_suffix('.raw')), r


def sec(x, unit=1e9):
    return None if x is None else round(x * unit, 1)


def lat_block(R, t0, win=50e-6):
    """crossing times relative to t0 for the trip chain"""
    out = {}
    spec = [('OV_TRIP', 1.65, True), ('OV_TRIP_STR', 1.65, True), ('OV_OK', 1.65, False), ('FAULT_ANY', 1.65, True), ('CLEAR_N', 1.65, False),
            ('Blanking', 1.65, False), ('TXgateOut', 0.8, False), ('ARMED', 1.65, False), ('RF_EVENTS', 1.65, True), ('RF_PRESENT', 1.65, True)]
    for n, lv, rising in spec:
        x = R.cross(n, lv, t0 - 1e-9, t0 + win, rising=rising)
        out[n] = None if x is None else x - t0
    # SSR input (V5 - SSR_RETURN) falling below 3.5 V
    i0, i1 = np.searchsorted(R.t, t0 - 1e-9), np.searchsorted(R.t, t0 + win)
    ssr = R.v('V5')[i0:i1] - R.v('SSR_RETURN')[i0:i1]
    idx = np.nonzero(ssr < 3.5)[0]
    out['SSR_IN_OFF'] = None if len(idx) == 0 else float(R.t[i0 + idx[0]] - t0)
    # first comparator input crossing of the window
    cmp_ = R.v('RF_CMP')
    hi, lo = R.v('V_OV_HI'), R.v('V_OV_LO')
    m = (cmp_ > hi) | (cmp_ < lo)
    idx = np.nonzero(m[i0:i1])[0]
    out['CMP_CROSS'] = None if len(idx) == 0 else float(R.t[i0 + idx[0]] - t0)
    return out


def cmp2(R, t0, win=50e-6):
    cmp_ = R.v('RF2_CMP')
    hi, lo = R.v('V_OV2_HI'), R.v('V_OV2_LO')
    i0, i1 = np.searchsorted(R.t, t0 - 1e-9), np.searchsorted(R.t, t0 + win)
    m = (cmp_ > hi) | (cmp_ < lo)
    idx = np.nonzero(m[i0:i1])[0]
    return None if len(idx) == 0 else float(R.t[i0 + idx[0]] - t0)


def states(R, t):
    f = lambda n: round(R.at(n, t), 3)
    return dict(ARMED=f('ARMED'), GATE=f('TXgateOut'), SSR_IN=round(R.at('V5', t) - R.at('SSR_RETURN', t), 3), STOP_N=f('STOP_N'), CLEAR_N=f('CLEAR_N'),
                PWR5_OK=f('PWR5_OK'), WD_OK=f('WD_OK'), SHUTDOWN_N=f('TOMCO_SHUTDOWN_N'), OV_TRIP=f('OV_TRIP'), Blanking=f('Blanking'))


def rec(group, sid, title, stimulus, expected, measured, criterion, ok, deck, note='', status=None):
    r = dict(group=group, id=sid, title=title, stimulus=stimulus, expected=expected, measured=measured, criterion=criterion,
             status=status or ('PASS' if ok else 'FAIL'), deck=str(deck.relative_to(ROOT)) if hasattr(deck, 'relative_to') else str(deck), note=note)
    print(sid, r['status'], json.dumps(measured, default=str)[:300], flush=True)
    return r


def norun(group, sid, title, r, deck):
    return rec(group, sid, title, '', '', dict(error='LTspice run failed', log=r['log_tail'][-3:]), 'run completes', False, deck, status='NOT RUN')


def save(group, recs):
    (RES / f'{group}.json').write_text(json.dumps(recs, indent=1, default=str, ensure_ascii=False), encoding='utf8')


def rf_case(sid, port, f, rng, p_nom, p_test, dur, tds=1.0, tag=''):
    """RF burst of P_test watts (line power) on port, thresholds programmed for p_nom in the given range."""
    name = f'rf_{sid}'
    sc = std(name, tstop=T_EV + dur + 8e-6, TDS=tds, rng1=rng, rng2=rng, p1=p_nom, p2=p_nom)
    d = dict(f=f, v0=0.1 * math.sqrt(p_test), t0=T_EV, dur=dur)
    sc['rf1' if port == 1 else 'rf2'] = d
    return sc


def eval_burst(sc, port=1, tdur=None):
    R, r = run_it(sc)
    if R is None:
        return None, r, None
    d = sc['rf1' if port == 1 else 'rf2']
    t0 = d['t0']
    armed_pre = R.at('ARMED', t0 - 1e-6)
    gate_pre = R.at('TXgateOut', t0 - 1e-6)
    end = d['end']
    armed_post = R.at('ARMED', end + 5e-6)
    ov = R.extreme('OV_TRIP', t0, end + 2e-6)
    m = dict(armed_pre=round(armed_pre, 2), gate_pre=round(gate_pre, 2), armed_post=round(armed_post, 2), ov_trip_peak=round(ov, 2))
    m['tripped'] = bool(armed_pre > 2.5 and armed_post < 0.8)
    m['lat'] = lat_block(R, t0)
    return R, r, m


# -------------------------------------------------------------------------------------------------
def g_pwr():
    recs = []
    ack_time = 0.2825
    # A1 nominal power-up, SW2 never pressed
    sc = std('pwr_nosw2', sw2=[], tstop=0.40)
    R, r = run_it(sc)
    d = CH / 'decks/pwr_nosw2.net'
    if R is None:
        recs.append(norun('PWR', 'PWR-01', 'Power-up without SW2', r, d))
    else:
        i0 = np.searchsorted(R.t, 0.0)
        gmax = float(R.v('TXgateOut').max())
        amax = float(R.v('ARMED')[R.t > 0.01].max())
        aglitch = float(R.v('ARMED')[R.t <= 0.01].max())
        shut = float(R.v('TOMCO_SHUTDOWN_N').max())
        ssr = float((R.v('V5') - R.v('SSR_RETURN')).max())
        m = dict(GATE_max_V=round(gmax, 3), ARMED_max_V_after_10ms=round(amax, 3), ARMED_max_V_first_10ms_modelglitch=round(aglitch, 3), SHUTDOWN_N_max_V=round(shut, 3), SSR_input_max_V=round(ssr, 3), PWR5_OK_rise_ms=sec(R.cross('PWR5_OK', 1.65, 0, 0.4), 1e3), end=states(R, 0.399))
        rec_ok = gmax < 0.8 and amax < 0.8 and shut < 0.8
        recs.append(rec('PWR', 'PWR-01', 'Cold power-up: GATE stays low without SW2', '12 V ramp 5 ms, MCU boots 50 ms, DAC/CONFIG done, Out=1 and gate request=1 from 0.31 s, SW2 never pressed',
                        'ARMED, GATE and interlock contact stay low for 0.40 s', m, 'max(GATE)<0.8 V and SHUTDOWN_N<0.8 V over the whole run; max(ARMED)<0.8 V for t>10 ms (a 15 ns, 1.6 V glitch at the 1.6 V macro-enable instant is a model artifact, reported)', rec_ok, d))
    # A2 re-arm
    sc = std('pwr_rearm', tstop=0.40, sw2=[(0.26, 0.33)])
    R, r = run_it(sc)
    d = CH / 'decks/pwr_rearm.net'
    if R is None:
        recs.append(norun('PWR', 'PWR-02', 'Re-arm by SW2', r, d))
    else:
        ta = R.cross('ARMED', 1.65, 0.2, 0.4)
        ack_time = R.cross('HW_ACK', 1.65, 0.2, 0.4)
        tg = R.cross('TXgateOut', 2.0, 0.2, 0.4)
        gate_before = float(R.v('TXgateOut')[(R.t > 0.0) & (R.t < (ta or 0.4))].max()) if ta else None
        m = dict(ARMED_rise_ms=sec(ta, 1e3), GATE_rise_ms=sec(tg, 1e3), GATE_max_before_ARMED_V=None if gate_before is None else round(gate_before, 3), end=states(R, 0.399),
                 SSR_IN_on=round(R.at('V5', 0.399) - R.at('SSR_RETURN', 0.399), 2))
        ok = ta is not None and tg is not None and tg > ta and gate_before < 0.8 and m['end']['ARMED'] > 3 and m['end']['GATE'] > 3 and m['end']['SHUTDOWN_N'] > 3
        recs.append(rec('PWR', 'PWR-02', 'Re-arm by SW2 then GATE released', 'SW2 pressed 0.26-0.33 s (RC 22k/1uF), Out=1 at 0.31 s, gate request 1',
                        'ARMED rises after SW2 RC delay; GATE rises only after ARMED & Out; SSR on; interlock contact closes', m,
                        'GATE never high before ARMED; at 0.399 s ARMED, GATE and SHUTDOWN_N high', ok, d))
    # A3 SW2 held across PWR5_OK rising
    sc = std('pwr_sw2_early', sw2=[(0.10, 0.33)], tstop=0.31, out_on=None)
    R, r = run_it(sc)
    d = CH / 'decks/pwr_sw2_early.net'
    if R is None:
        recs.append(norun('PWR', 'PWR-03', 'SW2 held through power-up', r, d))
    else:
        m = dict(HW_ACK_rise_ms=sec(R.cross('HW_ACK', 1.65, 0, 0.31), 1e3), PWR5_OK_rise_ms=sec(R.cross('PWR5_OK', 1.65, 0, 0.31), 1e3), ARMED_max_V=round(float(R.v('ARMED')[R.t > 0.01].max()), 3), end=states(R, 0.3099))
        recs.append(rec('PWR', 'PWR-03', 'SW2 already held when faults clear: no arming', 'SW2 held 0.10-0.33 s: HW_ACK rises before PWR5_OK/CLEAR_N',
                        'no edge after CLEAR_N rises -> ARMED stays low', m, 'max(ARMED)<0.8 V', m['ARMED_max_V'] < 0.8, d))
    # A5 Out already high when SW2 pressed
    sc = std('pwr_out_early', out_on=0.24, sw2=[(0.26, 0.33)], tstop=0.38)
    R, r = run_it(sc)
    d = CH / 'decks/pwr_out_early.net'
    if R is None:
        recs.append(norun('PWR', 'PWR-04', 'Arming refused while Out=1', r, d))
    else:
        m = dict(ARMED_max_V=round(float(R.v('ARMED')[R.t > 0.01].max()), 3), HW_BUSY_at_ACK=round(R.at('HW_BUSY', 0.29), 2), end=states(R, 0.379))
        recs.append(rec('PWR', 'PWR-04', 'Arming refused while Out (permit) is high', 'Out=1 from 0.24 s, SW2 pressed 0.26 s', 'D input of latch low (HW_BUSY) -> no arming', m,
                        'max(ARMED)<0.8 V', m['ARMED_max_V'] < 0.8, d))
    # A6 RF present at the instant of the SW2 latch clock (HW_ACK rising edge)
    t_ack = ack_time
    sc = std('pwr_rf_present', out_on=None, sw2=[(0.26, 0.33)], tstop=t_ack + 150e-6)
    sc['rf1'] = dict(f=200e3, v0=0.1 * math.sqrt(0.02) / 1.0, t0=t_ack - 200e-6, dur=400e-6)
    R, r = run_it(sc)
    d = CH / 'decks/pwr_rf_present.net'
    if R is None:
        recs.append(norun('PWR', 'PWR-05', 'Arming refused with RF present', r, d))
    else:
        m = dict(HW_ACK_rise_ms=sec(R.cross('HW_ACK', 1.65, 0.2, t_ack + 140e-6), 1e3), RF_PRESENT_at_ack=round(R.at('RF_PRESENT', t_ack), 2), HW_MASTER_D_at_ack=round(R.at('HW_MASTER_D', t_ack), 2),
                 ARMED_after=round(R.at('ARMED', t_ack + 140e-6), 3))
        recs.append(rec('PWR', 'PWR-05', 'Arming refused while RF is present on J1', 'sensitive range 0.5 W limit; 0.02 W, 200 kHz burst covering the HW_ACK clock edge', 'RF_PRESENT high -> MASTER_D low -> no arm', m,
                        'ARMED<0.8 V after the clock edge and RF_PRESENT high at the edge', m['ARMED_after'] < 0.8 and m['RF_PRESENT_at_ack'] > 2, d))
    # A7 power cycle while armed
    sc = std('pwr_cycle', tstop=0.55, v12=[(0, 0), (5e-3, 12), (0.360, 12), (0.3601, 0), (0.40, 0), (0.4005, 12)])
    R, r = run_it(sc)
    d = CH / 'decks/pwr_cycle.net'
    if R is None:
        recs.append(norun('PWR', 'PWR-06', '12 V power cycle while armed', r, d))
    else:
        tf = R.cross('TXgateOut', 0.8, 0.36, 0.5, False)
        mask = R.t > 0.41
        m = dict(GATE_fall_after_loss_us=None if tf is None else round((tf - 0.36) * 1e6, 1), GATE_max_after_restore_V=round(float(R.v('TXgateOut')[mask].max()), 3),
                 ARMED_max_after_restore_V=round(float(R.v('ARMED')[mask].max()), 3), V5_at_GATE_fall=None if tf is None else round(R.at('V5', tf), 3))
        ok = tf is not None and m['GATE_max_after_restore_V'] < 0.8 and m['ARMED_max_after_restore_V'] < 0.8
        recs.append(rec('PWR', 'PWR-06', '12 V removed 40 ms then restored while armed: no spontaneous re-arm', 'V12 off at 0.36 s for 40 ms (Out and gate request stay high)', 'GATE falls as rails collapse; after restore ARMED and GATE stay low (no SW2)', m,
                        'GATE falls below 0.8 V; after restore (t>0.41 s, i.e. 10 ms after V12 returns, to skip the model enable glitch) max(GATE)<0.8 V and max(ARMED)<0.8 V', ok, d))
    save('pwr', recs)
    return recs


if __name__ == '__main__':
    for g in sys.argv[1:]:
        globals()['g_' + g]()
