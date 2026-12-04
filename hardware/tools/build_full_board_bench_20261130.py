"""Builds the full-board SPICE benches (all 463 references + extracted PCB parasitics + bench environment).

Run from the project root after hardware/tools/build_full_board_20261130.py --functional and hardware/tools/extract_parasitics_20261130.py.
    python hardware/tools/build_full_board_bench_20261130.py                # writes all scenario netlists
    python hardware/tools/build_full_board_bench_20261130.py --run NAME     # runs one with LTspice and prints the measurements

Environment models: Tomco amplifier (Thevenin 50 ohm, GATE and SHUTDOWN controlled), -40 dB ideal directional coupler to J1/J2, matched
transducer network scaled in frequency, STM32 as scripted stimuli (WD kicks, DAC SPI frames, Out, CONFIG_VALID, PA_PWR_REQ), ARM button,
e-stop loops, 12 V supply. Start-up delays of the supervisors are accelerated (TSC) so that a run is milliseconds, not seconds.
"""
import json, math, re, subprocess, sys
from pathlib import Path

ROOT = Path('.')
CC = ROOT / 'hardware/simulation/models/full_board'
D = CC / 'model'                  # board model: parts.lib, board.inc, stimulus, verification netlist
PAR = D / 'parasitics'              # PCB parasitics
BANCS = D / 'benches'                # bench netlists
SYM = CC / 'components/symbols'   # one wrapper symbol per reference (pin order)
RES = ROOT / 'hardware/simulation/results/full_board_20261130'    # everything LTspice produces
LT = __import__('os').path.expanduser('~/AppData/Local/Programs/ADI/LTspice/LTspice.exe')

OPTS = sys.argv[sys.argv.index('--opts') + 1] if '--opts' in sys.argv else 'reltol=0.003'
ACCEL = '--accel-startup' in sys.argv     # default: real dV/dT capacitors (33 nF), real start-up ramps
TSC = 100           # TSC multiplies the CT charge current of the 3808 model: delays /100 (189 ms -> 1.9 ms)
TRSTW = 1e-3        # watchdog start-up window 10 ms -> 1 ms (accelerated)
OFF = 27e-3          # the board needs about 25 ms to power up (eFuse ramps + accelerated supervisors); scenario times are given after it
T_ARM = OFF + 7.5e-3
T_END = float(sys.argv[sys.argv.index('--tend') + 1]) if '--tend' in sys.argv else OFF + 15e-3


CRIT = {'RF_J1', 'RF_J2', 'RF_CMP', 'RF2_CMP', 'RF_AMP_IN', 'Net__D4_A1', 'RF_SENSE_BIASED', 'RF2_SENSE_BIASED', 'VBIAS_RF', 'RF_BUF', 'RF2_BUF', 'V_OV_HI', 'V_OV_LO', 'V_OV2_HI', 'V_OV2_LO',
        'SER_G', 'SER_SRC', 'SHT_G', 'SHT_SRC', 'DUM_G', 'DUM_SRC', 'TXgateIn', 'TXgateOut', 'TOMCO_GATE_DRV', 'Blanking', 'OV_TRIP', 'OV1_TRIP', 'OV2_TRIP', 'TRX_CUT_OK', 'SER_ON_FB_N',
        'SHT_ON_FB_N', 'RF_PRESENT', 'Net__U8_RFIN', 'Net__U9_RFIN', 'Analog1', 'Analog2', 'HW_RF_ACTIVITY'}


def crit_parasitics():
    """Parasitic capacitors of the critical nets only: capacitance of each critical net to the planes, coupling between two critical nets,
    and coupling of a critical net to a rail (a rail is a plane). Coupling to a non-critical net is left out: without that net's own
    capacitances it would inject unrealistic charge."""
    rails = {'0', 'V3V3', 'V5'}
    lines = [l for l in (PAR / 'parasitics.inc').read_text().splitlines() if l.startswith('C')]
    sel = []
    for l in lines:
        _, a, b, _ = l.split()
        if l.startswith('CPG') and a in CRIT:
            sel.append(l)
        elif l.startswith('CPC'):
            if (a in CRIT and b in CRIT) or (a in CRIT and b in rails) or (b in CRIT and a in rails):
                sel.append(l)
    (PAR / 'par_crit.inc').write_text('\n'.join(sel) + '\n')
    return len(sel)


