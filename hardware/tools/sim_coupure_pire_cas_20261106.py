"""Etage de coupure transducteur : etude de pire cas avant fabrication (2026-11-06).

Reprend le modele de hardware/tools/sim_coupure_transducteur_20261104.py (modele ideal des commandes, MOSFET generique, transducteur fictif)
et le fait varier : charge inconnue, desaccord de frequence, tolerances des delais de commande (court-circuit
serie/derivation), reouverture de la voie (blanking qui remonte), perte d'alimentation.
Usage : python hardware/tools/sim_coupure_pire_cas_20261106.py <load|timing|enable|supply>
Les steps se lancent UN PAR UN (plusieurs LTspice en parallele se bloquent).
"""
import json, math, re, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import sim_coupure_transducteur_20261104 as S
from spice_raw import read as read_raw
from run_ltspice_20261103 import run as run_spice, ROOT

OUT = ROOT / 'hardware/simulation/ltspice/coupure_pire_cas_20261106'
OUT.mkdir(parents=True, exist_ok=True)
T0 = S.T0
RES = {}


def run_text(name, txt, timeout=900):
    path = OUT / f'{name}.cir'
    path.write_text(txt, encoding='utf8')
    r = run_spice(path, timeout=timeout)
    if not r['completed']:
        raise RuntimeError(f'{name}: {r}')
    d = read_raw(path.with_suffix('.raw'))
    return d, path


def clean(path):
    for ext in ('.raw', '.op.raw', '.log', '.cir'):
        try:
            path.with_suffix(ext).unlink()
        except OSError:
            pass


def common_metrics(d, tf):
    t = d['time']
    ug = np.arange(t[0], t[-1], 2e-9)
    g = {k: np.interp(ug, t, v) for k, v in d.items() if k != 'time' and v.shape == t.shape}
    w = ug >= tf - 10e-6
    vgs_s = g['v(g_s)'] - g['v(ssrc)']
    vgs_h = g['v(g_h)'] - g['v(hsrc)']
    itvs = g['i(dt1)']
    post = ug >= tf
    m = dict(
        pic_vds_A=round(float(np.max(np.abs((g['v(amp)'] - g['v(ssrc)'])[w]))), 1),
        pic_vds_B=round(float(np.max(np.abs((g['v(trx)'] - g['v(ssrc)'])[w]))), 1),
        pic_v_borne=round(float(np.max(np.abs(g['v(nl)'][w]))), 1),
        pic_v_ligne=round(float(np.max(np.abs(g['v(trx)'][w]))), 1),
        pic_id_serie=round(float(np.max(np.abs(g['id(m2)'][w]))), 2),
        pic_id_derivation=round(float(np.max(np.abs(g['id(m4)'][w]))), 2),
        pic_i_tvs_A=round(float(np.max(np.abs(itvs[w]))), 3),
        e_tvs_mJ=round(float(np.trapezoid(np.abs(itvs[post]) * np.abs(g['v(trx)'][post] - g['v(mid)'][post]) * 0 + np.abs(itvs[post]) * np.abs(g['v(trx)'][post]), ug[post])) * 1e3, 4),
        e_rdamp_mJ=round(float(np.trapezoid((g['i(rdamp)'] ** 2 * 4.7)[post], ug[post])) * 1e3, 4),
        overlap_ns=round(float(np.sum((vgs_s > 5.0) & (vgs_h > 5.0) & post) * 2e-9 * 1e9)),
    )
    return m, ug, g, vgs_s, vgs_h


