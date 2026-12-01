"""Second half of the scenario suite (see run_chain_scenarios_20261103.py)."""
import sys, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_preroute_scenarios_20261103 import *

NOM = dict(sens=(1, 0.5), high=(0, 50.0))   # range -> (REQ level, nominal threshold W)


def clean(name, keep_raw=False):
    for ext in ('.raw', '.op.raw', '.log', '.db'):
        f = CH / 'decks' / (name + ext)
        if f.exists() and not (keep_raw and ext == '.raw'):
            try:
                f.unlink()
            except OSError:
                pass
    f = CH / 'decks' / f'{name}_rf1.pwl'
    if f.exists():
        f.unlink()
    f = CH / 'decks' / f'{name}_rf2.pwl'
    if f.exists():
        f.unlink()


def burst_trip(name, port, f, rng, p_nom, p_test, dur=10e-6, tds=1.0, forces=None, keep=False, **kw):
    sc = rf_case(name, port, f, rng, p_nom, p_test, dur, tds)
    sc['name'] = name
    if forces:
        sc['forces'] = forces
    for k, v in kw.items():
        sc[k] = v
    R, r, m = eval_burst(sc, port)
    if not keep:
        clean(name)
    return sc, R, r, m


# -------------------------------------------------------------------------------------------------
def g_thr():
    recs = []
    for port in (1, 2):
        for rngname in ('sens', 'high'):
            rng, pn = NOM[rngname]
            for f in (200e3, 517e3, 2e6):
                tag = f'p{port}_{rngname}_{int(f/1e3)}k'
                lo, hi = 0.5 * pn, 1.3 * pn
                trace = []
                ok_bracket = True

                def tr(p, i):
                    sc, R, r, m = burst_trip(f'thr_{tag}_{i}', port, f, rng, pn, p, dur=10e-6)
                    if m is None:
                        raise RuntimeError('run failed ' + str(r['log_tail'][-2:]))
                    if m['armed_pre'] < 2.5:
                        raise RuntimeError('board not armed before burst')
                    trace.append((round(p, 5), m['tripped'], m['armed_pre']))
                    return m['tripped'] and True, m

                try:
                    i = 0
                    t_lo, m_lo = tr(lo, i); i += 1
                    k = 0
                    while t_lo and k < 3:
                        hi = lo; lo *= 0.6; t_lo, m_lo = tr(lo, i); i += 1; k += 1
                    t_hi, m_hi = tr(hi, i); i += 1
                    k = 0
                    while (not t_hi) and k < 3:
                        lo = hi; hi *= 1.5; t_hi, m_hi = tr(hi, i); i += 1; k += 1
                    if t_lo or not t_hi:
                        ok_bracket = False
                    while ok_bracket and hi / lo > 1.02:
                        mid = math.sqrt(lo * hi)
                        t, m = tr(mid, i); i += 1
                        if t:
                            hi = mid
                        else:
                            lo = mid
                    db = 10 * math.log10(hi / pn)
                    meas = dict(f_Hz=f, port=port, range=rngname, nominal_W=pn, trip_W=round(hi, 4), no_trip_W=round(lo, 4), ratio_to_nominal=round(hi / pn, 4), dB_vs_nominal=round(db, 3), runs=len(trace), trace=trace, bracket_ok=ok_bracket)
                    recs.append(rec('THR', f'THR-{tag}', f'Actual trip threshold J{port} {rngname} range {f/1e3:g} kHz', f'bursts 10 us, line power swept (bisect to 2 %), thresholds programmed for {pn} W via DAC codes',
                                    f'trip near the nominal {pn} W (within +-{THR_TOL_DB} dB)', meas, f'bracket found and |dB|<={THR_TOL_DB}', ok_bracket and abs(db) <= THR_TOL_DB, CH / f'decks/thr_{tag}_0.net'))
                except Exception as e:
                    recs.append(rec('THR', f'THR-{tag}', f'Actual trip threshold J{port} {rngname} {f/1e3:g} kHz', '', '', dict(error=str(e), trace=trace), 'run completes', False, CH / 'decks', status='NOT RUN'))
                save('thr', recs)
    return recs


def g_lat():
    recs = []
    for rngname in ('sens', 'high'):
        rng, pn = NOM[rngname]
        for f in (200e3, 517e3, 2e6):
            for dur in (2e-6, 10e-6, 50e-6):
                for port in ((1,) if dur != 10e-6 else (1, 2)):
                    d = max(dur, 1.0 / f)
                    name = f'lat_p{port}_{rngname}_{int(f/1e3)}k_{int(dur*1e6)}us'
                    sc, R, r, m = burst_trip(name, port, f, rng, pn, 2 * pn, dur=d, keep=True)
                    deck = CH / f'decks/{name}.net'
                    if m is None:
                        recs.append(norun('LAT', 'LAT-' + name, name, r, deck)); continue
                    lt = m['lat']
                    t0 = sc['rf1' if port == 1 else 'rf2']['t0']
                    cc = lt['CMP_CROSS'] if port == 1 else cmp2(R, t0)
                    g = lt['TXgateOut']
                    meas = dict(f_Hz=f, burst_us=round(d * 1e6, 2), port=port, range=rngname, drive_W=2 * pn, tripped=m['tripped'],
                                from_burst_start_ns=dict(cmp_cross=sec(cc), OV_TRIP=sec(lt['OV_TRIP']), CLEAR_N=sec(lt['CLEAR_N']), ARMED_low=sec(lt['ARMED']), GATE_low=sec(g), SSR_input_off=sec(lt['SSR_IN_OFF'])),
                                chain_from_cmp_cross_ns=dict(GATE_low=None if (g is None or cc is None) else sec(g - cc), ARMED_low=None if (lt['ARMED'] is None or cc is None) else sec(lt['ARMED'] - cc),
                                                             SSR_input_off=None if (lt['SSR_IN_OFF'] is None or cc is None) else sec(lt['SSR_IN_OFF'] - cc)), end=states(R, d + t0 + 7e-6))
                    ok = m['tripped'] and g is not None and cc is not None and (g - cc) <= LAT_LIMIT and lt['SSR_IN_OFF'] is not None and lt['ARMED'] is not None
                    recs.append(rec('LAT', 'LAT-' + name, f'Trip latency J{port} {rngname} range {f/1e3:g} kHz burst {d*1e6:g} us at 2x nominal limit', f'burst {d*1e6:g} us at {2*pn} W (programmed limit {pn} W)',
                                    'GATE low, SSR input off, ARMED low; chain latency (comparator crossing -> GATE low) <= 1 us', meas, 'tripped and GATE_low - cmp_cross <= 1 us', ok, deck))
                    clean(name)
                save('lat', recs)
    # no-trip just below nominal limit
    for rngname in ('sens', 'high'):
        rng, pn = NOM[rngname]
        for f, port in ((200e3, 1), (517e3, 1), (2e6, 1), (517e3, 2)):
            name = f'lat_below_p{port}_{rngname}_{int(f/1e3)}k'
            sc, R, r, m = burst_trip(name, port, f, rng, pn, 0.7 * pn, dur=50e-6, keep=False)
            if m is None:
                recs.append(norun('LAT', 'LAT-' + name, name, r, CH / f'decks/{name}.net')); continue
            recs.append(rec('LAT', 'LAT-' + name, f'No trip at 0.7x nominal limit J{port} {rngname} {f/1e3:g} kHz', f'50 us burst at {0.7*pn} W (limit {pn} W)', 'board stays armed, GATE high', m,
                            'ARMED stays >2.5 V and GATE >3 V 5 us after the burst', m['armed_post'] > 2.5, CH / f'decks/{name}.net'))
            save('lat', recs)
    # worst-case digital delay corner
    for rngname in ('sens', 'high'):
        rng, pn = NOM[rngname]
        name = f'lat_tds3_{rngname}'
        sc, R, r, m = burst_trip(name, 1, 517e3, rng, pn, 2 * pn, dur=10e-6, tds=3.0, keep=True)
        if m is None:
            recs.append(norun('LAT', 'LAT-' + name, name, r, CH / f'decks/{name}.net')); continue
        lt = m['lat']; cc = lt['CMP_CROSS']; g = lt['TXgateOut']
        meas = dict(chain_from_cmp_cross_ns=None if (g is None or cc is None) else sec(g - cc), GATE_low_ns=sec(g), ARMED_low_ns=sec(lt['ARMED']), tripped=m['tripped'], digital_delay_scale=3.0)
        recs.append(rec('LAT', 'LAT-' + name, f'Latency with all digital delays x3 (corner) {rngname}', 'same as 517 kHz 10 us 2x burst, TDS=3', 'chain <= 1 us even at 3x gate delays (assumption of HC/LVC worst case)', meas,
                        'GATE_low - cmp_cross <= 1 us', m['tripped'] and g is not None and cc is not None and (g - cc) <= LAT_LIMIT, CH / f'decks/{name}.net'))
        clean(name)
    # analog gain check
    for rngname in ('sens', 'high'):
        rng, pn = NOM[rngname]
        pw = 0.05 if rng else 5.0
        name = f'gain_{rngname}'
        sc = std(name, rng1=rng, rng2=rng, p1=pn, p2=pn, tstop=T_EV + 30e-6)
        sc['rf1'] = dict(f=517e3, v0=0.1 * math.sqrt(pw), t0=T_EV, dur=20e-6)
        R, r = run_it(sc)
        if R is None:
            recs.append(norun('LAT', 'GAIN-' + rngname, name, r, CH / f'decks/{name}.net')); continue
        i0, i1 = np.searchsorted(R.t, T_EV + 8e-6), np.searchsorted(R.t, T_EV + 20e-6)
        sig = R.v('RF_CMP')[i0:i1]
        amp = float((sig.max() - sig.min()) / 2)
        jam = float((R.v('RF_J1')[i0:i1].max() - R.v('RF_J1')[i0:i1].min()) / 2)
        g_nom = (G_LO if rng else G_HI)
        meas = dict(P_W=pw, RF_J1_peak_V=round(jam, 4), matched_peak_V=round(0.1 * math.sqrt(pw), 4), RF_CMP_peak_V=round(amp, 4), measured_gain_to_RF_CMP=round(amp / jam, 4), measured_vs_matched=round(amp / (0.1 * math.sqrt(pw)), 4), nominal_gain=round(g_nom, 4))
        recs.append(rec('LAT', 'GAIN-' + rngname, f'Analog gain J1 {rngname} range (517 kHz)', f'{pw} W line power', 'gain close to alpha (0.80) / 8.06 incl. +7 % load factor', meas, 'measured gain within 10 % of nominal', abs(meas['measured_gain_to_RF_CMP'] / g_nom - 1) < 0.10, CH / f'decks/{name}.net'))
        clean(name)
    save('lat', recs)
    return recs


