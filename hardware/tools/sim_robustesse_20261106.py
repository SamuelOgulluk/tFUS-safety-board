"""Robustesse de la voie rapide RF (J1) : comportement nominal, pic au demarrage, bruit, tolerances.

Modele LTspice de la chaine reelle (valeurs lues dans la netlist KiCad du 6 novembre 2026) :
RF_J1 -> C40 -> R11 -> RF_SENSE_BIASED (R12 vers VBIAS_RF) -> U12 OPA810 (gain 1 ou 10,09 par U77)
-> R10 -> RF_CMP -> comparateurs U13 (TLV3502, modele TLV3501 TI de remplacement) contre V_OV_HI / V_OV_LO.
J2 a la meme topologie (R60/R61/U32/R62/U33) : on simule J1.

Usage : python sim_robustesse_20261106.py <etape> ; etapes : ac, cw, overshoot, noise, glitch, power, all
"""
import json, math, sys
from pathlib import Path
import numpy as np

ROOT = Path('.')
sys.path.insert(0, str(ROOT / 'hardware/tools'))
from spice_raw import read as read_raw
from run_ltspice_20261103 import run as run_spice

OUT = ROOT / 'hardware/simulation/ltspice/robustesse_20261106'
OUT.mkdir(parents=True, exist_ok=True)
MOD = (ROOT / 'hardware/simulation/ltspice/chain_20261103/models').as_posix()

# Profil d'etalonnage d'exemple du firmware (valeurs de banc, NON qualifiees) : firmware/stm32f401/profiles/bench_example.json
PROFILE = dict(bias=1.25, hi_offset=1.282619441, lo_offset=0.075849256, slope=0.456612521, dac_fs=2.5,
               fast_min=[0.0800, 0.805], fast_error=0.015, f=517e3)
C_COUPLER = 0.1          # V crete au niveau de J1 par racine de watt (100 W -> 1 V crete, +10 dBm en 50 ohms)
RS, R6 = 50.0, 75.0      # source 50 ohms ; charge R6 = 75 ohms a la masse sur RF_J1
CIN_CMP = 12e-12         # capacite des quatre entrees comparateurs + piste, estimee
TRIP_V = 2.5             # sortie comparateur consideree comme un declenchement (LVC32 a 3,3 V : VIH ~ 2 V)


def thresholds(p_lim_w, g, prof=PROFILE):
    """Seuils calcules comme firmware/stm32f401/src/safety_core.c (thresholds())."""
    a = prof['fast_min'][g] * math.sqrt(p_lim_w) - prof['fast_error']
    hi, lo = prof['bias'] + a, prof['bias'] - a
    vh = (hi - prof['hi_offset']) / prof['slope']
    vl = (lo - prof['lo_offset']) / prof['slope']
    nh = vh / prof['dac_fs'] * 65536.0
    nl = vl / prof['dac_fs'] * 65536.0
    h = int(nh)
    l = int(nl)
    if l < nl:
        l += 1
    vdac_h = h / 65536.0 * prof['dac_fs']
    vdac_l = l / 65536.0 * prof['dac_fs']
    return dict(a=a, hi=prof['hi_offset'] + prof['slope'] * vdac_h, lo=prof['lo_offset'] + prof['slope'] * vdac_l,
                vdac_h=vdac_h, vdac_l=vdac_l, g=g, ok=0 <= vh <= prof['dac_fs'] and 0 <= vl <= prof['dac_fs'])