def asy_pins(ref):
    pins = []
    for l in (SYM / ('part_%s.asy' % ref)).read_text(errors='replace').splitlines():
        m = re.match(r'PINATTR PinName (\S+?):', l)
        if m:
            pins.append(m.group(1))
    return pins


def instances():
    t = (D / 'verification.net').read_text().splitlines()
    i = next(k for k, l in enumerate(t) if re.match(r'^C1 ', l))
    out = []
    for l in t[i:]:
        if not l.strip() or l.startswith('.end'):
            continue
        if l.split()[0] == 'C126':      # manual arm debounce R124 x C126: 22 ms -> 1.1 ms (the button is held 3 ms instead of 100 ms)
            l = l.rsplit(' ', 1)[0] + ' 50n'
        if ACCEL and l.split()[0] in ('C167', 'C169', 'C171'):     # dV/dT capacitors 33 nF -> 3.3 nF: rails rise in 0.5 ms instead of 5 ms (bench acceleration)
            l = l.rsplit(' ', 1)[0] + ' 3.3n'
        out.append(l)
    return out


def pwl(points):
    return 'PWL(' + ' '.join('%.9g %.9g' % p for p in points) + ')'


def spi_frames(frames, t0, bit=1e-6, v=3.3):
    """CS, SCK, MOSI PWL for 24-bit writes (mode 1: data changes on rising edge, sampled on falling edge)."""
    cs, sck, mosi = [(0, v)], [(0, 0)], [(0, 0)]
    t = t0
    tr = 2e-9
    for addr, data in frames:
        word = (addr << 16) | data
        cs += [(t, v), (t + tr, 0)]
        t += 2 * bit
        for k in range(24):
            b = (word >> (23 - k)) & 1
            mosi += [(t, mosi[-1][1]), (t + tr, b * v)]
            sck += [(t + bit * .25, 0), (t + bit * .25 + tr, v), (t + bit * .75, v), (t + bit * .75 + tr, 0)]
            t += bit
        t += bit
        cs += [(t, 0), (t + tr, v)]
        t += 4 * bit
    return cs, sck, mosi


def kicks(t_end, start=3.5e-3, period=4e-3, width=100e-6, v=3.3, stop=None):
    pts = [(0, v)]
    t = start
    while t < t_end:
        if stop is not None and t >= stop:
            break
        pts += [(t, v), (t + 5e-9, 0), (t + width, 0), (t + width + 5e-9, v)]
        t += period
    return pts


def thr_codes(p1, p2):
    out = []
    for p in (p1, p2):
        a = 0.08 * math.sqrt(p)
        hi = 1.25 + a
        lo = 1.25 - a
        out += [((hi - 1.282619441) / 0.456612521), ((lo - 0.075849256) / 0.456612521)]
    return [int(round(v / 2.5 * 65536)) for v in out]


SCEN = {
    # name: dict(P in W during the shot, burst (start, stop), events)
    'nominal':    dict(P=60, bursts=[(10.0e-3, 11.0e-3), (11.5e-3, 12.5e-3)], out_off=11.9e-3),
    'overpower':  dict(P=130, bursts=[(10.0e-3, 11.0e-3)]),
    'estop':      dict(P=60, bursts=[(10.0e-3, 12.0e-3)], estop=10.4e-3),
    'brownout':   dict(P=60, bursts=[(10.0e-3, 12.0e-3)], dip=(10.4e-3, 11.4e-3, 7.0)),
    'ignore_gate': dict(P=60, bursts=[(10.0e-3, 12.5e-3)], out_off=10.5e-3, stuck=True),
    'short':      dict(P=60, bursts=[(10.0e-3, 12.0e-3)], out_off=10.5e-3, fault_short=10.45e-3),
    'open':       dict(P=60, bursts=[(10.0e-3, 12.0e-3)], out_off=10.5e-3, fault_open=10.45e-3),
}
FREQS = [200e3, 400e3, 800e3, 1000e3]


