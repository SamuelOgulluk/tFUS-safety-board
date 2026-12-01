"""Deck generation + analysis helpers for the 20261103 safety-chain verification (LTspice).

Everything writes under hardware/simulation/ltspice/chain_20261103/. Existing tools / old simulation files are untouched.
"""
from pathlib import Path
import math, json, sys
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from spice_raw import read as read_raw
from run_ltspice_20261103 import run as run_spice, ROOT

CH = ROOT / 'hardware/simulation/ltspice/preroute_logic_20261103'
DECKS = CH / 'decks'
DECKS.mkdir(exist_ok=True)

VB = 1.25                       # RF bias = HW_REF2V5/2
G_HI = 10 / 12.49               # alpha: 0.8006405
G_LO = G_HI * (1 + 9090 / (1000 + 2))
KDAC = 0.45661252
VHI0, VLO0 = 1.28261944, 0.07584926


def pwl(points, name=None):
    pts = [f'{t:.13g} {v:.9g}' for t, v in points]
    return 'PWL(' + '\n+ '.join(' '.join(pts[i:i + 6]) for i in range(0, len(pts), 6)) + ')'


def dig(trans, init=0.0, vhi=3.3, tr=2e-9):
    """trans = [(t, level 0/1)...] -> PWL points with short edges"""
    pts = [(0, init * vhi)]
    cur = init
    for t, lv in sorted(trans):
        if lv == cur:
            continue
        if t <= 0:
            pts[0] = (0, lv * vhi)
            cur = lv
            continue
        pts += [(t, cur * vhi), (t + tr, lv * vhi)]
        cur = lv
    return pts


def wd_edges(segments, tstop):
    """segments: [(t_start, t_end, period, duty)] -> falling edge every period; returns PWL pts (starts low)."""
    tr = []
    for (a, b, per, duty) in segments:
        t = a
        while t < min(b, tstop):
            tr += [(t, 1), (t + duty * per, 0)]
            t += per
    return dig(tr)


def dac_codes(power_w, rng):
    g = G_LO if rng else G_HI
    A = g * 0.1 * math.sqrt(power_w)
    vh = VB + A
    vl = VB - A
    dh = (vh - VHI0) / KDAC
    dl = (vl - VLO0) / KDAC
    return dh, dl, round(dh / 2.5 * 65536), round(dl / 2.5 * 65536)


def spi_write(trans, t0, addr, code, dt=1e-6):
    """returns events dict for CS/SCK/MOSI for one 24-bit write starting at t0; returns end time"""
    cs, sck, mosi = trans['cs'], trans['sck'], trans['mosi']
    word = (addr << 16) | code
    t = t0
    cs.append((t, 0))
    t += dt
    for i in reversed(range(24)):
        b = (word >> i) & 1
        mosi.append((t, b))
        sck.append((t + dt / 2, 0))
        sck.append((t + dt, 1))
        t += dt
    t += dt
    cs.append((t, 1))
    return t + 2 * dt


class Scenario(dict):
    pass


def default_scen(name):
    s = Scenario(
        name=name, tstop=0.40, TSC=1, TDS=1.0, TWDL='1.85m', TWDU='11m', R3V3LOAD=82, R5VLOAD=60,
        v12=[(0, 0), (5e-3, 12)],             # supply pwl
        boot=0.05,                            # MCU starts driving pins
        wd=[(0.052, 1e9, 4e-3, 0.5)],         # (start,end,period,duty) segments
        wd_const=None,                        # None | 0 | 1 : stuck level after boot
        rng1=1, rng2=1,                       # requested range per port (1 = sensitive)
        p1=0.5, p2=0.5,                       # nominal threshold powers
        spi_t=0.205,                           # DAC programming start time
        cfg_t=0.235,                           # CONFIG_VALID rising time
        cfg_pulses=[],                        # extra CONFIG_VALID low pulses (t0,t1) after cfg_t
        out_on=0.31,                          # time Out goes high (None: no)
        out_off=None,
        sw2=[(0.26, 0.33)],                   # list of SW2 press windows
        sw1=[],
        cal_open=[],                          # windows CAL contact open
        loop1_open=[],                        # windows channel-1 loop open
        loop2_open=[],                        # windows channel-2 contact open
        gate_in=1,                            # TXgateIn level (1) after boot
        gain_req_changes=[],                  # (t, port, level)
        cs_low=[],                            # extra DAC_CS_N low windows (glitch)
        ldac_low=[],
        forces=[],                            # extra forced nodes
        rf1=None, rf2=None,                   # dict(f, v0 (matched peak), t0, dur)
        extra='', saves=[], hold_mcu_off=None, ppp=64, maxstep=200e-6,
        stuck_wd_after=None,
        mcu_off=[],                           # windows where the MCU stops driving pins (hang / reset)
    )
    return s