def deck(name, src_expr, tend, g=0, vdac_h=0.0, vdac_l=0.0, ac=False, extra='', tstep='2n', rbuf=None, tol=None, ccmp=CIN_CMP):
    """Netlist de la chaine. src_expr : expression LTspice de la f.e.m. de la source 50 ohms (en volts, fonction de time)."""
    t = dict(R11=2.49e3, R12=10e3, R13=10e3, R14=10e3, R154=9.09e3, R155=1e3, R10=560.0, C40=100e-9,
             R109=1.78e3, R110=30.1e3, R15=2e3, R111=30.1e3, R112=1.78e3, R16=2e3, REF=2.5, V5=4.99647)
    if tol:
        t.update(tol)
    vsel = 3.3 if g else 0.0
    s = [f'* {name} - robustesse voie rapide J1 (netlist 6 nov. 2026)',
         f'.include {MOD}/OPA810_LT.lib', f'.include {MOD}/TLV3501_LT.lib', f'.include {MOD}/functional_20261103.lib',
         f'V5 V5i 0 {t["V5"]}', 'R5s V5i V5 0.05', 'C5a V5 0 10u', 'C5b V5 0 100n',
         f'VREF ref0 0 {t["REF"]}', 'RREF ref0 HW_REF2V5 2', 'C97 HW_REF2V5 0 1u']
    if ac:
        s.append('VIN src 0 AC 1')
    else:
        s.append(f'BSRC src 0 V={src_expr}')
    s += [f'RS src RF_J1 {RS}', f'R6 RF_J1 0 {R6}',
          f'C40 RF_J1 N40 {t["C40"]}', f'R11 N40 RF_SENSE_BIASED {t["R11"]}', f'R12 RF_SENSE_BIASED VBIAS_RF {t["R12"]}',
          f'R13 HW_REF2V5 VBIAS_RF {t["R13"]}', f'R14 VBIAS_RF 0 {t["R14"]}', 'C41 VBIAS_RF 0 100n', 'C42 VBIAS_RF 0 1u',
          'XU12 RF_SENSE_BIASED NINV RF_BUF V5 0 OPA810_OPA810', f'R154 NINV RF_BUF {t["R154"]}', f'R155 NINV D1 {t["R155"]}',
          f'VSEL SEL 0 {vsel}', 'XU77A SEL VBIAS_RF RF_BUF D1 V5 0 SIM_TMUX',
          f'R10 RF_BUF RF_CMP {rbuf if rbuf else t["R10"]}', f'CCMP RF_CMP 0 {ccmp}',
          f'VDH DAC_HI 0 {vdac_h}', f'VDL DAC_LO 0 {vdac_l}', 'RDH DAC_HI DHI 1', 'RDL DAC_LO DLO 1',
          f'R109 HW_REF2V5 V_OV_HI {t["R109"]}', f'R110 V_OV_HI 0 {t["R110"]}', f'R15 DHI V_OV_HI {t["R15"]}', 'C47 V_OV_HI 0 1n',
          'R42 V_OV_HI ADCH 1k', 'CADCH ADCH 0 20p',
          f'R111 HW_REF2V5 V_OV_LO {t["R111"]}', f'R112 V_OV_LO 0 {t["R112"]}', f'R16 DLO V_OV_LO {t["R16"]}', 'C48 V_OV_LO 0 1n',
          'R43 V_OV_LO ADCL 1k', 'CADCL ADCL 0 20p',
          'XU13A RF_CMP V_OV_HI V5 0 OUTA SIM_TLV', 'XU13B V_OV_LO RF_CMP V5 0 OUTB SIM_TLV',
          'RLA OUTA 0 100k', 'CLA OUTA 0 5p', 'RLB OUTB 0 100k', 'CLB OUTB 0 5p']
    s.append(extra)
    if ac:
        s.append('.ac dec 60 1k 300Meg')
    else:
        s.append(f'.tran 0 {tend:.9g} 0 {tstep}')
    if not ac:
        s.append('.save V(rf_cmp) V(rf_buf) V(outa) V(outb) V(v_ov_hi) V(v_ov_lo) V(rf_j1) V(vbias_rf)')
    s.append('.options plotwinsize=0 numdgt=7')
    s.append('.end')
    return '\n'.join(s) + '\n'


