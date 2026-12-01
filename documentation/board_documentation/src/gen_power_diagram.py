"""Small block diagram of the 12 V input path -> figures/power_input.pdf (vector)."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

INK = '#1f3b5c'
GREY = '#eef1f5'
NL = chr(10)
fig, ax = plt.subplots(figsize=(6.3, 1.45))
ax.set_xlim(0, 160)
ax.set_ylim(0, 36)
ax.axis('off')


def box(x, y, w, h, lines, fc=GREY, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0,rounding_size=1.2', fc=fc, ec=INK, lw=0.8))
    ax.text(x + w / 2, y + h / 2, NL.join(lines), ha='center', va='center', fontsize=5.8, linespacing=1.15, fontweight='bold' if bold else 'normal')


def arrow(x0, y0, x1, y1):
    ax.annotate('', xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle='-|>', color=INK, lw=0.8, shrinkA=0, shrinkB=0, mutation_scale=6))


W, H = 27, 14
xs = [2 + i * 31.5 for i in range(5)]
y = 18
items = [(['12 V adapter'], 'white'), (['Jack J29'], GREY), (['POWER rocker', '(J32)'], GREY), (['+12V_IN', 'then F1'], GREY), (['Board'], 'white')]
for i, (t, fc) in enumerate(items):
    box(xs[i], y, W, H, t, fc=fc, bold=(i == 4))
    if i:
        arrow(xs[i - 1] + W, y + H / 2, xs[i], y + H / 2)
# J4: direct entry after the rocker
box(xs[2] + 5, 1, W + 8, 11, ['J4 screw terminal', '(bypasses the rocker)'], fc='white')
ax.plot([xs[2] + 5 + W + 8, xs[3] + W / 2], [6.5, 6.5], color=INK, lw=0.8)
arrow(xs[3] + W / 2, 6.5, xs[3] + W / 2, y)
fig.subplots_adjust(0, 0, 1, 1)
fig.savefig('documentation/board_documentation/figures/power_input.pdf')
fig.savefig('documentation/board_documentation/figures/power_preview.png', dpi=170)
print('ok')
