"""Genere les images de la documentation : extrait de schema et position sur la carte pour chaque groupe."""
import sys, os, json, subprocess, pathlib, math
sys.path.insert(0, 'hardware/tools')
from kicad_edit import w, kids, get
sys.path.insert(0,'documentation/board_documentation/src')
from groups import G
ROOT = pathlib.Path('.').resolve()
W = pathlib.Path(__import__('tempfile').gettempdir()) / 'docwork'
IMG = ROOT / 'documentation/board_documentation/images'
(W / 'svg').mkdir(parents=True, exist_ok=True); IMG.mkdir(exist_ok=True)
K = 'C:/Program Files/KiCad/10.0/bin/kicad-cli.exe'
CH = 'C:/Program Files/Google/Chrome/Application/chrome.exe'
SVGNAME = {'board_safety': 'board_safety.svg', 'interlock': 'board_safety-SAFETY LOGIC _ SHUTDOWN.svg',
           'fast_detection': 'board_safety-FAST RF DETECTION.svg', 'rms_measurement': 'board_safety-ANALOG _ J1 A+B _ J2.svg',
           'monitoring_adc': 'board_safety-ADC MONITORING _ LOGGING.svg', 'interface_tomco': 'board_safety-TOMCO INTERFACE.svg',
           'transducer_cutoff': 'board_safety-TRANSDUCER CUT-OFF.svg', 'support_nucleo': 'board_safety-NUCLEO F401RE SUPPORT.svg'}

def shot(html, out, wpx, hpx):
    subprocess.run([CH, '--headless=new', '--no-sandbox', '--user-data-dir=' + str(W / 'chp'), '--hide-scrollbars', f'--screenshot={out}',
                    f'--window-size={int(wpx)},{int(hpx)}', 'file:///' + pathlib.Path(html).as_posix()], capture_output=True)