def run_deck(name, **kw):
    path = OUT / f'{name}.cir'
    path.write_text(deck(name, **kw), encoding='utf8')
    r = run_spice(path, timeout=900)
    if not r['completed']:
        raise RuntimeError(f'{name}: {r}')
    d = read_raw_any(path.with_suffix('.raw'))
    for ext in ('.raw', '.op.raw', '.log'):
        try:
            path.with_suffix(ext).unlink()
        except OSError:
            pass
    try:
        path.unlink()
    except OSError:
        pass
    return d, r


def read_ac(path):
    """Lecteur minimal d'un .raw AC de LTspice (valeurs complexes)."""
    import re
    b = Path(path).read_bytes()
    enc = 'utf-16le' if b[:2] == b'T\x00' else 'cp1252'
    mark = 'Binary:\n'.encode(enc)
    idx = b.find(mark)
    head = b[:idx].decode(enc)
    nv = int(re.search(r'No. Variables:\s*(\d+)', head)[1])
    npnt = int(re.search(r'No. Points:\s*(\d+)', head)[1])
    names = re.findall(r'^\s*\d+\s+(\S+)\s+\S+', head.split('Variables:')[-1], re.M)
    a = np.frombuffer(b, dtype='<c16', count=nv * npnt, offset=idx + len(mark)).reshape(npnt, nv)
    d = {'freq': a[:, 0].real}
    d.update({n.lower(): a[:, i] for i, n in enumerate(names[1:], start=1)})
    return d


def read_raw_any(p):
    if str(p).endswith('.raw') and Path(p).stem.startswith('ac_'):
        return read_ac(p)
    return read_raw(p)


def vsrc_for_cmp_amplitude(a_cmp, g):
    """Amplitude de la source (f.e.m.) pour obtenir ~a_cmp volts crete sur RF_CMP, avec le gain nominal de la chaine."""
    gain = 10.09 if g else 1.0
    att = 10e3 / (10e3 + 2.49e3)
    vj1 = a_cmp / (att * gain)
    return vj1 * (RS + R6) / R6


def cw_expr(vs_amp, f=PROFILE['f'], phase=0.0):
    return f'{vs_amp:.9g}*sin(2*pi*{f:.9g}*time+{phase:.9g})'


def trips(d, t_from=0.0):
    t = d['time']
    m = t >= t_from
    a = d['v(outa)'][m]
    b = d['v(outb)'][m]
    return bool((a > TRIP_V).any()), bool((b > TRIP_V).any()), t[m]


RES = {}


def measure_cw(name, p_lim, g, level, tend=60e-6, phase=0.0, **kw):
    """CW a `level` x amplitude limite (level=1 -> amplitude exactement egale a la consigne fast_min*sqrt(P) sur RF_CMP)."""
    th = thresholds(p_lim, g)
    a_lim = PROFILE['fast_min'][g] * math.sqrt(p_lim)
    vs = vsrc_for_cmp_amplitude(level * a_lim, g)
    d, r = run_deck(name, src_expr=cw_expr(vs, phase=phase), tend=tend, g=g, vdac_h=th['vdac_h'], vdac_l=th['vdac_l'], **kw)
    t = d['time']
    m = t > tend * 0.5
    x = d['v(rf_cmp)'][m]
    ta, tb, _ = trips(d, 0.0)
    return dict(p_lim=p_lim, g=g, level=level, hi=float(d['v(v_ov_hi)'][-1]), lo=float(d['v(v_ov_lo)'][-1]),
                vmax=float(x.max()), vmin=float(x.min()), trip_hi=ta, trip_lo=tb,
                margin_hi_mv=1000 * (float(d['v(v_ov_hi)'][-1]) - float(x.max())),
                margin_lo_mv=1000 * (float(x.min()) - float(d['v(v_ov_lo)'][-1])))


