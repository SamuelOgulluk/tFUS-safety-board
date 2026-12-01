"""Block diagram of the two emergency-stop loops -> figures/estop_loops.pdf (vector)."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

INK = '#1f3b5c'
GREY = '#eef1f5'
NL = chr(10)
fig, ax = plt.subplots(figsize=(6.3, 2.5))
ax.set_xlim(0, 160)
ax.set_ylim(0, 64)
ax.axis('off')
FS = 5.8


def box(x, y, w, h, text, fc=GREY, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0,rounding_size=1.2', fc=fc, ec=INK, lw=0.8))
    ax.text(x + w / 2, y + h / 2, text, ha='center', va='center', fontsize=FS, linespacing=1.15, fontweight='bold' if bold else 'normal')


def arrow(x0, x1, y):
    ax.annotate('', xy=(x1, y), xytext=(x0, y), arrowprops=dict(arrowstyle='-|>', color=INK, lw=0.8, shrinkA=0, shrinkB=0, mutation_scale=6))


ax.text(1, 61, 'Channel 1: board stop bus', fontsize=6.2, fontweight='bold', color=INK, va='center')
ax.text(1, 29, 'Channel 2: amplifier SHUTDOWN', fontsize=6.2, fontweight='bold', color=INK, va='center')

W, H = 27, 15
xs = [2 + i * 31.5 for i in range(5)]
y1, y2 = 40, 11
c1 = [(['+3.3 V', 'R162'], 'white', False), (['J27 (M8)', 'EXT 1: external e-stop', 'or loop-back plug'], GREY, False),
      (['J18', 'lid e-stop', 'contact 1'], GREY, False), (['Sense node', '(R163, C163)'], GREY, False),
      (['U81 pulls', 'STOP_N low'], 'white', True)]
c2 = [(['Amplifier', 'aux 5 V', '(J13)'], 'white', False), (['J19', 'lid e-stop', 'contact 2'], GREY, False),
      (['J28 (M8)', 'EXT 2: external e-stop', 'or loop-back plug'], GREY, False), (['Relay U4', '(closed while', 'ARMED)'], GREY, False),
      (['Amplifier', 'SHUTDOWN', '(J13)'], 'white', True)]
for row, y in ((c1, y1), (c2, y2)):
    for i, (txt, fc, bd) in enumerate(row):
        box(xs[i], y, W, H, NL.join(txt), fc=fc, bold=bd)
        if i:
            arrow(xs[i - 1] + W, xs[i], y + H / 2)
ax.text(80, 3.5, 'An open element (button pressed, wire cut, plug missing) stops the board: this is the safe default.', ha='center', va='center', fontsize=5.4, color='#222222')
fig.subplots_adjust(0, 0, 1, 1)
fig.savefig('documentation/board_documentation/figures/estop_loops.pdf')
fig.savefig('documentation/board_documentation/figures/estop_preview.png', dpi=170)
print('ok')