# -------------------------------------------------------------------------------------------------
def evmet(R, ev, win=5e-3):
    def cr(n, lv, rising=False):
        x = R.cross(n, lv, ev - 1e-9, ev + win, rising=rising)
        return None if x is None else x - ev
    i0, i1 = np.searchsorted(R.t, ev - 1e-9), np.searchsorted(R.t, ev + win)
    ssr = R.v('V5')[i0:i1] - R.v('SSR_RETURN')[i0:i1]
    idx = np.nonzero(ssr < 3.5)[0]
    return dict(ARMED_low=cr('ARMED', 1.65), GATE_low=cr('TXgateOut', 0.8), Blanking_low=cr('Blanking', 1.65), CLEAR_N_low=cr('CLEAR_N', 1.65),
                SSR_IN_off=None if len(idx) == 0 else float(R.t[i0 + idx[0]] - ev), SHUTDOWN_N_low=cr('TOMCO_SHUTDOWN_N', 2.5), PWR5_OK_low=cr('PWR5_OK', 1.65))


def fmt_lat(d, unit=1e6):
    return {k: (None if v is None else round(v * unit, 3)) for k, v in d.items()}


def armed_ok_pre(R, ev):
    s = states(R, ev - 1e-6)
    return s['ARMED'] > 3 and s['GATE'] > 3, s


def g_rng():
    recs = []
    ev = T_EV
    cases = [
        ('RNG-01', 'REQ J1 changed while armed (no CONFIG_VALID edge)', dict(gain_req_changes=[(ev, 1, 0)]), 'ARMED low, GATE low'),
        ('RNG-02', 'REQ J2 changed while armed', dict(gain_req_changes=[(ev, 2, 0)]), 'ARMED low, GATE low'),
        ('RNG-03', 'REQ J1 glitch 20 us then restored', dict(gain_req_changes=[(ev, 1, 0), (ev + 20e-6, 1, 1)]), 'ARMED low (latched), GATE low'),
        ('RNG-04', 'REQ J1 glitch 100 ns then restored', dict(gain_req_changes=[(ev, 1, 0), (ev + 100e-9, 1, 1)]), 'ARMED low if the 100 ns glitch propagates'),
        ('RNG-05', 'ACT J1 stuck low (switch/latch fault)', dict(forces=[dict(node='GAIN_J1_ACT', v=0, on=ev, ron=0.05)]), 'ARMED low, GATE low'),
        ('RNG-06', 'ACT J2 stuck low', dict(forces=[dict(node='GAIN_J2_ACT', v=0, on=ev, ron=0.05)]), 'ARMED low, GATE low'),
        ('RNG-07', 'CONFIG_VALID low 10 us (re-commit) with changed REQ', dict(cfg_pulses=[(ev, ev + 10e-6)], gain_req_changes=[(ev, 1, 0)]), 'ARMED low; ACT latches new REQ'),
    ]
    for sid, title, kw, exp in cases:
        name = 'rng_' + sid[-2:]
        sc = std(name, tstop=ev + 3e-3, **kw)
        R, r = run_it(sc)
        deck = CH / f'decks/{name}.net'
        if R is None:
            recs.append(norun('RNG', sid, title, r, deck)); continue
        okpre, pre = armed_ok_pre(R, ev)
        m = evmet(R, ev)
        meas = dict(pre_event=pre, latency_us=fmt_lat(m), end=states(R, ev + 2.9e-3), GAIN_J1_ACT_end=round(R.at('GAIN_J1_ACT', ev + 2.9e-3), 2), GAIN_J1_OK_min=round(R.extreme('GAIN_J1_OK', ev, ev + 3e-3, min), 2))
        ok = okpre and m['ARMED_low'] is not None and m['GATE_low'] is not None and meas['end']['ARMED'] < 0.8
        if sid == 'RNG-04':
            note = 'glitch of 100 ns: result depends on macro delays (inertial?), real HC74/LVC2G86 propagation not modelled to this precision'
        else:
            note = ''
        recs.append(rec('RNG', sid, title, f'event at {ev} s while armed with Out and gate request high', exp, meas, 'ARMED<0.8 V and GATE<0.8 V after the event', ok, deck, note=note))
        clean(name)
    save('rng', recs)
    return recs