def step_cw():
    out = []
    for p_lim, g in ((100.0, 0), (1.0, 1), (10.0, 0), (0.1, 1)):
        for lv in (0.80, 0.90, 0.95, 0.98, 1.00, 1.02, 1.05, 1.10):
            r = measure_cw(f'cw_{g}_{p_lim:g}W_{int(lv * 100)}', p_lim, g, lv)
            out.append(r)
            print(f"P_lim={p_lim:g} W g={g} niveau {lv:.2f}: pic {r['vmax']:.4f} V (seuil haut {r['hi']:.4f}) marge {r['margin_hi_mv']:+.1f} mV, creux {r['vmin']:.4f} (seuil bas {r['lo']:.4f}) marge {r['margin_lo_mv']:+.1f} mV, declenche haut={r['trip_hi']} bas={r['trip_lo']}", flush=True)
    RES['cw'] = out
    return out


def env_expr(vs_amp, os_frac, t_peak, t0=10e-6, f=PROFILE['f'], phase=0.0):
    """Enveloppe d'amplitude = reponse indicielle du 2e ordre : depassement os_frac atteint au temps t_peak apres t0.
    Le pic d'enveloppe vaut donc (1 + os_frac) x l'amplitude etablie."""
    zeta = -math.log(os_frac) / math.sqrt(math.pi ** 2 + math.log(os_frac) ** 2)
    wd = math.pi / t_peak
    wn = wd / math.sqrt(1 - zeta ** 2)
    k = zeta / math.sqrt(1 - zeta ** 2)
    e = (f'(1-exp(-{zeta * wn:.9g}*(time-{t0:.9g}))*(cos({wd:.9g}*(time-{t0:.9g}))+{k:.9g}*sin({wd:.9g}*(time-{t0:.9g}))))')
    return f'if(time<{t0:.9g},0,{vs_amp:.9g}*{e}*sin(2*pi*{f:.9g}*time+{phase:.9g}))'


def step_overshoot(xs=(0.80, 0.90, 0.95)):
    """Pic de puissance au demarrage : depassement d'enveloppe (en % de l'amplitude etablie) qui declenche, pour un point de
    fonctionnement place a la fraction x du seuil. P_lim = 100 W (gamme 0). Reference statique : os_crit = 1/x - 1."""
    p_lim, g = 100.0, 0
    th = thresholds(p_lim, g)
    out = []
    for x in xs:
        for t_peak in (1e-6, 3e-6, 10e-6, 30e-6):
            for phase in (0.0, math.pi / 2):
                crit = None
                for os_frac in (0.02, 0.05, 0.08, 0.10, 0.12, 0.15, 0.20, 0.25, 0.30, 0.40):
                    vs = vsrc_for_cmp_amplitude(x * th['a'], g)
                    tend = 10e-6 + 4 * t_peak + 12e-6
                    d, r = run_deck(f'ov_{int(x * 100)}_{int(t_peak * 1e6)}_{int(phase * 10)}_{int(os_frac * 100)}',
                                    src_expr=env_expr(vs, os_frac, t_peak, phase=phase), tend=tend, g=g, vdac_h=th['vdac_h'], vdac_l=th['vdac_l'])
                    ta, tb, _ = trips(d)
                    if ta or tb:
                        crit = os_frac
                        break
                static = 1.0 / x - 1.0
                out.append(dict(x=x, t_peak_us=t_peak * 1e6, phase=phase, os_trip=crit, os_static=static))
                print(f'x={x:.2f} t_pic={t_peak * 1e6:.0f} us phase={math.degrees(phase):.0f} deg : premier depassement qui declenche = {crit} (statique {static:.3f})', flush=True)
    RES['overshoot'] = out
    return out


def trap(amp, t_start, width, tr=1e-9):
    """Impulsion trapezoidale (expression LTspice) d'amplitude amp, largeur a mi-hauteur ~ width."""
    t1, t2 = t_start, t_start + width
    return (f'({amp:.9g})*(min(max((time-{t1:.9g})/{tr:.9g},0),1)-min(max((time-{t2:.9g})/{tr:.9g},0),1))')


