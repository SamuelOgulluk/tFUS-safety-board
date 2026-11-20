"""Capture d'une zone de la carte : python shot_pcb.py <pcb> <couches> x0 y0 x1 y1 <sortie.png> [px_par_mm]"""
import subprocess, sys, os, pathlib
pcb, layers, x0, y0, x1, y1, out = sys.argv[1], sys.argv[2], *map(float, sys.argv[3:7]), sys.argv[7]
s = float(sys.argv[8]) if len(sys.argv) > 8 else 14
K = 'C:/Program Files/KiCad/10.0/bin/kicad-cli.exe'
T = pathlib.Path(os.environ['TEMP']) / 'shots'
T.mkdir(exist_ok=True)
svg = T / 'z.svg'
subprocess.run([K, 'pcb', 'export', 'svg', '--layers', layers, '--page-size-mode', '2', '--exclude-drawing-sheet', '-o', str(svg), pcb], check=True, capture_output=True)
ox, oy, W = 20.975, 22.975, 247.9802
w, h = int((x1 - x0) * s), int((y1 - y0) * s)
html = T / 'z.html'
html.write_text(f"<html><body style='margin:0;background:#fff'><div style='width:{w}px;height:{h}px;overflow:hidden;position:relative'><img src='file:///{svg.as_posix()}' style='position:absolute;left:{-(x0 - ox) * s}px;top:{-(y0 - oy) * s}px;width:{W * s}px'></div></body></html>")
subprocess.run(['C:/Program Files/Google/Chrome/Application/chrome.exe', '--headless=new', '--no-sandbox', '--user-data-dir=' + str(T / 'chp'), '--hide-scrollbars', f'--screenshot={os.path.abspath(out)}', f'--window-size={w},{h}', 'file:///' + html.as_posix()], capture_output=True)
print(out)