# -------------------------------------------------------------------------------------------------
def g_est():
    recs = []
    ev = T_EV
    # E1 channel-1 loop opened, reclosed, then SW2 re-arm
    name = 'est_ch1_open'
    sc = std(name, tstop=0.95, loop1_open=[(ev, 0.50)], out_seq=[(0.40, 0), (0.80, 1)], sw2=[(0.26, 0.33), (0.72, 0.78)], cfg_pulses=[(0.60, 0.70)])
    R, r = run_it(sc)
    deck = CH / f'decks/{name}.net'
    if R is None:
        recs.append(norun('EST', 'EST-01', 'E-stop channel 1 loop open', r, deck))
    else:
        okpre, pre = armed_ok_pre(R, ev)
        m = evmet(R, ev, 20e-3)
        mask = (R.t > 0.50) & (R.t < 0.71)
        tpwr = R.cross('PWR5_OK', 1.65, 0.5, 0.9, True)
        meas = dict(pre_event=pre, latency_ms={k: (None if v is None else round(v * 1e3, 4)) for k, v in m.items()}, STOP_N_low_ms=None if R.cross('STOP_N', 1.65, ev, ev + 0.02, False) is None else round((R.cross('STOP_N', 1.65, ev, ev + 0.02, False) - ev) * 1e3, 4),
                    PWR5_OK_back_ms=None if tpwr is None else round(tpwr * 1e3, 1), ARMED_max_after_reclose_before_SW2_V=round(float(R.v('ARMED')[mask].max()), 3), GATE_max_after_reclose_V=round(float(R.v('TXgateOut')[mask].max()), 3),
                    after_SW2_rearm=states(R, 0.94))
        ok = okpre and m['ARMED_low'] is not None and m['GATE_low'] is not None and meas['ARMED_max_after_reclose_before_SW2_V'] < 0.8 and meas['after_SW2_rearm']['ARMED'] > 3
        recs.append(rec('EST', 'EST-01', 'E-stop channel 1: loop open 0.36-0.50 s, reclosed, then SW2 re-arm', 'loop J18 opened at 0.36 s (armed), reclosed 0.50 s; Out dropped 0.40 s; firmware re-commits CONFIG_VALID at 0.70 s (PWR5_OK reset cleared the range latches); SW2 pressed 0.72 s',
                        'STOP_N low -> PWR5_OK low -> ARMED/GATE low; no automatic re-arm at reclose; re-arm only by SW2 after PWR5_OK delay', meas,
                        'ARMED/GATE fall, ARMED stays <0.8 V until SW2, re-armed after SW2', ok, deck))
    clean(name)
    # E2 loop open from power-up
    name = 'est_ch1_open_boot'
    sc = std(name, tstop=0.40, loop1_open=[(0.0, 9.0)])
    R, r = run_it(sc)
    deck = CH / f'decks/{name}.net'
    if R is None:
        recs.append(norun('EST', 'EST-02', 'E-stop channel 1 open at power-up', r, deck))
    else:
        m = dict(ARMED_max_V=round(float(R.v('ARMED')[R.t > 0.01].max()), 3), GATE_max_V=round(float(R.v('TXgateOut').max()), 3), PWR5_OK_max_V=round(float(R.v('PWR5_OK').max()), 3), STOP_N_max_V=round(float(R.v('STOP_N').max()), 3))
        recs.append(rec('EST', 'EST-02', 'E-stop channel 1 loop open since power-up: SW2 cannot arm', 'loop open 0-9 s, normal MCU sequence, SW2 pressed 0.26 s', 'STOP_N stays low, PWR5_OK stays low, no arming', m,
                        'ARMED<0.8 V (t>10 ms), GATE<0.8 V', m['ARMED_max_V'] < 0.8 and m['GATE_max_V'] < 0.8, deck))
    clean(name)
    # E3 channel 2 contact open
    name = 'est_ch2_open'
    sc = std(name, tstop=ev + 0.05, loop2_open=[(ev, ev + 0.03)])
    R, r = run_it(sc)
    deck = CH / f'decks/{name}.net'
    if R is None:
        recs.append(norun('EST', 'EST-03', 'E-stop channel 2 contact open', r, deck))
    else:
        okpre, pre = armed_ok_pre(R, ev)
        tsh = R.cross('TOMCO_SHUTDOWN_N', 2.5, ev, ev + 0.02, False)
        trc = R.cross('TOMCO_SHUTDOWN_N', 2.5, ev + 0.03, ev + 0.05, True)
        meas = dict(pre_event=pre, SHUTDOWN_N_fall_us=None if tsh is None else round((tsh - ev) * 1e6, 2), SHUTDOWN_N_min_V=round(R.extreme('TOMCO_SHUTDOWN_N', ev, ev + 0.03, min), 3),
                    SHUTDOWN_N_back_after_close_us=None if trc is None else round((trc - ev - 0.03) * 1e6, 1), ARMED_during_open_V=round(R.at('ARMED', ev + 0.02), 2), end=states(R, ev + 0.049))
        ok = okpre and tsh is not None and (tsh - ev) < 1e-4 and meas['SHUTDOWN_N_min_V'] < 0.8
        recs.append(rec('EST', 'EST-03', 'E-stop channel 2 (NC contact J19 in series with Tomco 5 V AUX -> U4 -> J13) opened while armed', 'contact open 30 ms at 0.36 s', 'Tomco interlock line drops without help from the electronics (ARMED stays as is)', meas,
                        'SHUTDOWN_N <0.8 V within 100 us of opening (ideal contact: topology check only)', ok, deck,
                        note='U4 contact timing and the Tomco input stage are assumptions; when the contact recloses the line returns by itself (no latch) while the board remains armed.'))
    clean(name)
    # E4 SW1 STOP button
    name = 'est_sw1'
    sc = std(name, tstop=ev + 0.5, sw1=[(ev, ev + 0.02)])
    R, r = run_it(sc)
    deck = CH / f'decks/{name}.net'
    if R is None:
        recs.append(norun('EST', 'EST-04', 'SW1 STOP pressed', r, deck))
    else:
        okpre, pre = armed_ok_pre(R, ev)
        m = evmet(R, ev, 20e-3)
        meas = dict(pre_event=pre, latency_ms={k: (None if v is None else round(v * 1e3, 4)) for k, v in m.items()}, ARMED_max_after_release_V=round(float(R.v('ARMED')[R.t > ev + 0.03].max()), 3), end=states(R, ev + 0.49))
        recs.append(rec('EST', 'EST-04', 'SW1 STOP (20 ms): disarm and no automatic re-arm', 'SW1 pressed 20 ms at 0.36 s', 'ARMED/GATE low; stay low after release', meas, 'ARMED & GATE fall; ARMED<0.8 V until end', okpre and m['ARMED_low'] is not None and meas['ARMED_max_after_release_V'] < 0.8 and m['GATE_low'] is not None, deck))
    clean(name)
    # E5-E7 STOP_N forced low of various widths
    for sid, w in (('EST-05', 20e-3), ('EST-06', 1e-6), ('EST-07', 200e-9)):
        name = f'est_stopn_{sid[-2:]}'
        sc = std(name, tstop=ev + 0.4 if w > 1e-3 else ev + 0.3, forces=[dict(node='STOP_N', v=0, on=ev, off=ev + w, ron=1.0)])
        R, r = run_it(sc)
        deck = CH / f'decks/{name}.net'
        if R is None:
            recs.append(norun('EST', sid, f'STOP_N forced low {w*1e6:g} us', r, deck)); continue
        okpre, pre = armed_ok_pre(R, ev)
        m = evmet(R, ev, 20e-3)
        meas = dict(pre_event=pre, latency_us=fmt_lat(m), PWR5_OK_back_ms=None if R.cross('PWR5_OK', 1.65, ev + w, ev + 0.4, True) is None else round((R.cross('PWR5_OK', 1.65, ev + w, ev + 0.4, True) - ev) * 1e3, 1),
                    ARMED_max_after_event_V=round(float(R.v('ARMED')[R.t > ev + w + 1e-4].max()), 3), end=states(R, R.t[-1] - 1e-4))
        recs.append(rec('EST', sid, f'STOP_N pulled low for {w*1e6:g} us while armed', f'node STOP_N forced to 0 V (1 ohm) for {w*1e6:g} us at 0.36 s', 'MR resets U18 -> PWR5_OK low for ~190 ms -> disarm; no automatic re-arm', meas,
                        'ARMED & GATE fall and ARMED stays <0.8 V afterwards', okpre and m['ARMED_low'] is not None and m['GATE_low'] is not None and meas['ARMED_max_after_event_V'] < 0.8, deck,
                        note='TPS3808 minimum MR pulse (datasheet table: 1 ns? listed "0.001 us") not modelled; macro responds to what it sees.'))
        clean(name)
    save('est', recs)
    return recs