def deck_inject(name, target, pulse_expr, src_expr, tend, g, th, tstep='1n'):
    """Netlist avec une impulsion injectee : target = rf_cmp | seuil_haut | entree_rf | alim5v | ref2v5."""
    txt = deck(name, src_expr=(src_expr + ('+' + pulse_expr if target == 'entree_rf' else '')), tend=tend, g=g,
               vdac_h=th['vdac_h'], vdac_l=th['vdac_l'], tstep=tstep)
    if target == 'rf_cmp':
        txt = txt.replace('R10 RF_BUF RF_CMP 560.0', 'R10 RF_BUF RF_CMPX 560.0')
        txt = txt.replace('CCMP RF_CMP 0', f'BGL RF_CMP RF_CMPX V={pulse_expr}\nCCMP RF_CMP 0')
    elif target == 'seuil_haut':
        txt = txt.replace(f'VDH DAC_HI 0 {th["vdac_h"]}', f'BDH DAC_HI 0 V={th["vdac_h"]:.9g}+({pulse_expr})')
    elif target == 'alim5v':
        txt = txt.replace('V5 V5i 0 4.99647', f'BV5 V5i 0 V=4.99647+({pulse_expr})')
    elif target == 'ref2v5':
        txt = txt.replace('VREF ref0 0 2.5', f'BREF ref0 0 V=2.5+({pulse_expr})')
    return txt


def run_text(name, txt):
    path = OUT / f'{name}.cir'
    path.write_text(txt, encoding='utf8')
    r = run_spice(path, timeout=900)
    if not r['completed']:
        raise RuntimeError(f'{name}: {r}')
    d = read_raw(path.with_suffix('.raw'))
    for ext in ('.raw', '.op.raw', '.log'):
        try:
            path.with_suffix(ext).unlink()
        except OSError:
            pass
    try:
        path.unlink()
    except OSError:
        pass
    return d


def step_glitch(targets=('rf_cmp', 'seuil_haut', 'entree_rf', 'alim5v', 'ref2v5')):
    """Impulsions parasites : amplitude minimale qui declenche, selon le point d'injection et la largeur.
    RF a x = 0,80 et 0,90 du seuil (P_lim = 100 W, gamme 0), impulsion posee au sommet de la sinusoide.
    Le signe est choisi pour reduire la marge (positif sur RF_CMP/entree, negatif sur le seuil, la masse logique ou l'alim)."""
    p_lim, g = 100.0, 0
    th = thresholds(p_lim, g)
    f = PROFILE['f']
    t_peak = 20.25 / f
    tend = t_peak + 3e-6
    out = []
    amps = (0.01, 0.03, 0.1, 0.3, 1.0, 3.0)
    for target in targets:
        sign = -1.0 if target in ('seuil_haut', 'alim5v', 'ref2v5') else 1.0
        for x in (0.90,):
            vs = vsrc_for_cmp_amplitude(x * th['a'], g)
            base = cw_expr(vs)
            for width in (2e-9, 20e-9, 200e-9):
                first = None
                for amp in amps:
                    pe = trap(sign * amp, t_peak - width / 2, width)
                    d = run_text(f'gl_{target}_{int(x * 100)}_{int(width * 1e9)}_{int(amp * 1000)}',
                                 deck_inject('gl', target, pe, base, tend, g, th))
                    ta, tb, _ = trips(d, t_peak - 1e-6)
                    if ta or tb:
                        first = amp
                        break
                out.append(dict(point=target, x=x, largeur_ns=width * 1e9, amp_min_v=first))
                print(f'{target:11s} x={x:.2f} largeur {width * 1e9:5.0f} ns : amplitude minimale qui declenche = {first} V', flush=True)
    RES['glitch'] = out
    return out