def main(only=None):
    if not (W / 'svg' / SVGNAME['interlock']).exists():
        subprocess.run([K, 'sch', 'export', 'svg', '-o', str(W / 'svg'), 'hardware/board_safety/board_safety.kicad_sch'], check=True, capture_output=True)
    pos = {}
    for sh in SVGNAME:
        r = w.parse(open(f'hardware/board_safety/{sh}.kicad_sch', encoding='utf8').read())
        d = {}
        for s in kids(r, 'symbol'):
            ref = [p for p in kids(s, 'property') if p[1] == 'Reference'][0][2]
            at = get(s, 'at')
            d.setdefault(str(ref), []).append((float(at[1]), float(at[2])))
        pos[sh] = d
    # PCB
    import pcbnew
    b = pcbnew.LoadBoard('hardware/board_safety/board_safety.kicad_pcb')
    mm = pcbnew.ToMM
    bb = b.GetBoardEdgesBoundingBox()
    ox, oy = mm(bb.GetX()), mm(bb.GetY())
    BW, BH = mm(bb.GetWidth()), mm(bb.GetHeight())
    fp = {}
    for f in b.GetFootprints():
        x = f.GetBoundingBox(False, False)
        fp[f.GetReference()] = (mm(x.GetX()), mm(x.GetY()), mm(x.GetRight()), mm(x.GetBottom()))
    pcbsvg = W / 'svg' / 'pcb.svg'
    subprocess.run([K, 'pcb', 'export', 'svg', '--layers', 'F.Cu,F.Silkscreen,Edge.Cuts', '--page-size-mode', '2', '--exclude-drawing-sheet', '-o', str(pcbsvg),
                    'hardware/board_safety/board_safety.kicad_pcb'], check=True, capture_output=True)
    meta = {}
    for g in G:
        if only and g['id'] not in only:
            continue
        # ---- schema (une vue par amas de symbols)
        pts = [p for r in g['refs'] for p in pos[g['sheet']].get(r, [])]
        if not pts:
            print('pas de position', g['id']); continue
        clusters = []
        for p in pts:
            for cl in clusters:
                if any(abs(p[0] - q[0]) < 55 and abs(p[1] - q[1]) < 45 for q in cl):
                    cl.append(p); break
            else:
                clusters.append([p])
        # fusion des amas qui se touchent
        merged = True
        while merged:
            merged = False
            for i in range(len(clusters)):
                for j in range(i + 1, len(clusters)):
                    if any(abs(p[0] - q[0]) < 55 and abs(p[1] - q[1]) < 45 for p in clusters[i] for q in clusters[j]):
                        clusters[i] += clusters.pop(j); merged = True; break
                if merged: break
        for old in IMG.glob(f'{g["id"]}_schema*.png'): old.unlink()
        svgp = W / 'svg' / SVGNAME[g['sheet']]
        head = open(svgp, encoding='utf8').read(800)
        import re as _re
        PW = float(_re.search(r'width="([\d.]+)mm"', head).group(1)); PH = float(_re.search(r'height="([\d.]+)mm"', head).group(1))
        clusters.sort(key=lambda cl: (min(p[1] for p in cl), min(p[0] for p in cl)))
        for k, cl in enumerate(clusters[:4]):
            x0, x1 = min(p[0] for p in cl) - 22, max(p[0] for p in cl) + 28
            y0, y1 = min(p[1] for p in cl) - 20, max(p[1] for p in cl) + 22
            x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, PW), min(y1, PH)
            wmm, hmm = x1 - x0, y1 - y0
            s_ = min(14.0, 1500 / wmm, 820 / hmm)
            html = W / f'{g["id"]}_s{k}.html'
            html.write_text(f"<html><body style='margin:0;background:#f5f4ef'><div style='width:{wmm*s_}px;height:{hmm*s_}px;overflow:hidden;position:relative'><img src='file:///{svgp.as_posix()}' style='position:absolute;left:{-x0*s_}px;top:{-y0*s_}px;width:{PW*s_}px'></div></body></html>")
            shot(html, IMG / f'{g["id"]}_schema{k}.png', wmm * s_, hmm * s_)
        # ---- carte
        boxes = [fp[r] for r in g['refs'] if r in fp]
        def overlay(sc, cx0, cy0, cw, ch):
            out = ''
            for (a, b_, c, d) in boxes:
                out += f"<div style='position:absolute;left:{(a-ox-cx0)*sc-2}px;top:{(b_-oy-cy0)*sc-2}px;width:{(c-a)*sc+4}px;height:{(d-b_)*sc+4}px;border:2px solid #e60000;background:rgba(255,0,0,.18);box-sizing:border-box'></div>"
            return out
        # vue d'ensemble
        sc = 5.0
        html = W / f'{g["id"]}_p1.html'
        html.write_text(f"<html><body style='margin:0;background:#fff'><div style='width:{BW*sc}px;height:{BH*sc}px;position:relative;overflow:hidden'><img src='file:///{pcbsvg.as_posix()}' style='position:absolute;left:0;top:0;width:{BW*sc}px'>{overlay(sc,0,0,BW,BH)}</div></body></html>")
        shot(html, IMG / f'{g["id"]}_carte.png', BW * sc, BH * sc)
        # zoom
        bx0 = min(b_[0] for b_ in boxes) - ox - 6; bx1 = max(b_[2] for b_ in boxes) - ox + 6
        by0 = min(b_[1] for b_ in boxes) - oy - 6; by1 = max(b_[3] for b_ in boxes) - oy + 6
        bx0, by0 = max(bx0, 0), max(by0, 0); bx1, by1 = min(bx1, BW), min(by1, BH)
        zw, zh = bx1 - bx0, by1 - by0
        sc2 = min(30.0, 900 / zw, 600 / zh)
        html = W / f'{g["id"]}_p2.html'
        html.write_text(f"<html><body style='margin:0;background:#fff'><div style='width:{zw*sc2}px;height:{zh*sc2}px;position:relative;overflow:hidden'><img src='file:///{pcbsvg.as_posix()}' style='position:absolute;left:{-bx0*sc2}px;top:{-by0*sc2}px;width:{BW*sc2}px'>{overlay(sc2,bx0,by0,zw,zh)}</div></body></html>")
        shot(html, IMG / f'{g["id"]}_zoom.png', zw * sc2, zh * sc2)
        meta[g['id']] = dict(bbox_mm=[round(bx0 + ox, 1), round(by0 + oy, 1), round(bx1 + ox, 1), round(by1 + oy, 1)])
        print(g['id'], 'ok', flush=True)
    json.dump(meta, open(W / 'img_meta.json', 'w'))

if __name__ == '__main__':
    main(sys.argv[1:] or None)