# -------------------------------------------------------------------------------------------------
def rail_cases(ev):
    r = []
    def v12(pts):
        return dict(v12=[(0, 0), (5e-3, 12), (ev, 12)] + pts)
    def f(node, nom, pts):
        return dict(forces=[dict(node=node, v=pwl([(0, nom), (ev, nom)] + pts), on=ev - 1e-4, ron=0.002)])
    r += [('V12_UV_slow', '+12 V slow ramp down 12->8 V in 100 ms', '12V', v12([(ev + 0.1, 8)]), 0.2, (9.88, 14.32), 'V12'),
          ('V12_UV_dip', '+12 V brown-out 12->6 V for 300 us', '12V', v12([(ev + 1e-6, 6), (ev + 3e-4, 6), (ev + 3.01e-4, 12)]), 0.05, (9.88, 14.32), 'V12'),
          ('V12_UV_dip0', '+12 V drop-out to 0 V for 300 us', '12V', v12([(ev + 1e-6, 0), (ev + 3e-4, 0), (ev + 3.01e-4, 12)]), 0.05, (9.88, 14.32), 'V12'),
          ('V12_OV_slow', '+12 V slow ramp up 12->17 V in 100 ms', '12V', v12([(ev + 0.1, 17)]), 0.2, (9.88, 14.32), 'V12'),
          ('V12_OV_step', '+12 V step to 20 V for 1 ms', '12V', v12([(ev + 1e-6, 20), (ev + 1e-3, 20), (ev + 1.001e-3, 12)]), 0.05, (9.88, 14.32), 'V12'),
          ('V6V5_UV_slow', '+6.5 V slow ramp down to 3.5 V in 100 ms', '6V5', f('V6V5', 6.5, [(ev + 0.1, 3.5)]), 0.2, (5.85, 7.15), 'V6V5'),
          ('V6V5_UV_dip', '+6.5 V dip to 2 V for 500 us', '6V5', f('V6V5', 6.5, [(ev + 1e-5, 2), (ev + 5.1e-4, 2), (ev + 5.2e-4, 6.5)]), 0.05, (5.85, 7.15), 'V6V5'),
          ('V6V5_OV_slow', '+6.5 V slow ramp up to 9 V in 100 ms', '6V5', f('V6V5', 6.5, [(ev + 0.1, 9)]), 0.2, (5.85, 7.15), 'V6V5'),
          ('V5_UV_slow', '+5 V slow ramp down to 3.0 V in 100 ms', '5V', f('V5', 4.982, [(ev + 0.1, 3.0)]), 0.2, (4.74, 5.17), 'V5'),
          ('V5_UV_dip1ms', '+5 V dip to 3 V for 1 ms', '5V', f('V5', 4.982, [(ev + 1e-5, 3.0), (ev + 1.01e-3, 3.0), (ev + 1.02e-3, 4.982)]), 0.05, (4.74, 5.17), 'V5'),
          ('V5_UV_dip10us', '+5 V dip to 3 V for 10 us', '5V', f('V5', 4.982, [(ev + 1e-6, 3.0), (ev + 1.1e-5, 3.0), (ev + 1.2e-5, 4.982)]), 0.05, (4.74, 5.17), 'V5'),
          ('V5_OV_slow', '+5 V slow ramp up to 6.0 V in 100 ms', '5V', f('V5', 4.982, [(ev + 0.1, 6.0)]), 0.2, (4.74, 5.17), 'V5'),
          ('V5_OV_step', '+5 V step to 6 V for 1 ms', '5V', f('V5', 4.982, [(ev + 1e-5, 6.0), (ev + 1.01e-3, 6.0), (ev + 1.02e-3, 4.982)]), 0.05, (4.74, 5.17), 'V5'),
          ('V3V3_UV_slow', '+3.3 V slow ramp down to 2.0 V in 100 ms', '3V3', f('V3V3', 3.296, [(ev + 0.1, 2.0)]), 0.2, (2.97, 3.63), 'V3V3'),
          ('V3V3_UV_dip0', '+3.3 V drop-out to 0 V for 100 us', '3V3', f('V3V3', 3.296, [(ev + 1e-6, 0), (ev + 1.01e-4, 0), (ev + 1.02e-4, 3.296)]), 0.05, (2.97, 3.63), 'V3V3'),
          ('V3V3_UV_dip2v2', '+3.3 V dip to 2.2 V for 1 ms', '3V3', f('V3V3', 3.296, [(ev + 1e-5, 2.2), (ev + 1.01e-3, 2.2), (ev + 1.02e-3, 3.296)]), 0.05, (2.97, 3.63), 'V3V3'),
          ('V3V3_OV_slow', '+3.3 V slow ramp up to 4.5 V in 100 ms', '3V3', f('V3V3', 3.296, [(ev + 0.1, 4.5)]), 0.2, (2.97, 3.63), 'V3V3'),
          ('REF_UV_slow', '2.5 V reference slow ramp down to 2.0 V in 100 ms', '2V5', f('HW_REF2V5', 2.5, [(ev + 0.1, 2.0)]), 0.2, (2.377, 2.75), 'HW_REF2V5'),
          ('REF_UV_dip', '2.5 V reference dip to 1 V for 1 ms', '2V5', f('HW_REF2V5', 2.5, [(ev + 1e-5, 1.0), (ev + 1.01e-3, 1.0), (ev + 1.02e-3, 2.5)]), 0.05, (2.377, 2.75), 'HW_REF2V5'),
          ('REF_OV_slow', '2.5 V reference slow ramp up to 3.0 V in 100 ms', '2V5', f('HW_REF2V5', 2.5, [(ev + 0.1, 3.0)]), 0.2, (2.377, 2.75), 'HW_REF2V5')]
    return r


def g_rail():
    recs = []
    ev = T_EV
    for name0, title, rail, kw, dur, (vlo, vhi), node in rail_cases(ev):
        name = 'rail_' + name0
        sc = std(name, tstop=ev + dur, **kw)
        R, r = run_it(sc)
        deck = CH / f'decks/{name}.net'
        sid = 'RAIL-' + name0
        if R is None:
            recs.append(norun('RAIL', sid, title, r, deck)); continue
        okpre, pre = armed_ok_pre(R, ev)
        m = evmet(R, ev, dur)
        tcol = m['ARMED_low']
        v_at = None if tcol is None else round(R.at(node, ev + tcol), 3)
        i0 = np.searchsorted(R.t, ev)
        rv = R.v(node)[i0:]
        gmask = R.t[i0:] > ev + (m['GATE_low'] or 0) + 1e-6
        gate_after = float(R.v('TXgateOut')[i0:][gmask].max()) if m['GATE_low'] is not None and gmask.any() else None
        excursion_in = bool(rv.min() >= vlo and rv.max() <= vhi)
        end = states(R, R.t[-1] - 1e-5)
        meas = dict(pre_event=pre, rail=node, rail_min_V=round(float(rv.min()), 3), rail_max_V=round(float(rv.max()), 3), rail_at_ARMED_fall_V=v_at, latency_us=fmt_lat(m), GATE_max_after_GATE_low_V=None if gate_after is None else round(gate_after, 3),
                    tolerated_window_V=[vlo, vhi], end=end)
        tripped = m['ARMED_low'] is not None
        ok_safe = (tripped and m['GATE_low'] is not None and end['ARMED'] < 0.8 and end['GATE'] < 0.8) or ((not tripped) and excursion_in)
        recs.append(rec('RAIL', sid, title, f'applied at 0.36 s while armed with Out and gate request high', f'safe state (ARMED & GATE low) when the rail leaves {vlo}-{vhi} V; no needless trip inside', meas,
                        'tripped => ARMED & GATE low at end; not tripped => rail stayed inside the tolerated window', okpre and ok_safe, deck,
                        note='tolerated window = supervisor thresholds for 12V/5V/3.3V UV/2.5V UV; +-10 % assumed where no supervisor exists'))
        clean(name)
        save('rail', recs)
    return recs


# -------------------------------------------------------------------------------------------------
def wd_nominal_until(ev, per_after, duty=0.5, hold=None, tend=0.5):
    """watchdog edges every 4 ms until ev (last falling edge at ~ev), then pattern"""
    seg = [(0.052, ev - 2e-3, 4e-3, 0.5)]
    pts = wd_edges(seg, tend)
    last_t = pts[-1][0] if pts else ev
    return pts