def step_noise_ac():
    """Bruit propre de la chaine (analyse .noise) : tension efficace sur RF_CMP, bande 10 Hz - 100 MHz, deux gammes."""
    out = []
    for g in (0, 1):
        txt = deck(f'ac_noise_g{g}', src_expr='0', tend=0, g=g, ac=True)
        txt = txt.replace('.ac dec 60 1k 300Meg', '.noise V(rf_cmp) VIN dec 40 10 100Meg\n.meas noise vn_rms INTEG V(onoise)')
        path = OUT / f'noise_g{g}.cir'
        path.write_text(txt, encoding='utf8')
        r = run_spice(path, timeout=300)
        log = path.with_suffix('.log')
        vn = r['measurements'].get('vn_rms')
        out.append(dict(g=g, vn_rms_v=vn, ok=r['completed']))
        print(f'gamme g={g} : bruit propre sur RF_CMP (10 Hz - 100 MHz) = {vn}', flush=True)
        for ext in ('.raw', '.op.raw', '.log'):
            try:
                path.with_suffix(ext).unlink()
            except OSError:
                pass
        try:
            path.unlink()
        except OSError:
            pass
    RES['noise_ac'] = out
    return out


def step_power():
    """Mise sous tension : rampe 5 V, reference 2,5 V, DAC a 0 V ou a mi-echelle ; sorties comparateurs (non armee)."""
    out = []
    for ramp in (0.2e-3, 1e-3, 5e-3):
        for dac in (0.0, 1.25):
            tend = 4 * ramp + 8e-3
            txt = deck('pw', src_expr='0', tend=tend, g=0, vdac_h=dac, vdac_l=dac, tstep='2u')
            txt = txt.replace('V5 V5i 0 4.99647', f'V5 V5i 0 PWL(0 0 {ramp:.9g} 4.99647)')
            txt = txt.replace('VREF ref0 0 2.5', f'VREF ref0 0 PWL(0 0 {ramp * 0.5:.9g} 0 {ramp * 1.5:.9g} 2.5)')
            txt = txt.replace(f'VDH DAC_HI 0 {dac}', f'VDH DAC_HI 0 PWL(0 0 {ramp * 2:.9g} {dac})')
            txt = txt.replace(f'VDL DAC_LO 0 {dac}', f'VDL DAC_LO 0 PWL(0 0 {ramp * 2:.9g} {dac})')
            d = run_text(f'pw_{int(ramp * 1e6)}_{int(dac * 100)}', txt)
            t = d['time']
            ta, tb, _ = trips(d)
            late = t > ramp * 3
            out.append(dict(rampe_ms=ramp * 1e3, dac_v=dac, sortie_haute_max=float(d['v(outa)'].max()), sortie_basse_max=float(d['v(outb)'].max()),
                            etat_final_a=float(d['v(outa)'][-1]), etat_final_b=float(d['v(outb)'][-1]), declenche_apres_rampe=bool(((d['v(outa)'][late] > TRIP_V) | (d['v(outb)'][late] > TRIP_V)).any())))
            print(f'rampe {ramp * 1e3:.1f} ms, DAC {dac} V : max sorties A/B = {out[-1]["sortie_haute_max"]:.2f}/{out[-1]["sortie_basse_max"]:.2f} V, etat final A/B = {out[-1]["etat_final_a"]:.2f}/{out[-1]["etat_final_b"]:.2f} V', flush=True)
    RES['power'] = out
    return out


