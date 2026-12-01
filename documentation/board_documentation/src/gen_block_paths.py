"""System connections diagram (board, plugs and connected equipment) -> figures/block_paths.pdf (vector)."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

NL = chr(10)
RF, GATE, SHUT, USB, CON, MAINS = '#1a56db', '#c25e00', '#c0262b', '#6b7280', '#0b7a5a', '#6a2ed8'
fig, ax = plt.subplots(figsize=(6.3, 4.6))
ax.set_xlim(0, 160)
ax.set_ylim(0, 104)
ax.axis('off')


def box(x, y, w, h, title, sub=None, ec='#333333', fc='white', ts=6.4, ss=5.2):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='square,pad=0', fc=fc, ec=ec, lw=1.0))
    if sub:
        ax.text(x + w / 2, y + h - 3.2, title, ha='center', va='top', fontsize=ts, fontweight='bold')
        ax.text(x + w / 2, y + h - 8.5, sub, ha='center', va='top', fontsize=ss, color='#333333', linespacing=1.25)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha='center', va='center', fontsize=ts, fontweight='bold')


def line(pts, color, both=False, lw=1.1, arrow=True):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    if len(pts) > 2:
        ax.plot(xs[:-1], ys[:-1], color=color, lw=lw, solid_capstyle='butt')
    if arrow:
        ax.annotate('', xy=pts[-1], xytext=pts[-2], arrowprops=dict(arrowstyle='-|>', color=color, lw=lw, shrinkA=0, shrinkB=0, mutation_scale=6))
    else:
        ax.plot(xs[-2:], ys[-2:], color=color, lw=lw)
    if both:
        ax.annotate('', xy=pts[0], xytext=pts[1], arrowprops=dict(arrowstyle='-|>', color=color, lw=lw, shrinkA=0, shrinkB=0, mutation_scale=6))


def txt(x, y, s, color, ha='left', va='center', fs=5.0, bold=True):
    ax.text(x, y, s, ha=ha, va=va, fontsize=fs, color=color, fontweight='bold' if bold else 'normal', linespacing=1.2)


# equipment
box(2, 76, 30, 22, 'Generator (AWG)', 'RF output and' + NL + 'TX gate output', ec='#555555', fc='#f3f4f6')
box(38, 82, 14, 10, '-20 dB', None, ec=RF)
txt(45, 79.5, 'external attenuator' + NL + 'on the RF input', RF, ha='center', va='top', fs=4.2, bold=False)
box(62, 68, 54, 30, 'RF amplifier (RFPA)', 'Tomco BT00100-AlphaS-CW' + NL + 'RF IN, GATE, SHUTDOWN (DB25),' + NL + 'RF OUT, mains inlet', ec=RF, fc='#eef3fe')
box(126, 76, 32, 22, 'Transducer', 'matching network' + NL + 'and piezoelectric element', ec=RF, fc='#eef3fe')
box(84, 54, 24, 11, 'Coupler', '-40 dB', ec=RF, fc='white')
box(40, 24, 76, 26, 'RF Safety Board', 'Nucleo STM32 + safety logic' + NL + '+ transducer cut-off', ec=SHUT, fc='#fdeeee', ts=7.0, ss=5.4)
txt(78, 28, 'Also: 12 V input (J29, J4), e-stop loops (J18/J27, J19/J28), MRI TR input (J24)', SHUT, ha='center', fs=4.2, bold=False)
box(2, 28, 30, 14, 'Control PC', 'GUI + safety client', ec='#555555', fc='#f3f4f6')
box(126, 28, 32, 14, 'Dummy load', '50 ohm / 100 W', ec=RF, fc='white')
box(2, 1, 30, 13, 'Mains outlet', '110 to 240 V AC', ec=MAINS, fc='#f5f0ff', ss=4.8)
box(48, 1, 40, 13, 'External contactor', '2 poles, 12 V coil', ec=MAINS, fc='#f5f0ff', ss=4.8)

# RF chain: generator -> attenuator -> RFPA
line([(32, 87), (38, 87)], RF, arrow=False)
line([(52, 87), (62, 87)], RF)
txt(33, 94.5, 'RF (BNC) to RF IN', RF, fs=4.8)
# RFPA RF out -> coupler -> J21, J1, J2
line([(96, 68), (96, 65)], RF, arrow=False)
line([(88, 54), (88, 50)], RF)
txt(86.5, 52, 'J21', RF, ha='right', fs=4.8)
line([(98, 54), (98, 50)], RF)
txt(96.5, 52, 'J1', RF, ha='right', fs=4.8)
line([(104, 54), (104, 50)], RF)
txt(105.5, 52, 'J2', RF, fs=4.8)
txt(110, 59.5, 'J1 incident' + NL + 'J2 reflected' + NL + '(samples)', RF, fs=4.8)
# board outputs
line([(116, 44), (150, 44), (150, 76)], RF)
txt(124, 46.2, 'J22 BNC (RF out)', RF, fs=4.8)
line([(116, 35), (126, 35)], RF)
txt(122.5, 37.2, 'J23', RF, fs=4.8)
# gate (orange)
line([(24, 76), (24, 58), (50, 58), (50, 50)], GATE)
txt(26, 60.2, 'TX gate (BNC) to J6', GATE, fs=4.8)
line([(66, 50), (66, 68)], GATE)
txt(64.5, 59, 'J7 to GATE', GATE, ha='right', fs=4.8)
# shutdown (red)
line([(72, 50), (72, 68)], SHUT)
txt(73.5, 59, 'J13 DB25' + NL + 'SHUTDOWN', SHUT, fs=4.8)
# USB
line([(14, 76), (14, 42)], USB, both=True)
txt(16, 60, 'USB', USB, fs=4.8)
line([(32, 33), (40, 33)], USB, both=True)
txt(36, 35.4, 'USB', USB, ha='center', fs=4.8)
# contactor
line([(78, 24), (78, 14)], CON)
txt(80, 18, 'J25 SMA: dry contact', CON, fs=4.8)
line([(32, 7.5), (48, 7.5)], MAINS)
txt(40, 9.7, 'AC mains', MAINS, ha='center', fs=4.8)
line([(88, 7.5), (121, 7.5), (121, 76), (116, 76)], MAINS)
txt(123.5, 62, 'AC mains' + NL + 'to the RFPA', MAINS, fs=4.8)
fig.subplots_adjust(0, 0, 1, 1)
fig.savefig('documentation/board_documentation/figures/block_paths.pdf')
fig.savefig('documentation/board_documentation/figures/block_preview.png', dpi=170)
print('ok')