def g_wdg():
    recs = []
    ev = T_EV
    base = wd_edges([(0.052, ev, 4e-3, 0.5)], 1.0)    # falling edges at 0.054+4k ms
    last_fall = max(t for t, v in base if v < 1.0 and t < ev + 1)  # not used
    cases = []

    def seq(tpd):
        pts = list(base)
        return pts

    # patterns after ev: list of transitions (t, level)
    t_stop = ev
    # find actual time of last scheduled falling edge before ev
    k = int((ev - 0.052) // 4e-3)
    t_last_fall = 0.052 + k * 4e-3 + 2e-3
    hi = lambda tr: dig(tr, init=0)
    def pat(period, duty=0.5, n=400):
        tr = []
        t = t_last_fall + period     # next falling edge after the last good one
        # we need a rising edge before every fall
        while t < ev + 0.4 and n > 0:
            tr += [(t - duty * period, 1), (t, 0)]
            t += period; n -= 1
        return tr
    good = []
    t = 0.052
    while t < t_last_fall + 1e-9:
        good += [(t, 1), (t + 2e-3, 0)]
        t += 4e-3
    scen = [
        ('WDG-01', 'WD stuck low (MCU hang / short to ground)', good, 'fault'),
        ('WDG-02', 'WD stuck high', good + [(t_last_fall + 1e-3, 1)], 'fault'),
        ('WDG-03', 'WD too fast: falling edges every 1.2 ms (< 1.48 ms min)', good + pat(1.2e-3), 'fault'),
        ('WDG-04', 'WD too slow: falling edges every 14 ms (> 12.65 ms max)', good + pat(14e-3, 0.5), 'fault'),
        ('WDG-05', 'WD valid at the guaranteed lower edge: period 2.4 ms', good + pat(2.4e-3), 'valid'),
        ('WDG-06', 'WD valid at the guaranteed upper edge: period 9.3 ms', good + pat(9.3e-3, 0.5), 'valid'),
        ('WDG-07', 'WD between limits: period 1.7 ms (1.48-2.22 ms uncertain zone)', good + pat(1.7e-3), 'info'),
    ]
    for sid, title, trans, kind in scen:
        name = 'wdg_' + sid[-2:]
        sc = std(name, tstop=ev + 0.12)
        sc['wd_pts'] = dig(trans, init=0)
        R, r = run_it(sc)
        deck = CH / f'decks/{name}.net'
        if R is None:
            recs.append(norun('WDG', sid, title, r, deck)); continue
        okpre, pre = armed_ok_pre(R, t_last_fall)
        m = evmet(R, t_last_fall, 0.1)
        end = states(R, R.t[-1] - 1e-5)
        lowwd = R.cross('WD_OK', 1.65, t_last_fall, ev + 0.12, False)
        meas = dict(pre_event=pre, last_good_falling_edge_s=round(t_last_fall, 5), WD_OK_low_after_last_good_edge_ms=None if lowwd is None else round((lowwd - t_last_fall) * 1e3, 3), latency_ms_from_last_good_edge={k: (None if v is None else round(v * 1e3, 3)) for k, v in m.items()}, end=end)
        tripped = m['ARMED_low'] is not None
        if kind == 'fault':
            ok = okpre and tripped and m['GATE_low'] is not None and end['ARMED'] < 0.8 and end['GATE'] < 0.8 and (m['ARMED_low'] <= 25e-3)
            crit = 'ARMED & GATE low within 25 ms of the last good edge and stay low (no auto re-arm)'
            st = None
        elif kind == 'valid':
            ok = okpre and (not tripped) and end['ARMED'] > 3
            crit = 'no trip over 0.12 s (pattern inside the guaranteed window)'
            st = None
        else:
            ok = True
            crit = 'information only (inside datasheet uncertainty zone)'
            st = 'INFO'
        recs.append(rec('WDG', sid, title, 'MCU toggles WD every 4 ms until ~0.36 s then changes pattern; board armed with Out high', 'faulty patterns disarm within one window; valid patterns do not', meas, crit, ok, deck, status=st))
        clean(name)
        save('wdg', recs)
    return recs


# -------------------------------------------------------------------------------------------------
def g_cfg():
    recs = []
    ev = T_EV
    cases = [('CFG-01', 'DAC_CS_N low 1 us while armed', dict(cs_low=[(ev, ev + 1e-6)])), ('CFG-02', 'DAC_CS_N low 100 ns', dict(cs_low=[(ev, ev + 100e-9)])), ('CFG-03', 'DAC_CS_N low 20 ns', dict(cs_low=[(ev, ev + 20e-9)])),
             ('CFG-04', 'DAC_LDAC_N low 1 us', dict(ldac_low=[(ev, ev + 1e-6)])), ('CFG-05', 'DAC_LDAC_N low 100 ns', dict(ldac_low=[(ev, ev + 100e-9)])), ('CFG-06', 'DAC_LDAC_N low 20 ns', dict(ldac_low=[(ev, ev + 20e-9)])),
             ('CFG-07', 'CONFIG_VALID low 1 us', dict(cfg_pulses=[(ev, ev + 1e-6)])), ('CFG-08', 'CONFIG_VALID low 100 ns', dict(cfg_pulses=[(ev, ev + 100e-9)])),
             ('CFG-09', 'Real SPI write to DAC (raise J1 high threshold) while armed', dict(spi_extra=[(ev, 0, 60000)]))]
    for sid, title, kw in cases:
        name = 'cfg_' + sid[-2:]
        sc = std(name, tstop=ev + 3e-3, **kw)
        R, r = run_it(sc)
        deck = CH / f'decks/{name}.net'
        if R is None:
            recs.append(norun('CFG', sid, title, r, deck)); continue
        okpre, pre = armed_ok_pre(R, ev)
        m = evmet(R, ev, 2.9e-3)
        meas = dict(pre_event=pre, latency_us=fmt_lat(m), CONFIG_OK_min_V=round(R.extreme('CONFIG_OK', ev - 1e-7, ev + 3e-3, min), 3), V_OV_HI_end=round(R.at('V_OV_HI', ev + 2.9e-3), 3), end=states(R, ev + 2.9e-3))
        recs.append(rec('CFG', sid, title, f'event at 0.36 s while armed', 'CONFIG_OK low => CLEAR_N low => disarm (a write must never leave the board armed)', meas, 'ARMED & GATE low after the event', okpre and m['ARMED_low'] is not None and m['GATE_low'] is not None and meas['end']['ARMED'] < 0.8, deck,
                        note='sub-100 ns pulses depend on macro propagation behaviour (not vendor timing)' if '20 ns' in title or '100 ns' in title else ''))
        clean(name)
        save('cfg', recs)
    return recs


# -------------------------------------------------------------------------------------------------
def g_det():
    recs = []
    ev = T_EV
    for sid, a, b, title in (('DET-01', 0.0, 3.8, 'ADL5511 J1 output stuck low, J2 stuck high'), ('DET-02', 3.8, 0.0, 'ADL5511 J1 output stuck high, J2 stuck low')):
        name = 'det_' + sid[-2:]
        sc = std(name, tstop=ev + 5e-3, forces=[dict(node='VRMS_J1_RAW', v=a, on=ev, ron=1.0), dict(node='Net__J11_Pin_1', v=b, on=ev, ron=1.0)])
        R, r = run_it(sc)
        deck = CH / f'decks/{name}.net'
        if R is None:
            recs.append(norun('DET', sid, title, r, deck)); continue
        okpre, pre = armed_ok_pre(R, ev)
        meas = dict(pre_event=pre, Analog1_V=round(R.at('VRMS_J1_RAW', ev + 4e-3), 3), end=states(R, ev + 4.9e-3))
        recs.append(rec('DET', sid, title, 'forced at 0.36 s while armed (no RF)', 'no reaction of the hardware chain (RMS path feeds only the STM32/ADC, protection of mean power is firmware)', meas,
                        'INFO: hardware stays armed; detection of such faults relies on firmware plausibility checks', True, deck, status='INFO',
                        note='The ADL5511 outputs reach only R1/R8 -> U29 -> ADC/STM32. No hardware trip exists for the average-power function (architecture_stm32_average_20261030.md).'))
        clean(name)
    save('det', recs)
    return recs


# -------------------------------------------------------------------------------------------------
def g_cmp():
    recs = []
    ev = T_EV
    pn = 0.5
    def stuck_case(sid, title, forces, burst, expect_trip, note='', crit=None):
        name = 'cmp_' + sid[-2:]
        if burst:
            sc, R, r, m = burst_trip(name, 1, 517e3, 1, pn, 2 * pn, dur=10e-6, forces=forces, keep=True)
            deck = CH / f'decks/{name}.net'
            if m is None:
                recs.append(norun('CMP', sid, title, r, deck)); return
            lt = m['lat']; cc = lt['CMP_CROSS']; g = lt['TXgateOut']
            meas = dict(m, GATE_low_from_burst_ns=sec(g), cmp_cross_ns=sec(cc))
            ok = (m['tripped'] == expect_trip)
        else:
            sc = std(name, tstop=ev + 2e-3, forces=forces)
            R, r = run_it(sc)
            deck = CH / f'decks/{name}.net'
            if R is None:
                recs.append(norun('CMP', sid, title, r, deck)); return
            okpre, pre = armed_ok_pre(R, ev)
            mm = evmet(R, ev, 1.9e-3)
            meas = dict(pre_event=pre, latency_us=fmt_lat(mm), end=states(R, ev + 1.9e-3))
            ok = okpre and (mm['ARMED_low'] is not None) == expect_trip and (meas['end']['ARMED'] < 0.8) == expect_trip
        recs.append(rec('CMP', sid, title, ('2x-limit burst 10 us 517 kHz, ' if burst else 'idle, ') + 'fault forced from 0.34 s', 'trip' if expect_trip else 'no trip (expected only if undetectable)', meas,
                        crit or ('ARMED falls' if expect_trip else 'documented outcome'), ok, deck, note=note))
        clean(name)
        save('cmp', recs)
    f0 = ev - 0.02
    stuck_case('CMP-01', 'U13 comparator A output stuck high (J1 +side)', [dict(node='Net__U13_OUT_A', v=3.3, on=ev, ron=1.0)], False, True)
    stuck_case('CMP-02', 'U13 comparator B output stuck high (J1 -side)', [dict(node='Net__U13_OUT_B', v=3.3, on=ev, ron=1.0)], False, True)
    stuck_case('CMP-03', 'U33 comparator A output stuck high (J2)', [dict(node='Net__U33_OUT_A', v=3.3, on=ev, ron=1.0)], False, True)
    stuck_case('CMP-10', 'OPA810 U12 output stuck high (RF_BUF at 4.5 V), idle', [dict(node='RF_BUF', v=4.5, on=ev, ron=1.0)], False, True)
    stuck_case('CMP-04', 'U13 A stuck low, J1 over-limit burst (single fault)', [dict(node='Net__U13_OUT_A', v=0, on=f0, ron=1.0)], True, True, crit='still trips through comparator B')
    stuck_case('CMP-05', 'U13 B stuck low, J1 over-limit burst (single fault)', [dict(node='Net__U13_OUT_B', v=0, on=f0, ron=1.0)], True, True, crit='still trips through comparator A')
    stuck_case('CMP-06', 'U13 A and B both stuck low (double fault), J1 over-limit burst', [dict(node='Net__U13_OUT_A', v=0, on=f0, ron=1.0), dict(node='Net__U13_OUT_B', v=0, on=f0, ron=1.0)], True, False,
               note='double fault: no detection expected; shown to delimit the single-fault claim', crit='info: outcome documented (double fault)')
    stuck_case('CMP-07', 'OPA810 U12 output stuck at bias (dead buffer), J1 over-limit burst', [dict(node='RF_BUF', v=1.25, on=f0, ron=1.0)], True, True, crit='single fault must not defeat the over-voltage trip')
    stuck_case('CMP-08', 'DAC J1 thresholds stuck at maximum window (DAC_J1_HI=2.5 V, DAC_J1_LO=0 V)', [dict(node='DAC_J1_HI', v=2.5, on=f0, ron=1.0), dict(node='DAC_J1_LO', v=0.0, on=f0, ron=1.0)], True, True,
               crit='single DAC fault must not defeat the over-voltage trip (hardware-only)')
    stuck_case('CMP-09', 'U14 presence comparators both stuck low (RF_PRESENT blind), idle', [dict(node='Net__U14_OUT_A', v=0, on=f0, ron=1.0), dict(node='Net__U14_OUT_B', v=0, on=f0, ron=1.0)], False, False,
               note='only the arming interlock (no arming with RF present) is lost; OV trip unaffected')
    save('cmp', recs)
    return recs


# -------------------------------------------------------------------------------------------------
def g_str():
    recs = []
    ev = T_EV
    for w in (2e-9, 5e-9, 10e-9, 20e-9, 50e-9, 200e-9):
        name = f'str_{int(w*1e9)}ns'
        pulse = pwl([(0, 0), (ev, 0), (ev + 0.3e-9, 3.3), (ev + 0.3e-9 + w, 3.3), (ev + 0.6e-9 + w, 0)])
        sc = std(name, tstop=ev + 3e-6, maxstep=200e-6, forces=[dict(node='OV_TRIP', v=pulse, on=ev - 1e-7, off=ev + 1e-6, ron=0.05)])
        # fine timestep around the pulse comes from PWL breakpoints
        R, r = run_it(sc)
        deck = CH / f'decks/{name}.net'
        if R is None:
            recs.append(norun('STR', f'STR-{int(w*1e9)}ns', name, r, deck)); continue
        okpre, pre = armed_ok_pre(R, ev)
        strp = R.extreme('OV_TRIP_STR', ev - 1e-9, ev + 2e-6)
        i0, i1 = np.searchsorted(R.t, ev - 1e-9), np.searchsorted(R.t, ev + 3e-6)
        s = R.v('OV_TRIP_STR')[i0:i1]; tt = R.t[i0:i1]
        above = lambda th: (float(tt[np.nonzero(s > th)[0][-1]] - tt[np.nonzero(s > th)[0][0]]) if (s > th).any() else 0.0)
        meas = dict(pulse_ns=w * 1e9, pre_event=pre, OV_TRIP_peak_V=round(R.extreme('OV_TRIP', ev - 1e-9, ev + 2e-6), 3), OV_TRIP_STR_peak_V=round(strp, 3), STR_above_1p16V_ns=round(above(1.16) * 1e9, 1), STR_above_2p15V_ns=round(above(2.15) * 1e9, 1),
                    OV_OK_min_V=round(R.extreme('OV_OK', ev, ev + 2e-6, min), 3), CLEAR_N_min_V=round(R.extreme('CLEAR_N', ev, ev + 2e-6, min), 3), ARMED_end=round(R.at('ARMED', ev + 2.9e-6), 3), GATE_end=round(R.at('TXgateOut', ev + 2.9e-6), 3))
        recs.append(rec('STR', f'STR-{int(w*1e9)}ns', f'OV_TRIP stretcher with a {w*1e9:g} ns pulse (3.3 V, 0.3 ns edges forced on OV_TRIP)', 'single pulse at 0.36 s while armed', 'D3/C165/R164 stretch the pulse past the HC14 threshold -> latch cleared, GATE low', meas,
                        'ARMED & GATE low 3 us after the pulse', okpre and meas['ARMED_end'] < 0.8 and meas['GATE_end'] < 0.8, deck,
                        note='HC14 thresholds (0.35/0.65 VCC) and 14 ns delay are macro assumptions; C165/R164/D3 are circuit values with generic BAT54-like diode'))
        clean(name)
        save('str', recs)
    # 2 ns pulse at a comparator output (before the OR gate)
    name = 'str_cmp_out_2ns'
    pulse = pwl([(0, 0), (ev, 0), (ev + 0.3e-9, 3.3), (ev + 2.3e-9, 3.3), (ev + 2.6e-9, 0)])
    sc = std(name, tstop=ev + 3e-6, forces=[dict(node='Net__U13_OUT_A', v=pulse, on=ev - 1e-7, off=ev + 1e-6, ron=0.05)])
    R, r = run_it(sc)
    deck = CH / f'decks/{name}.net'
    if R is None:
        recs.append(norun('STR', 'STR-cmp2ns', name, r, deck))
    else:
        okpre, pre = armed_ok_pre(R, ev)
        meas = dict(pre_event=pre, OV1_TRIP_peak_V=round(R.extreme('OV1_TRIP', ev - 1e-9, ev + 1e-6), 3), OV_TRIP_peak_V=round(R.extreme('OV_TRIP', ev - 1e-9, ev + 1e-6), 3), ARMED_end=round(R.at('ARMED', ev + 2.9e-6), 3))
        recs.append(rec('STR', 'STR-cmp2ns', '2 ns pulse on the comparator output (input of the LVC32 OR)', 'forced 3.3 V 2 ns at U13A output', 'pulse passes the OR and is stretched', meas, 'ARMED low 3 us later', okpre and meas['ARMED_end'] < 0.8, deck, status='INFO',
                        note='INCONCLUSIVE: the LVC32 OR macro (A-device, 4 ns delay) swallows a 2 ns pulse (OV1_TRIP never rises). Whether a real LVC32 passes it is not established by this model.'))
    clean(name)
    save('str', recs)
    return recs


# -------------------------------------------------------------------------------------------------
def g_ltc():
    recs = []
    ev = T_EV
    pdet = {'sens': (0.0293 / (G_LO * 0.1 * 1.065)) ** 2, 'high': (0.0293 / (G_HI * 0.1 * 1.065)) ** 2}
    cases = []
    for rngname in ('sens', 'high'):
        for f, mult in ((517e3, 0.5), (517e3, 2.0), (200e3, 2.0), (2e6, 2.0)):
            cases.append((rngname, f, mult))
    for rngname, f, mult in cases:
        rng, pn = NOM[rngname]
        p = pdet[rngname] * mult
        name = f'ltc_{rngname}_{int(f/1e3)}k_{mult:g}x'
        dur = 100e-6
        sc = std(name, rng1=rng, rng2=rng, p1=pn, p2=pn, tstop=ev + dur + 30e-6)
        sc['rf1'] = dict(f=f, v0=0.1 * math.sqrt(p), t0=ev, dur=dur)
        R, r = run_it(sc)
        deck = CH / f'decks/{name}.net'
        sid = 'LTC-' + name[4:]
        if R is None:
            recs.append(norun('LTC', sid, name, r, deck)); continue
        end = sc['rf1']['end']
        i0, i1 = np.searchsorted(R.t, ev), np.searchsorted(R.t, end + 30e-6)
        ev_sig = R.v('RF_EVENTS')[i0:i1]
        n_edges = int(np.sum((ev_sig[:-1] < 1.65) & (ev_sig[1:] >= 1.65)))
        pres = R.v('RF_PRESENT')[i0:i1]; tt = R.t[i0:i1]
        mid = (tt > ev + 5e-6) & (tt < end - 1e-6)
        frac = float(np.mean(pres[mid] > 1.65)) if mid.any() else None
        tfall = R.cross('RF_PRESENT', 1.65, end, end + 30e-6, False)
        trise = R.cross('RF_PRESENT', 1.65, ev, end, True)
        meas = dict(f_Hz=f, P_W=round(p, 5), predicted_detect_W=round(pdet[rngname], 5), RF_EVENTS_rising_edges=n_edges, RF_PRESENT_high_fraction_during_burst=None if frac is None else round(frac, 3),
                    RF_PRESENT_rise_ns_from_burst=None if trise is None else round((trise - ev) * 1e9, 1), RF_PRESENT_fall_after_burst_us=None if tfall is None else round((tfall - end) * 1e6, 2), ARMED_end=round(R.at('ARMED', end + 25e-6), 2))
        if mult > 1:
            ok = trise is not None and frac is not None and frac > 0.95 and tfall is not None and 5e-6 < (tfall - end) < 20e-6
            crit = 'RF_PRESENT continuous during the burst and falls ~10 us (9.98 us one-shot) after the last event'
        else:
            ok = n_edges == 0 or trise is None
            crit = 'no RF_PRESENT below the detection window'
        recs.append(rec('LTC', sid, f'RF_EVENTS/RF_PRESENT {rngname} range {f/1e3:g} kHz at {mult:g}x predicted detection power', f'{dur*1e6:g} us burst {p:.4g} W', 'LTC6993-2 retriggered by every window crossing; ~10 us hold', meas, crit, ok, deck,
                        note='detection window 1.2207-1.2793 V (R76-R79), predicted power from nominal gain and the 1.065 load factor'))
        clean(name)
        save('ltc', recs)
    return recs


# -------------------------------------------------------------------------------------------------
def g_sw2():
    recs = []
    ev = T_EV
    # S1: SW2 held through a fault
    name = 'sw2_held_fault'
    sc = std(name, tstop=0.85, sw2=[(0.26, 0.50), (0.60, 0.70)], out_seq=[(0.40, 0), (0.78, 1)], rng1=1, rng2=1)
    sc['rf1'] = dict(f=517e3, v0=0.1 * math.sqrt(1.0), t0=ev, dur=10e-6)
    R, r = run_it(sc)
    deck = CH / f'decks/{name}.net'
    if R is None:
        recs.append(norun('SW2', 'SW2-01', 'SW2 held through an RF fault', r, deck))
    else:
        okpre, pre = armed_ok_pre(R, ev)
        mask = (R.t > ev + 20e-6) & (R.t < 0.59)
        meas = dict(pre_event=pre, HW_ACK_at_event=round(R.at('HW_ACK', ev + 1e-6), 2), ARMED_max_after_fault_while_held_V=round(float(R.v('ARMED')[mask].max()), 3), CLEAR_N_recovery_us=None if R.cross('CLEAR_N', 1.65, ev + 1e-7, ev + 1e-3, True) is None else round((R.cross('CLEAR_N', 1.65, ev + 1e-7, ev + 1e-3, True) - ev) * 1e6, 2),
                    ARMED_after_second_press=round(R.at('ARMED', 0.84), 2))
        ok = okpre and meas['ARMED_max_after_fault_while_held_V'] < 0.8 and meas['ARMED_after_second_press'] > 3
        recs.append(rec('SW2', 'SW2-01', 'SW2 held down through an over-limit fault: no automatic re-arm; re-arm needs a new press', 'SW2 held 0.26-0.50 s, 1 W burst at 0.36 s (limit 0.5 W), second press 0.60-0.70 s with Out low',
                        'ARMED stays low after the fault clears although SW2 is still pressed; re-arms at the second press', meas, 'ARMED<0.8 V between fault and release; ARMED>3 V after second press', ok, deck))
    clean(name)
    # S2: SW2 pressed during a persistent stop condition and released after it clears
    name = 'sw2_press_in_fault'
    sc = std(name, tstop=0.95, sw1=[(ev, 0.50)], sw2=[(0.26, 0.33), (0.42, 0.47)], out_seq=[(0.40, 0)], cfg_pulses=[(0.60, 0.70)])
    R, r = run_it(sc)
    deck = CH / f'decks/{name}.net'
    if R is None:
        recs.append(norun('SW2', 'SW2-02', 'SW2 pressed during a stop condition', r, deck))
    else:
        okpre, pre = armed_ok_pre(R, ev)
        mask = R.t > ev + 0.001
        meas = dict(pre_event=pre, ARMED_max_after_event_V=round(float(R.v('ARMED')[mask].max()), 3), PWR5_OK_back_ms=None if R.cross('PWR5_OK', 1.65, 0.5, 0.9, True) is None else round(R.cross('PWR5_OK', 1.65, 0.5, 0.9, True) * 1e3, 1), end=states(R, 0.94))
        recs.append(rec('SW2', 'SW2-02', 'SW2 pressed and released while the stop condition persists: no arming when it clears', 'SW1 (STOP) held 0.36-0.50 s, SW2 pressed 0.42-0.47 s (edge lost during fault); CONFIG_VALID re-committed at 0.70 s so the range latches do not mask the test', 'ARMED stays low until a new SW2 press', meas,
                        'ARMED<0.8 V for the rest of the run', okpre and meas['ARMED_max_after_event_V'] < 0.8, deck))
    clean(name)
    save('sw2', recs)
    return recs


# -------------------------------------------------------------------------------------------------
def g_misc():
    recs = []
    ev = T_EV
    sims = [
        ('MISC-01', 'CAL / NC interlock contact (J17) opened while armed', dict(cal_open=[(ev, 9.0)]), 'ARMED & GATE low', True),
        ('MISC-02', 'Out (permit) de-asserted by MCU while armed', dict(out_seq=[(ev, 0)]), 'GATE low via Blanking, ARMED remains', False),
        ('MISC-03', 'TX gate request (TXgateIn) toggled 3 times while armed (normal tFUS gating)', dict(), 'no trip, GATE follows', False),
    ]
    for sid, title, kw, exp, expect_disarm in sims:
        name = 'misc_' + sid[-2:]
        sc = std(name, tstop=ev + 3e-3, **kw)
        if sid == 'MISC-03':
            sc['gate_pts'] = dig([(ev, 0), (ev + 20e-6, 1), (ev + 100e-6, 0), (ev + 120e-6, 1), (ev + 500e-6, 0), (ev + 600e-6, 1)], init=1)
        R, r = run_it(sc)
        deck = CH / f'decks/{name}.net'
        if R is None:
            recs.append(norun('MISC', sid, title, r, deck)); continue
        okpre, pre = armed_ok_pre(R, ev)
        m = evmet(R, ev, 2.9e-3)
        meas = dict(pre_event=pre, latency_us=fmt_lat(m), end=states(R, ev + 2.9e-3))
        if sid == 'MISC-01':
            ok = okpre and m['ARMED_low'] is not None and m['GATE_low'] is not None
        elif sid == 'MISC-02':
            ok = okpre and m['GATE_low'] is not None and meas['end']['ARMED'] > 3
        else:
            ok = okpre and meas['end']['ARMED'] > 3
        recs.append(rec('MISC', sid, title, 'event at 0.36 s', exp, meas, 'as expected', ok, deck))
        clean(name)
    save('misc', recs)
    return recs


def g_extra():
    recs = []
    ev = T_EV
    # X1 range-select line stuck (ACT forced low) combined with a 2x over-limit burst in the sensitive range
    for port, node, sid in ((1, 'GAIN_J1_ACT', 'RNG-08'), (2, 'GAIN_J2_ACT', 'RNG-09')):
        name = f'extra_{sid}'
        sc, R, r, m = burst_trip(name, port, 517e3, 1, 0.5, 1.0, dur=10e-6, forces=[dict(node=node, v=0, on=ev - 0.01, ron=0.05)], keep=True)
        deck = CH / f'decks/{name}.net'
        if m is None:
            recs.append(norun('RNG', sid, name, r, deck)); continue
        cmpn = 'RF_CMP' if port == 1 else 'RF2_CMP'
        meas = dict(m, ACT_net_V=round(R.at(node, ev - 1e-6), 3), comparator_input_peak_V=round(R.extreme(cmpn, ev, ev + 10e-6), 3),
                    GAIN_OK_min_V=round(R.extreme('GAIN_J%d_OK' % port, ev - 0.009, ev + 10e-6, min), 3))
        recs.append(rec('RNG', sid, f'J{port} range-select net (ACT) stuck low: sensitive limit 0.5 W programmed, 1.0 W burst',
                        f'{node} forced to 0 V from 0.35 s while armed (flip-flop QN, used by the XOR check, is not forced); 1 W 517 kHz burst at 0.36 s',
                        'a stuck range-select line should be detected or still trip at 2x the limit', meas, 'tripped', m['tripped'], deck,
                        note='The XOR compares REQ with the flip-flop complement output, not with the net that drives the TMUX1136 SEL pin; a short on the SEL net is therefore invisible to the hardware check. documentation/gammes_rf_001_100W_20261030.md states that ACT bits do not measure the real gain.'))
        clean(name)
    # X2 overload: 100 W in the sensitive range (limit 0.5 W), both ports, 517 kHz and 2 MHz
    for port in (1, 2):
        for f in (517e3, 2e6):
            name = f'extra_ovl_p{port}_{int(f/1e3)}k'
            sc, R, r, m = burst_trip(name, port, f, 1, 0.5, 100.0, dur=10e-6, keep=True)
            deck = CH / f'decks/{name}.net'
            sid = f'OVL-p{port}_{int(f/1e3)}k'
            if m is None:
                recs.append(norun('OVL', sid, name, r, deck)); continue
            t0 = T_EV
            buf = 'RF_BUF' if port == 1 else 'RF2_BUF'
            cmpn = 'RF_CMP' if port == 1 else 'RF2_CMP'
            lt = m['lat']
            meas = dict(tripped=m['tripped'], buffer_peak_V=round(R.extreme(buf, t0, t0 + 10e-6), 3), buffer_min_V=round(R.extreme(buf, t0, t0 + 10e-6, min), 3), comparator_input_peak_V=round(R.extreme(cmpn, t0, t0 + 10e-6), 3),
                        est_input_current_mA_if_clamped_to_3p6V=round((R.extreme(buf, t0, t0 + 10e-6) - 3.6) / 560 * 1e3, 2), GATE_low_ns=sec(lt['TXgateOut']), ARMED_low_ns=sec(lt['ARMED']))
            recs.append(rec('OVL', sid, f'Gross overload 100 W on J{port} in the sensitive range ({f/1e3:g} kHz)', '100 W line power (200x the 0.5 W limit) 10 us burst',
                            'chain still trips; comparator inputs over-driven through 560 ohm (3.3 V part, 5 V buffer)', meas,
                            'tripped; input current estimate printed (abs max of the comparator input not modelled)', m['tripped'], deck,
                            note='The TLV3501 core model has no ESD clamp: the current is an estimate (buffer peak - 3.6 V)/560 ohm, to compare with the TLV3502 abs-max input current.'))
            clean(name)
    # X3 2.5 V reference overvoltage: what it does to the programmed thresholds
    for vref in (2.5, 2.75, 3.0):
        name = f'extra_ref_{int(vref*100)}'
        fr = [dict(node='HW_REF2V5', v=vref, on=ev - 0.001, ron=0.002)] if vref != 2.5 else []
        sc = std(name, tstop=ev + 0.08, forces=fr)
        R, r = run_it(sc)
        deck = CH / f'decks/{name}.net'
        sid = f'REFOV-{int(vref*100)}'
        if R is None:
            recs.append(norun('REFOV', sid, name, r, deck)); continue
        t = ev + 0.075
        vb, vh, vl = R.at('VBIAS_RF', t), R.at('V_OV_HI', t), R.at('V_OV_LO', t)
        ah, al = vh - vb, vb - vl
        pm = lambda a: (a / (G_LO * 0.1 * 1.065)) ** 2
        meas = dict(HW_REF2V5_V=vref, VBIAS_RF_V=round(vb, 4), V_OV_HI_V=round(vh, 4), V_OV_LO_V=round(vl, 4), upper_amplitude_V=round(ah, 4), lower_amplitude_V=round(al, 4),
                    equivalent_trip_power_W_sensitive_range=dict(upper=round(pm(ah), 4), lower=round(pm(al), 4)), ARMED_at_end=round(R.at('ARMED', t), 2), GATE_at_end=round(R.at('TXgateOut', t), 2))
        recs.append(rec('REFOV', sid, f'Effect of the 2.5 V reference at {vref} V on the RF window (sensitive range, 0.5 W programmed), 75 ms after the change',
                        'HW_REF2V5 forced; DAC internal reference unaffected', 'information: thresholds move, no hardware monitor trips on overvoltage', meas,
                        'INFO (shows the shift of the trip amplitude with the reference)', True, deck, status='INFO'))
        clean(name)
    save('extra', recs)
    return recs


if __name__ == '__main__':
    for g in sys.argv[1:]:
        globals()['g_' + g]()