def load_variants():
    """charge et frequence : (nom, remplacements texte sur la netlist, frequence)"""
    L0 = S.L_SER
    out = [('nominal', {}, S.F0)]
    for k in (1.0, 4.0):
        out.append((f'C0_{k:g}nF', {f'C0 nl 0 {S.C0:.6g}': f'C0 nl 0 {k * 1e-9:.6g}'}, S.F0))
    for k in (0.7, 1.3):
        out.append((f'Lser_x{k}', {f'Lser trx nl {L0:.6g} Rser=0.1': f'Lser trx nl {L0 * k:.6g} Rser=0.1'}, S.F0))
    out.append(('transducteur_debranche', {'Lser trx nl': '*Lser trx nl', 'Csh nl 0': 'Csh trx 0', 'C0 nl 0': '*C0 nl 0', 'Rm nl nm1': '*Rm nl nm1', 'Lmot nm1 nm2': '*Lmot nm1 nm2', 'Cmot nm2 0': 'Rnl nl 0 1G' + chr(10) + '*Cmot nm2 0'}, S.F0))
    out.append(('sortie_court_circuit', {'Lser trx nl': 'Rcab trx 0 0.05\n*Lser trx nl'}, S.F0))
    for f in (250e3, 1e6, 2e6):
        out.append((f'frequence_{int(f / 1e3)}kHz', {}, f))
    return out


def step_load():
    out = []
    for name, rep, f in load_variants():
        for ph in (0.5e-6, 1.5e-6):
            tf = T0 + ph
            txt = S.deck(f'load_{name}', t_fault=tf)
            if f != S.F0:
                txt = txt.replace(f'.param emf=', f'.param f0dummy=1\n.param emf=', 1).replace('SIN(0 {emf} {f} 0 0 0)', f'SIN(0 {{emf}} {f:.6g} 0 0 0)')
                txt = txt.replace(f'f={S.F0:.6g}', f'f={f:.6g}')
            for a, b in rep.items():
                if a not in txt:
                    print('ATTENTION remplacement absent', name, a)
                txt = txt.replace(a, b)
            d, path = run_text(f'ld_{name}_{int(ph * 1e9)}', txt)
            m, *_ = common_metrics(d, tf)
            m.update(cas=name, phase_ns=int(ph * 1e9), f_hz=f)
            out.append(m)
            clean(path)
            print(m, flush=True)
    RES['load'] = out


def tweak_timing(txt, rs, cs, rh, ch, drv_s, drv_h, th_s=1.65, th_h=1.65):
    txt = txt.replace('Rs1 blk n_s 1k', f'Rs1 blk n_s {rs}').replace('Cs1 n_s 0 330p', f'Cs1 n_s 0 {cs}')
    txt = txt.replace('Rh1 blkn n_h 1k', f'Rh1 blkn n_h {rh}').replace('Ch1 n_h 0 330p', f'Ch1 n_h 0 {ch}')
    txt = txt.replace('delay(V(cmds),75n)', f'delay(V(cmds),{drv_s}n)').replace('delay(V(cmdh),75n)', f'delay(V(cmdh),{drv_h}n)')
    txt = txt.replace('u(V(n_s)-1.65)', f'u(V(n_s)-{th_s})').replace('u(V(n_h)-1.65)', f'u(V(n_h)-{th_h})')
    return txt


CORNERS = {
    'nominal': dict(rs=1000, cs='330p', rh=1000, ch='330p', drv_s=75, drv_h=75),
    'serie_lent_der_rapide': dict(rs=1100, cs='363p', rh=900, ch='297p', drv_s=120, drv_h=50, th_s=1.4, th_h=1.9),
    'serie_rapide_der_lente': dict(rs=900, cs='297p', rh=1100, ch='363p', drv_s=50, drv_h=120, th_s=1.9, th_h=1.4),
    'tout_lent': dict(rs=1100, cs='363p', rh=1100, ch='363p', drv_s=120, drv_h=120),
    'tout_rapide': dict(rs=900, cs='297p', rh=900, ch='297p', drv_s=50, drv_h=50),
}


def step_timing():
    """coupure (blanking qui tombe) avec les extremes de tolerance"""
    out = []
    for name, kw in CORNERS.items():
        for ph in (0.5e-6, 1.5e-6):
            tf = T0 + ph
            txt = tweak_timing(S.deck('tim', t_fault=tf), **kw)
            d, path = run_text(f'tm_{name}_{int(ph * 1e9)}', txt)
            m, ug, g, vs, vh = common_metrics(d, tf)
            def first(mask):
                idx = np.where(mask & (ug >= tf))[0]
                return None if not len(idx) else round(float(ug[idx[0]] - tf) * 1e9)
            m.update(cas=name, phase_ns=int(ph * 1e9), t_ouv_serie_ns=first(vs < 5.0), t_ferm_der_ns=first(vh > 5.0))
            out.append(m); clean(path); print(m, flush=True)
    RES['timing'] = out