def rf_pwl(path, f, v0, t0, dur, ppp=64, tend=None):
    """open-circuit source amplitude = 2*v0 (matched-load peak v0). Whole cycles."""
    n = max(1, round(dur * f))
    T = 1 / f
    dt = T / ppp
    pts = [(0.0, 0.0)]
    t = t0
    for k in range(n * ppp + 1):
        tt = t0 + k * dt
        pts.append((tt, 2 * v0 * math.sin(2 * math.pi * f * (tt - t0))))
    pts.append((t0 + n * T + dt, 0.0))
    Path(path).write_text('\n'.join(f'{a:.12g} {b:.9g}' for a, b in pts) + '\n', encoding='ascii')
    return t0 + n * T


def board_include(sc):
    ex = set(sc.get('exclude', []))
    if not ex:
        return '../board.inc'
    out, skip = [], False
    for line in (CH / 'board.inc').read_text().splitlines():
        if line.startswith('* ') and ':' in line[:8]:
            skip = line[2:].split(':')[0] in ex
        if not skip:
            out.append(line)
    fn = f"{sc['name']}_board.inc"
    (DECKS / fn).write_text(chr(10).join(out) + chr(10), encoding='ascii')
    return fn


def build_deck(sc):
    name = sc['name']
    L = [f'* {name}: complete board from net4.xml; see documentation/simulation_20261103.md']
    L.append(f'.param TSC={sc["TSC"]} TDS={sc["TDS"]} TWDL={sc["TWDL"]} TWDU={sc["TWDU"]} R3V3LOAD={sc["R3V3LOAD"]} R5VLOAD={sc["R5VLOAD"]}')
    L += ['.include ../models/functional_20261103.lib', '.include ../models/OPA810_LT.lib', '.include ../models/TLV3501_LT.lib', '.include ../models/LTC6993-2.sub',
          '.include ' + board_include(sc)]
    # --- supplies and external equipment
    L.append('VSUP V12 0 ' + pwl(sc['v12']))
    L.append('VTOMCO tom0 TOMCO_GND 4.7')
    L += ['RTOM tom0 Net__J13_Pin_1 100', 'RBOND TOMCO_GND 0 10m', 'RSHUTLOAD TOMCO_SHUTDOWN_N tom0 10k',
          'RAMPLOAD TXgateOut 0 10k', 'CAMPLOAD TXgateOut 0 50p',
          'VSTAT stat0 0 5', 'RSTAT stat0 StatusIn 1k', 'RSTATUS StatusOut 0 10k']
    # 50 mV pre-bias on the logic rails through 1k: avoids exactly-zero chatter of the TLV3501 vendor model under uic (artifact)
    L += ['VPB pb 0 0.05', 'RPB3 pb V3V3 1k', 'RPB5 pb V5 1k']
    # operator controls
    def win(ws, init=0):
        tr = []
        for a, b in ws:
            tr += [(a, 1 - init), (b, init)]
        return pwl(dig(tr, init=init, vhi=1.0, tr=1e-6))
    L.append('VSW1 SW1_CMD 0 ' + win(sc['sw1']))
    L.append('VSW2 SW2_CMD 0 ' + win(sc['sw2']))
    # contacts: CAL (J17) closed unless windows; loop1 (J18) closed; ch2 contact (J19) closed
    L.append('VCAL cal_c 0 ' + win(sc['cal_open'], init=1))
    L.append('SCAL V3V3 HW_CAL_OK cal_c 0 SIMBTN')
    L.append('VLP1 lp1_c 0 ' + win(sc['loop1_open'], init=1))
    L.append('SLP1 Net__J18_Pin_1 Net__J18_Pin_2 lp1_c 0 SIMBTN')
    L.append('VLP2 lp2_c 0 ' + win(sc['loop2_open'], init=1))
    L.append('SLP2 TOMCO_AUX5_AU Net__J13_Pin_1 lp2_c 0 SIMBTN')
    # --- MCU model: ideal sources behind a switch (Hi-Z before boot / during hang)
    boot = sc['boot']
    mcuon = [(0, 0), (boot, 0), (boot + 1e-6, 1)]
    mo = []
    for a, b in sc['mcu_off']:
        mo += [(a, 0), (b, 1)]
    ontr = [(boot, 1)] + mo
    L.append('VMCUON mcu_on 0 ' + pwl(dig(ontr, init=0, vhi=1.0, tr=1e-6)))

    def mcu(pin, pts):
        L.append(f'VM_{pin} m_{pin} 0 ' + pwl(pts))
        L.append(f'SM_{pin} m_{pin} {pin} mcu_on 0 SIMMCU')
    # WD
    if sc.get('wd_pts'):
        wd_pts = sc['wd_pts']
    elif sc['wd_const'] is None:
        wd_pts = wd_edges(sc['wd'], sc['tstop'])
    else:
        wd_pts = [(0, 3.3 * sc['wd_const'])]
    mcu('WD', wd_pts)
    # Out
    tr = []
    if sc['out_on'] is not None:
        tr.append((sc['out_on'], 1))
    if sc['out_off'] is not None:
        tr.append((sc['out_off'], 0))
    tr += sc.get('out_seq', [])
    mcu('Out', dig(tr))
    # CONFIG_VALID
    cv = [(sc['cfg_t'], 1)]
    for a, b in sc['cfg_pulses']:
        cv += [(a, 0), (b, 1)]
    mcu('CONFIG_VALID', dig(cv))
    mcu('RESERVED_RESET', [(0, 0)])
    # range requests
    r1 = [(sc['cfg_t'] - 0.5e-3, sc['rng1'])] if sc['rng1'] else []
    r2 = [(sc['cfg_t'] - 0.5e-3, sc['rng2'])] if sc['rng2'] else []
    for (t, port, lv) in sc['gain_req_changes']:
        (r1 if port == 1 else r2).append((t, lv))
    mcu('GAIN_J1_REQ', dig(r1))
    mcu('GAIN_J2_REQ', dig(r2))
    # SPI + DAC chip select/ldac
    trans = dict(cs=[], sck=[], mosi=[])
    t = sc['spi_t']
    _, _, c1h, c1l = dac_codes(sc['p1'], sc['rng1'])
    _, _, c2h, c2l = dac_codes(sc['p2'], sc['rng2'])
    for ch, code in enumerate([c1h, c1l, c2h, c2l]):
        code = max(0, min(65535, code))
        t = spi_write(trans, t, 8 + ch, code)
    for (te, ch, code) in sc.get('spi_extra', []):
        t = spi_write(trans, te, 8 + ch, code)
    spi_end = t
    cs_tr = list(trans['cs'])
    for a, b in sc['cs_low']:
        cs_tr += [(a, 0), (b, 1)]
    mcu('DAC_CS_N', dig(cs_tr, init=1))
    sck_pts = dig(trans['sck'], init=1)
    mcu('SPI2_SCK', sck_pts)
    mcu('SPI2_MOSI', dig(trans['mosi'], init=0))
    mcu('DAC_LDAC_N', dig([x for a, b in sc['ldac_low'] for x in ((a, 0), (b, 1))], init=1))
    mcu('ADC_CS_N', [(0, 3.3)])
    # TX gate request from the signal generator
    L.append('VGATEIN TXgateIn 0 ' + pwl(sc['gate_pts'] if sc.get('gate_pts') else dig([(boot, sc['gate_in'])], init=0, vhi=5)))
    # --- RF stimuli
    for k, key, node in ((1, 'rf1', 'RF_J1'), (2, 'rf2', 'RF_J2')):
        d = sc[key]
        if d:
            fn = f'{name}_{key}.pwl'
            d['end'] = rf_pwl(DECKS / fn, d['f'], d['v0'], d['t0'], d['dur'], sc['ppp'])
            L.append(f'VRF{k} rfs{k} 0 PWL file="{fn}"')
            L.append(f'RRF{k} rfs{k} {node} 50')
    # --- forced nodes (fault injection)
    for i, f in enumerate(sc['forces']):
        on, off = f['on'], f.get('off', 1e3)
        val = f['v']
        L.append(f'VFV{i} fv{i} 0 ' + (val if isinstance(val, str) else f'{val}'))
        L.append(f'VFC{i} fc{i} 0 PWL(0 0 {on:.13g} 0 {on + f.get("rise", 1e-9):.13g} 1 {off:.13g} 1 {off + 1e-6:.13g} 0)')
        L.append(f'.model SIMF{i} SW(Ron={f.get("ron", 0.05)} Roff=1e12 Vt=.5 Vh=.05)')
        L.append(f'SF{i} {f["node"]} fv{i} fc{i} 0 SIMF{i}')
    L.append(sc['extra'])
    # --- analysis
    L.append(f'.tran 0 {sc["tstop"]:.9g} 0 {sc.get("maxstep", 100e-6):.9g} uic')
    L.append('.options plotwinsize=0 method=gear reltol=.003 abstol=1n gmin=1e-10')
    saves = ['ARMED', 'TXgateOut', 'Blanking', 'CLEAR_N', 'FAULT_ANY', 'STOP_N', 'PWR5_OK', 'HW_SUPPLY_OK', 'WD_OK', 'OV_TRIP', 'OV_TRIP_STR', 'OV_OK',
             'OV1_TRIP', 'OV2_TRIP', 'RF_EVENTS', 'RF_PRESENT', 'GAIN_J1_ACT', 'GAIN_J2_ACT', 'GAIN_J1_OK', 'GAIN_J2_OK', 'CONFIG_OK', 'HW_ACK', 'HW_MASTER_D', 'HW_BUSY',
             'SSR_RETURN', 'TOMCO_SHUTDOWN_N', 'TOMCO_GATE_DRV', 'V5', 'V3V3', 'V6V5', 'V12', 'HW_REF2V5', 'RF_CMP', 'RF2_CMP', 'V_OV_HI', 'V_OV_LO', 'V_OV2_HI', 'V_OV2_LO',
             'V_DET_HI', 'V_DET_LO', 'RF_J1', 'RF_J2', 'VBIAS_RF', 'HW_ACK_RC', 'HW_CAL_OK', 'WD', 'Out', 'CONFIG_VALID', 'StatusOut', 'VRMS_J1_RAW', 'Net__J18_Pin_1',
             'HW_GATE_ACTUAL', 'DAC_J1_HI', 'DAC_J1_LO', 'DAC_J2_HI', 'DAC_J2_LO', 'RF_BUF', 'RF2_BUF', 'TXgateIn', 'RF_RMS_EN5V', 'Net__U46_SET', 'RF_SENSE_BIASED', 'Net__U12_', 'GAIN_J1_REQ', 'GAIN_J2_REQ', 'GAIN_J1_N', 'GAIN_J2_N', 'SPI2_SCK', 'SPI2_MOSI', 'DAC_CS_N', 'DAC_LDAC_N'] + sc['saves']
    L.append('.save ' + ' '.join(f'V({n})' for n in sorted(set(saves))))
    L.append('.end')
    p = DECKS / f'{name}.net'
    p.write_text('\n'.join(L) + '\n', encoding='ascii')
    return p