def step_mc(n=20000, seed=7):
    """Monte-Carlo analytique sur les tolerances : decalage du point de declenchement (en % de puissance) par rapport a la consigne.
    On compare le niveau de declenchement reel au niveau calcule par le firmware (seuil place a fast_min*sqrt(P) - 15 mV)."""
    rng = np.random.default_rng(seed)
    out = {}
    for label, rtol in (('resistances_1pct', 0.01), ('resistances_0p1pct', 0.001)):
        for p_lim, g in ((100.0, 0), (10.0, 0), (1.0, 1), (0.1, 1)):
            th = thresholds(p_lim, g)
            a_lim = PROFILE['fast_min'][g] * math.sqrt(p_lim)
            res = []
            for _ in range(n):
                u = lambda tol: 1 + rng.uniform(-tol, tol)
                R11, R12, R154, R155 = 2.49e3 * u(rtol), 10e3 * u(rtol), 9.09e3 * u(rtol), 1e3 * u(rtol)
                R13, R14 = 10e3 * u(rtol), 10e3 * u(rtol)
                ref = 2.5 * u(0.002) * (1 + rng.normal(0, 0.0005))
                # gain de la chaine (signal AC) : attenuation R12/(R11+R12) et gain 1 ou 1+R154/R155 ; Rs//R6 negligeable (coupleur etalonne)
                att = R12 / (R11 + R12)
                gain = (1 + R154 / R155) if g else 1.0
                # reglage en usine : l'etalonnage fixe fast_min a la chaine nominale a 0,1 % pres ; ecart de chaine = tolerance seule
                chain = att * gain
                nom = (10e3 / 12.49e3) * (10.09 if g else 1.0)
                gain_ratio = chain / nom
                # seuils reels
                r109, r110, r15 = 1.78e3 * u(rtol), 30.1e3 * u(rtol), 2e3 * u(rtol)
                r111, r112, r16 = 30.1e3 * u(rtol), 1.78e3 * u(rtol), 2e3 * u(rtol)
                dac_err = rng.normal(0, 0.0015)  # DAC : offset+INL ~1,5 mV rms (hypothese)
                vdh = th['vdac_h'] + dac_err
                vdl = th['vdac_l'] + rng.normal(0, 0.0015)
                def thev(rref, rgnd, rdac, vdac):
                    gsum = 1 / rref + 1 / rgnd + 1 / rdac
                    return (ref / rref + vdac / rdac) / gsum
                hi = thev(r109, r110, r15, vdh) + rng.uniform(-0.005, 0.005)      # offset comparateur +-5 mV (hypothese)
                # V_OV_LO : r111 vers REF, r112 vers GND, r16 vers DAC
                gsum = 1 / r111 + 1 / r112 + 1 / r16
                lo = (ref / r111 + vdl / r16) / gsum + rng.uniform(-0.005, 0.005)
                # polarisation : R13/R14 depuis la reference ; la chaine active est suiveuse autour de bias_reel
                bias = ref * R14 / (R13 + R14) + rng.uniform(-0.003, 0.003)     # OPA810 : offset +-3 mV (hypothese)
                # amplitude de declenchement cote haut et bas, rapportee a l'amplitude de consigne a gain nominal
                a_hi = (hi - bias) / gain_ratio
                a_lo = (bias - lo) / gain_ratio
                a_trip = min(a_hi, a_lo)
                res.append((a_trip / a_lim) ** 2)
            res = np.array(res)
            out[f'{label}_{p_lim:g}W'] = dict(mediane=float(np.median(res)), p001=float(np.percentile(res, 0.1)), p999=float(np.percentile(res, 99.9)),
                                              min=float(res.min()), max=float(res.max()))
            print(f'{label} P_lim={p_lim:g} W : P_declenchement / P_consigne mediane {np.median(res):.3f}, 0,1 % {np.percentile(res, 0.1):.3f}, 99,9 % {np.percentile(res, 99.9):.3f}', flush=True)
    RES['mc'] = out
    return out


if __name__ == '__main__':
    step = sys.argv[1] if len(sys.argv) > 1 else 'cw'
    name = step.replace(':', '_').replace(',', '_')
    if step == 'cw':
        step_cw()
    elif step.startswith('overshoot'):
        step_overshoot(tuple(float(v) for v in step.split(':')[1].split(',')) if ':' in step else (0.80, 0.90, 0.95))
    elif step.startswith('glitch'):
        step_glitch(tuple(step.split(':')[1].split(',')) if ':' in step else ('rf_cmp', 'seuil_haut', 'entree_rf', 'alim5v', 'ref2v5'))
    elif step == 'noise':
        step_noise_ac()
    elif step == 'power':
        step_power()
    elif step == 'mc':
        step_mc()
    (OUT / f'resultats_{name}.json').write_text(json.dumps(RES, indent=1, default=float), encoding='utf8')