def step_enable():
    """reouverture : blanking qui REMONTE ; la serie se ferme (RC lent), la derivation doit etre ouverte AVANT"""
    out = []
    for name, kw in CORNERS.items():
        tr = 40e-6
        txt = tweak_timing(S.deck('en', t_fault=tr), **kw)
        txt = re.sub(r'Vblk blk 0 .*', f'Vblk blk 0 PWL(0 0 {tr:.9g} 0 {tr + 5e-9:.9g} 3.3)', txt)
        txt = txt.replace('.tran 0 ' + re.search(r'\.tran 0 ([\d.e+-]+)', txt).group(1), f'.tran 0 {tr + 20e-6:.9g}')
        d, path = run_text(f'en_{name}', txt)
        m, ug, g, vs, vh = common_metrics(d, tr)
        def first(mask):
            idx = np.where(mask & (ug >= tr))[0]
            return None if not len(idx) else round(float(ug[idx[0]] - tr) * 1e9)
        t_ser = first(vs > 5.0)
        # derivation ouverte = Vgs derivation retombe sous 5 V
        t_der = first(vh < 5.0)
        w = ug >= tr
        m.update(cas=name, t_ferm_serie_ns=t_ser, t_ouv_derivation_ns=t_der,
                 pic_i_derivation_A=round(float(np.max(np.abs(g['id(m4)'][w]))), 2),
                 pic_i_serie_A=round(float(np.max(np.abs(g['id(m2)'][w]))), 2))
        out.append(m); clean(path); print(m, flush=True)
    RES['enable'] = out


def step_supply():
    """perte des 15 V isoles pendant l'emission (pilotes sans alimentation) et perte du 3,3 V logique"""
    out = []
    tf = T0 + 0.5e-6
    for name in ('perte_15V_serie_et_derivation', 'perte_15V_pilotes_hiZ', 'perte_3V3_logique'):
        txt = S.deck('sup', t_fault=tf, fault=False)
        if name.startswith('perte_15V'):
            if name.endswith('hiZ'):
                txt = txt.replace('Rods gsi gd_s 2', f'Rods gsi gd_s R=2+1e9*u(time-{tf:.9g})').replace('Rodh ghi gd_h 2', f'Rodh ghi gd_h R=2+1e9*u(time-{tf:.9g})')
            txt = txt.replace('Bds gsi ssrc V=15*u(delay(V(cmds),75n)-1.65)', f'Bds gsi ssrc V=15*u(delay(V(cmds),75n)-1.65)*(time<{tf:.9g})')
            txt = txt.replace('Bdh ghi hsrc V=15*u(delay(V(cmdh),75n)-1.65)', f'Bdh ghi hsrc V=15*u(delay(V(cmdh),75n)-1.65)*(time<{tf:.9g})')
        else:
            txt = txt.replace('Vblk blk 0 PWL(0 3.3 1 3.3)', f'Vblk blk 0 PWL(0 3.3 {tf:.9g} 3.3 {tf + 5e-9:.9g} 0)')
        d, path = run_text(f'sp_{name}', txt)
        m, ug, g, vs, vh = common_metrics(d, tf)
        t_open = None
        idx = np.where((vs < 5.0) & (ug >= tf))[0]
        if len(idx):
            t_open = round(float(ug[idx[0]] - tf) * 1e6, 2)
        m.update(cas=name, t_ouverture_serie_us=t_open, vgs_serie_fin_V=round(float(vs[-1]), 2))
        out.append(m); clean(path); print(m, flush=True)
    RES['supply'] = out


if __name__ == '__main__':
    step = sys.argv[1]
    globals()['step_' + step]()
    (OUT / f'resultats_{step}.json').write_text(json.dumps(RES, indent=1, default=float, ensure_ascii=False), encoding='utf8')