def bench(name, f, plim1=100.0, plim2=40.0, opts=None, tscale=1.0):
    sc = SCEN[name]
    s = f / 517e3
    tmax = float(sys.argv[sys.argv.index('--tmax') + 1]) if '--tmax' in sys.argv else min(1 / f / 50, 100e-9)
    tmax *= tscale
    cs, sck, mosi = spi_frames([(3, 0), (4, 0), (2, 0xFF0F)] + [(8 + i, c) for i, c in enumerate(thr_codes(plim1, plim2))], OFF + 3.0e-3)
    out_off = sc['out_off'] + OFF if sc.get('out_off') else None
    out_pts = [(0, 0), (OFF + 9.5e-3, 0), (OFF + 9.5e-3 + 5e-9, 3.3)] + ([(out_off, 3.3), (out_off + 5e-9, 0)] if out_off else [])   # Out is raised by START, after the operator armed the board
    gate = [(0, 0)]
    for a, b in [(x + OFF, y + OFF) for x, y in sc['bursts']]:
        gate += [(a, 0), (a + 5e-9, 5), (b, 5), (b + 5e-9, 0)]
    arm = [(0, 0), (T_ARM, 0), (T_ARM + 1e-6, 1), (T_ARM + 3e-3, 1), (T_ARM + 3e-3 + 1e-6, 0)]
    vin = [(0, 0), (1e-3, 12)]
    if 'dip' in sc:
        a, b, v = sc['dip']
        a, b = a + OFF, b + OFF
        vin += [(a, 12), (a + 20e-6, v), (b, v), (b + 20e-6, 12)]
    L = ['* Full-board bench: %s at %.0f kHz' % (name, f / 1e3),
         '.global SW1_CMD SW2_CMD',
         '.param TSC=%g TDS=1 TWDL=2.22m TWDU=9.35m R3V3LOAD=82 R5VLOAD=60 TRSTW=%g PL=%g FR=%g TRISE=20u' % (TSC, TRSTW, sc['P'], f),
         '.include ../../components/libraries/functional_20261103.lib', '.include ../../components/libraries/OPA810_LT.lib',
         '.include ../../components/libraries/TLV3501_LT.lib', '.include ../../components/libraries/LTC6993-2.sub',
         '.include ../parts_bench.lib'] + ([] if '--noparas' in sys.argv else (['.include ' + (sys.argv[sys.argv.index('--parfile') + 1] if '--parfile' in sys.argv else '../parasitics/par_crit.inc')] + ([] if '--nostar' in sys.argv else ['.include ../parasitics/parasitics_star.inc']))) + [ '.options plotwinsize=0 method=gear ' + (opts or OPTS)]
    # board
    remap = {} if ('--noparas' in sys.argv or '--nostar' in sys.argv) else {tuple(k.split('|')): v for k, v in json.load(open(PAR / 'star_remap.json')).items()}
    for l in instances():
        tok = l.split()
        ref = tok[0].lstrip('X') if tok[0][0] == 'X' else tok[0]
        if tok[0][0] == 'X':
            pins = asy_pins(ref)
            for i, p in enumerate(pins):
                key = (ref, p)
                if key in remap and tok[1 + i] == remap[key][0]:
                    tok[1 + i] = remap[key][1]
        elif tok[0][0] in 'RC':
            for i, p in enumerate(('1', '2')):
                key = (tok[0], p)
                if key in remap and tok[1 + i] == remap[key][0]:
                    tok[1 + i] = remap[key][1]
        L.append(' '.join(tok))
    # supply, buttons, loops
    L += ['VSUP N12V_IN 0 ' + pwl(vin), 'VSW1 SW1_CMD 0 0', 'VSW2 SW2_CMD 0 ' + pwl(arm),
          'RLOAD3V3 V3V3 0 {R3V3LOAD}', 'RLOAD5V V5 0 {R5VLOAD}']
    es = sc['estop'] + OFF if sc.get('estop') else None
    L += ['RJ18 Net__J18_Pin_1 ESTOP1_A R=%s' % ('0.1+1e9*u(time-%g)' % es if es else '0.1'), 'RJ27 ESTOP1_A ESTOP1_B 0.1',
          'RJ19 ESTOP2_A Net__J13_Pin_1 0.1', 'RJ28 ESTOP2_A TOMCO_AUX5_AU 0.1',
          'VTOMCO Net__J13_Pin_1 TOMCO_GND 5', 'RTOMCOGND TOMCO_GND 0 .01',
          'VCOIL coil 0 12', 'RCOIL coil Net__J25_In 100', 'RCOIL2 Net__J25_Ext 0 1',
          'VMRI MRI_SIG MRI_GND 0', 'RMRILEAK MRI_GND 0 1Meg']      # MRI TR input idle (a 1 Tohm floating return made the solver chatter)
    # MCU
    def src(node, pts, r=50):
        return ['V%s_i %s_i 0 %s' % (node, node, pwl(pts)), 'RMCU_%s %s_i %s %d' % (node, node, node, r)]
    KICK0 = float(sys.argv[sys.argv.index('--kick0') + 1]) if '--kick0' in sys.argv else 5e-3
    L += src('WD', kicks(T_END, start=KICK0)) + src('Out', out_pts) + src('CONFIG_VALID', [(0, 0), (OFF + 6e-3, 0), (OFF + 6e-3 + 5e-9, 3.3)])
    L += src('PA_PWR_REQ', [(0, 0), (OFF - 1e-3, 0), (OFF - 1e-3 + 5e-9, 3.3)])
    L += src('DAC_CS_N', cs) + src('SPI2_SCK', sck) + src('SPI2_MOSI', mosi)
    L += src('ADC_CS_N', [(0, 3.3)]) + src('DAC_LDAC_N', [(0, 3.3)])
    L += src('GAIN_J1_REQ', [(0, 0)]) + src('GAIN_J2_REQ', [(0, 0)])
    # AWG gate, Tomco, coupler
    L += ['VGATEI gi_i 0 ' + pwl(gate), 'RAWG gi_i TXgateIn 50']
    gcond = '1' if sc.get('stuck') else 'if(V(TXgateOut)>2.5,1,0)'
    L += ['BG1 g1 0 V=if(V(TOMCO_SHUTDOWN_N)>2.5,%s,0)' % gcond,
          'BG2 g2 0 V=min(V(g1),delay(V(g1),{TRISE}))', 'BG3 g3 0 V=max(V(g2),delay(V(g2),0.5u))',
          'RGF g3 gf 68', 'CGF gf 0 1n',
          'BEMF emf 0 V=V(gf)*2*sqrt(2*{PL}*50)*sin(2*pi*{FR}*time)',
          'RSRC emf RF_AMP_IN 50',
          'BJ1 j1e 0 V=0.01*V(emf)', 'RJ1S j1e RF_J1 50',
          'BJ2 j2e 0 V=0.02*(V(RF_AMP_IN)-V(emf)/2)', 'RJ2S j2e RF_J2 50',
          'RDUM DUM_LOAD 0 50']
    # transducer network, scaled in frequency (same matched load at every frequency)
    fs = 1 / s
    tf_open = sc['fault_open'] + OFF if sc.get('fault_open') else None
    tf_short = sc['fault_short'] + OFF if sc.get('fault_short') else None
    L += ['ROPEN Net__D4_A1 trx2 R=%s' % ('1m+1e9*u(time-%g)' % tf_open if tf_open else '1m'),
          'LSER trx2 nl %.6gu Rser=0.1' % (15.8312 * fs), 'CSH nl 0 %.6gn' % (1.18305 * fs), 'CTR0 nl 0 %.6gn' % (2.0 * fs),
          'RMOT nl nm1 99.4718', 'LMOT nm1 nm2 %.6gu' % (253.303 * fs), 'CMOT nm2 0 %.6gn' % (0.4 * fs),
          'RFAULT Net__D4_A1 0 R=%s' % ('1e12-(1e12-0.05)*u(time-%g)' % tf_short if tf_short else '1e12')]
    # measurements
    save = ['RF_AMP_IN', 'Net__D4_A1', 'nl', 'RF_J1', 'RF_J2', 'RF_CMP', 'RF2_CMP', 'V_OV_HI', 'V_OV_LO', 'OV_TRIP', 'OV1_TRIP', 'OV2_TRIP', 'OV_OK', 'Blanking',
            'ARMED', 'CLEAR_N', 'PWR5_OK', 'WD_OK', 'STOP_N', 'TXgateIn', 'TXgateOut', 'SER_ON_FB_N', 'SHT_ON_FB_N', 'TRX_CUT_OK', 'V3V3', 'V5', 'V6V5', 'V12',
            'TOMCO_SHUTDOWN_N', 'DAC_J1_HI', 'DAC_J1_LO', 'VBIAS_RF', 'RF_PRESENT', 'CONFIG_OK', 'HW_SUPPLY_OK', 'SER_G', 'SER_SRC', 'SHT_G', 'SHT_SRC', 'DUM_G', 'DUM_SRC',
            'Net__J25_In', 'emf', 'gf']
    star_nodes = [v[1] for v in remap.values()]
    L += ['.save ' + ' '.join('V(%s)' % n for n in save + [n for n in star_nodes if n.startswith(('P_SER_G_Q', 'P_SHT_G_Q', 'P_DUM_G_Q', 'P_SER_SRC_Q', 'P_SHT_SRC_Q', 'P_DUM_SRC_Q'))])]
    L += ['.meas tran vds_ser MAX abs(V(RF_AMP_IN)-V(SER_SRC))', '.meas tran vds_ser2 MAX abs(V(Net__D4_A1)-V(SER_SRC))', '.meas tran vtrx MAX abs(V(Net__D4_A1))',
          '.meas tran vnl MAX abs(V(nl))', '.meas tran vamp MAX abs(V(RF_AMP_IN))',
          '.meas tran vgs_ser_max MAX V(SER_G)-V(SER_SRC)', '.meas tran vgs_sht_max MAX V(SHT_G)-V(SHT_SRC)', '.meas tran vgs_dum_max MAX V(DUM_G)-V(DUM_SRC)',
          '.meas tran t_pwr5 WHEN V(PWR5_OK)=2.5 RISE=1', '.meas tran t_wdok WHEN V(WD_OK)=2.5 RISE=1', '.meas tran t_clear WHEN V(CLEAR_N)=2.5 RISE=1',
          '.meas tran t_armed WHEN V(ARMED)=2.5 RISE=1', '.meas tran t_blank_on WHEN V(Blanking)=2.5 RISE=1', '.meas tran t_blank_off WHEN V(Blanking)=2.5 FALL=1',
          '.meas tran t_ovtrip WHEN V(OV_TRIP)=2.5 RISE=1', '.meas tran v33min MIN V(V3V3) FROM=%g TO=%g' % (OFF, T_END), '.meas tran v5min MIN V(V5) FROM=%g TO=%g' % (OFF, T_END),
          '.meas tran vhi1 MAX V(V_OV_HI) FROM=%g TO=%g' % (OFF + 4e-3, OFF + 7e-3) + '', '.meas tran vlo1 MIN V(V_OV_LO) FROM=%g TO=%g' % (OFF + 4e-3, OFF + 7e-3) + '']
    if '--saveall' in sys.argv:
        L = [l for l in L if not l.startswith('.save')]
    drop = sys.argv[sys.argv.index('--drop') + 1].split(',') if '--drop' in sys.argv else []
    L = [l for l in L if not any(l.startswith(d) for d in drop)]
    if drop:
        L += ['RFLOAT%d %s 0 1G' % (i, n) for i, n in enumerate(['SER_SRC', 'SHT_SRC', 'DUM_SRC', 'SER_VH', 'SHT_VH', 'DUM_VH', 'SER_G', 'SHT_G', 'DUM_G', 'Net__D4_A1', 'RF_AMP_IN'])]
    L += ['.tran 0 %g 0 %g uic' % (T_END, tmax), '.end']
    return '\n'.join(L) + '\n'


if __name__ == '__main__':
    # parts_bench.lib: parts.lib with the accelerated watchdog window
    print(crit_parasitics(), 'critical-net parasitic capacitors')
    pl = (D / 'parts.lib').read_text()
    pl = pl.replace('TRST=10m', 'TRST={TRSTW}')
    pl = re.sub(r'(?m)^(RTIE\d+ \S+ \S+) 1u$', r'\1 1m', pl)      # 1 uohm tie resistors make the matrix stiff; 1 mohm is equivalent here
    (D / 'parts_bench.lib').write_text(pl)
    names = []
    for f in FREQS:
        for n in SCEN:
            fn = 'bench_%s_%dk.net' % (n, f / 1e3)
            BANCS.mkdir(parents=True, exist_ok=True)
            (BANCS / fn).write_text(bench(n, f))
            names.append(fn)
    print(len(names), 'benches written')
    if '--run' in sys.argv:
        name = sys.argv[sys.argv.index('--run') + 1]
        r = subprocess.run([LT, '-b', str((BANCS / name).resolve())], capture_output=True, text=True)
        print('LTspice exit', r.returncode)