class Raw:
    def __init__(self, path):
        self.d = read_raw(path)
        self.t = self.d['time']

    def v(self, name):
        return self.d[f'v({name.lower()})']

    def at(self, name, t):
        return float(np.interp(t, self.t, self.v(name)))

    def cross(self, name, level, t0=0.0, t1=None, rising=True):
        """first crossing time after t0 (linear interpolation), None if none"""
        y = self.v(name)
        t = self.t
        i0 = int(np.searchsorted(t, t0))
        i1 = len(t) if t1 is None else int(np.searchsorted(t, t1))
        yy = y[i0:i1] - level
        tt = t[i0:i1]
        if len(yy) < 2:
            return None
        s = (yy[:-1] < 0) & (yy[1:] >= 0) if rising else (yy[:-1] > 0) & (yy[1:] <= 0)
        idx = np.nonzero(s)[0]
        if len(idx) == 0:
            return None
        k = idx[0]
        return float(tt[k] + (tt[k + 1] - tt[k]) * (-yy[k]) / (yy[k + 1] - yy[k]))

    def extreme(self, name, t0, t1, fn=max):
        i0, i1 = int(np.searchsorted(self.t, t0)), int(np.searchsorted(self.t, t1))
        return float(fn(self.v(name)[i0:max(i1, i0 + 1)]))


def run_scen(sc, timeout=600):
    p = build_deck(sc)
    r = run_spice(p, timeout=timeout)
    return p, r
