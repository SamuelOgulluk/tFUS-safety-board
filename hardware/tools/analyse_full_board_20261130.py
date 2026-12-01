"""Extracts the figures of the full-board campaign from the LTspice raw files and writes results_full_board.json / .csv.

    python hardware/tools/analyse_full_board_20261130.py
"""
import csv, importlib.util, json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, 'hardware/tools')
import spice_raw

spec = importlib.util.spec_from_file_location('bench', 'hardware/tools/build_full_board_bench_20261130.py')
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)
D = B.RES
OFF = B.OFF
VTH_GATE = 3.5      # MOSFET threshold used as the "on" criterion
LOGIC = 1.65


def first_after(t, cond, t0):
    i0 = np.searchsorted(t, t0)
    idx = np.where(cond[i0:])[0]
    return t[i0 + idx[0]] if len(idx) else None


def envelope(t, v, f, t_from, t_to, step=None):
    """Peak of |v| in consecutive windows of one carrier period."""
    T = 1 / f
    out = []
    x = t_from
    while x < t_to:
        i0, i1 = np.searchsorted(t, x), np.searchsorted(t, x + T)
        out.append((x, float(np.max(np.abs(v[i0:i1]))) if i1 > i0 else 0.0))
        x += T / 2
    return np.array(out)


def analyse(name, f, sc):
    base = D / ('bench_%s_%dk' % (name, f / 1e3))
    d = spice_raw.read(str(base) + '.raw')
    t = np.ascontiguousarray(d['time'])
    g = lambda k: np.ascontiguousarray(d[k.lower()])
    r = dict(name=name, f_khz=f / 1e3, t_end_ms=float(t[-1] * 1e3))
    # event time
    tf = None
    if sc.get('out_off'):
        tf = sc['out_off'] + OFF
    if sc.get('estop'):
        tf = sc['estop'] + OFF
    if sc.get('dip'):
        tf = sc['dip'][0] + OFF
    if sc.get('fault_short'):
        tf = sc['fault_short'] + OFF
    if sc.get('fault_open'):
        tf = sc['fault_open'] + OFF
    # power-up
    r['t_pwr5_ok_ms'] = (lambda x: None if x is None else float(x * 1e3))(first_after(t, g('v(pwr5_ok)') > LOGIC, 0))
    r['t_clear_n_ms'] = (lambda x: None if x is None else float(x * 1e3))(first_after(t, g('v(clear_n)') > LOGIC, 0))
    r['t_armed_ms'] = (lambda x: None if x is None else float(x * 1e3))(first_after(t, g('v(armed)') > LOGIC, OFF))
    r['v12_min'] = float(np.min(g('v(v12)')[np.searchsorted(t, OFF):]))
    for k in ('v6v5', 'v5', 'v3v3'):
        r[k + '_final'] = float(g('v(%s)' % k)[np.searchsorted(t, OFF - 1e-3)])
    # stress
    t0 = np.searchsorted(t, OFF + 8e-3)
    ra, trx = g('v(rf_amp_in)')[t0:], g('v(net__d4_a1)')[t0:]
    ssrc = g('v(ser_src)')[t0:]
    r['vds_series_max_V'] = float(np.max(np.abs(ra - ssrc)))
    r['vds_series_trx_side_max_V'] = float(np.max(np.abs(trx - ssrc)))
    r['v_amp_max_V'] = float(np.max(np.abs(ra)))
    r['v_trx_max_V'] = float(np.max(np.abs(trx)))
    r['v_nl_max_V'] = float(np.max(np.abs(g('nl')[t0:]))) if 'nl' in d else None
    for key, gk, sk in (('ser', 'v(ser_g)', 'v(ser_src)'), ('sht', 'v(sht_g)', 'v(sht_src)'), ('dum', 'v(dum_g)', 'v(dum_src)')):
        vgs = g(gk)[t0:] - g(sk)[t0:]
        r['vgs_%s_max_V' % key] = float(vgs.max())
        r['vgs_%s_min_V' % key] = float(vgs.min())
    ser_on = (g('v(ser_g)') - g('v(ser_src)')) > VTH_GATE
    sht_on = (g('v(sht_g)') - g('v(sht_src)')) > VTH_GATE
    dum_on = (g('v(dum_g)') - g('v(dum_src)')) > VTH_GATE
    sel = t > OFF + 7e-3
    both = ser_on & sht_on & sel
    r['overlap_series_shunt_ns'] = float(np.sum(np.diff(t, prepend=t[0])[both]) * 1e9)
    amp_rf = np.abs(g('v(rf_amp_in)')) > 5
    gap = (~ser_on) & (~dum_on) & amp_rf & sel
    r['rf_path_open_ns'] = float(np.sum(np.diff(t, prepend=t[0])[gap]) * 1e9)
    # protection chain after the event (or the first trip)
    if name == 'overpower':
        tf = first_after(t, g('v(ov_trip)') > LOGIC, OFF + 1e-3)
        r['t_ov_trip_ms'] = None if tf is None else float(tf * 1e3)
    r['trx_cut_ok_min_V'] = float(g('v(trx_cut_ok)')[sel].min())
    r['armed_after'] = float(g('v(armed)')[-1])
    r['blanking_after'] = float(g('v(blanking)')[-1])
    if tf is not None:
        r['t_event_ms'] = float(tf * 1e3)
        tb = first_after(t, g('v(blanking)') < LOGIC, tf)
        r['t_blanking_fall_us'] = None if tb is None else float((tb - tf) * 1e6)
        ta = first_after(t, g('v(armed)') < LOGIC, tf)
        r['t_armed_fall_us'] = None if ta is None else float((ta - tf) * 1e6)
        tso = first_after(t, ~ser_on, tf)
        r['t_series_open_us'] = None if tso is None else float((tso - tf) * 1e6)
        tsc = first_after(t, sht_on, tf)
        r['t_shunt_close_us'] = None if tsc is None else float((tsc - tf) * 1e6)
        tdc = first_after(t, dum_on, tf)
        r['t_dummy_close_us'] = None if tdc is None else float((tdc - tf) * 1e6)
        tsd = first_after(t, g('v(tomco_shutdown_n)') < LOGIC, tf)
        r['t_shutdown_fall_us'] = None if tsd is None else float((tsd - tf) * 1e6)
        # RF at the transducer port: reference = instant the series switch opens (the cut itself); the event-to-cut delay is reported apart
        tcut = tso if tso is not None else tf
        r['t_event_to_cut_us'] = float((tcut - tf) * 1e6)
        i_cut = np.searchsorted(t, tcut)
        trx = np.abs(g('v(net__d4_a1)'))
        r['trx_peak_before_cut_V'] = float(trx[np.searchsorted(t, tf - 20e-6):i_cut + 1].max()) if i_cut > 0 else 0.0
        r['trx_peak_before_event_V'] = float(trx[np.searchsorted(t, OFF + 8e-3):np.searchsorted(t, tf)].max())
        # residual after the cut: peak over carrier windows, from cut+1 us to the end
        env = envelope(t, g('v(net__d4_a1)'), f, tcut + 1e-6, t[-1])
        r['trx_residual_after_cut_V'] = float(env[:, 1].max()) if len(env) else 0.0
        r['trx_final_V'] = float(env[-1, 1]) if len(env) else 0.0
        ref = max(r['trx_peak_before_cut_V'], 1.0)
        # time after the cut for the envelope to fall below 10 % of the pre-cut peak (0 = already below at the cut)
        env2 = envelope(t, g('v(net__d4_a1)'), f, tcut, min(tcut + 200e-6, t[-1]))
        below = np.where(env2[:, 1] < 0.1 * ref)[0]
        r['t_rf_trx_off_after_cut_us'] = float((env2[below[0], 0] - tcut) * 1e6) if len(below) else None
        r['t_rf_trx_off_us'] = None if r['t_rf_trx_off_after_cut_us'] is None else r['t_rf_trx_off_after_cut_us'] + r['t_event_to_cut_us']
    return r


if __name__ == '__main__':
    rows = []
    status = json.loads((D / 'campaign_status.json').read_text()) if (D / 'campaign_status.json').exists() else {}
    for f in B.FREQS:
        for n, sc in B.SCEN.items():
            key = 'bench_%s_%dk' % (n, f / 1e3)
            if status.get(key, {}).get('status') != 'done':
                rows.append(dict(name=n, f_khz=f / 1e3, status=status.get(key, {}).get('status', 'not run')))
                continue
            try:
                r = analyse(n, f, sc)
                r['status'] = 'done'
            except Exception as e:
                r = dict(name=n, f_khz=f / 1e3, status='analysis error: %s' % e)
            rows.append(r)
    (D / 'results_full_board.json').write_text(json.dumps(rows, indent=1))
    keys = sorted({k for r in rows for k in r})
    with open(D / 'results_full_board.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    print(len(rows), 'rows')
