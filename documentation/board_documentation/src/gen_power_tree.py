"""Power tree diagram -> figures/power_tree.pdf (vector). Run from the project root."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

NL = chr(10)
PWR, FLT, MON = '#1f4e79', '#a61e1e', '#2e7d32'
fig, ax = plt.subplots(figsize=(5.4, 2.2))
ax.set_xlim(0, 161)
ax.set_ylim(0, 97)
ax.axis('off')


def box(x, y, w, h, title, sub, ec=PWR, fc='#eef3fa'):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='square,pad=0', fc=fc, ec=ec, lw=1.0))
    ax.text(x + w / 2, y + h * .66, title, ha='center', va='center', fontsize=6.8, fontweight='bold')
    ax.text(x + w / 2, y + h * .28, sub, ha='center', va='center', fontsize=5.6, color='#333333')


def arrow(pts, color=PWR, lw=1.2, ls='-', head=True):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    if len(pts) > 2 or not head:
        ax.plot(xs if not head else xs[:-1], ys if not head else ys[:-1], color=color, lw=lw, ls=ls)
    if head:
        ax.annotate('', xy=pts[-1], xytext=pts[-2], arrowprops=dict(arrowstyle='-|>', color=color, lw=lw, ls=ls, shrinkA=0, shrinkB=0, mutation_scale=7))


def net(x, y, s, color=PWR, ha='center', va='bottom'):
    ax.text(x, y, s, ha=ha, va=va, fontsize=5.8, family='monospace', color=color, fontweight='bold')


# ---- input chain (top row)
box(1, 76, 26, 15, 'J4  or  J29', 'J29 through J32')
ax.text(14, 74.8, 'one input at a time', ha='center', va='top', fontsize=5.6, color=FLT, fontweight='bold')
box(43, 76, 26, 15, 'Protection', 'F1, D9, Q6  (P1)')
box(85, 76, 26, 15, 'U80 buck', '12 V to 6.5 V  (P2)')
box(133, 76, 26, 15, 'U83 eFuse', '6.5 V  (P3)')
arrow([(27, 83.5), (43, 83.5)])
net(35, 84.6, '+12V_IN')
arrow([(69, 83.5), (85, 83.5)])
net(77, 84.6, '+12V')
arrow([(111, 83.5), (133, 83.5)])
net(122, 84.6, '+6V5_RAW')

# ---- +6V5 splits into the two regulated rails
arrow([(146, 76), (146, 66), (14, 66), (14, 30.5), (28, 30.5)])
arrow([(14, 52.5), (28, 52.5)])
ax.plot([14], [52.5], 'o', color=PWR, ms=3.5)
net(148, 70, '+6V5', ha='left', va='center')

box(28, 45, 30, 15, 'U7 LDO', '5 V  (P4)')
box(82, 45, 30, 15, 'U84 eFuse', '5 V  (P5)')
box(136, 45, 23, 15, '+5V', 'rail', fc='#d9e6f5')
arrow([(58, 52.5), (82, 52.5)])
net(70, 53.6, '+5V_RAW')
arrow([(112, 52.5), (136, 52.5)])

box(28, 23, 30, 15, 'U1 LDO', '3.3 V  (P6)')
box(82, 23, 30, 15, 'U85 eFuse', '3.3 V  (P6)')
box(136, 23, 23, 15, '+3.3V', 'rail', fc='#d9e6f5')
arrow([(58, 30.5), (82, 30.5)])
net(70, 31.6, '+3V3_RAW')
arrow([(112, 30.5), (136, 30.5)])

# ---- eFuse fault outputs
BUS = 9
for x, y in ((128, 76), (97, 45), (97, 23)):
    pass
arrow([(137, 76), (137, 71), (126, 71), (126, BUS)], FLT, 0.9, '--', head=False)
arrow([(92, 45), (92, 41), (120, 41), (120, BUS)], FLT, 0.9, '--', head=False)
arrow([(97, 23), (97, BUS)], FLT, 0.9, '--', head=False)
arrow([(126, BUS), (66, BUS)], FLT, 0.9, '--')
net(64, BUS, 'STOP_N', FLT, ha='right', va='center')
ax.text(97, BUS - 2.2, 'fault outputs of U83, U84, U85 (active low)', ha='center', va='top', fontsize=5.6, color=FLT)

# ---- monitoring
ax.text(77, 74.8, '12 V window: U65 (L4)', ha='center', va='top', fontsize=5.6, color=MON, fontweight='bold')
ax.plot([77, 77], [75.4, 83.5], color=MON, lw=0.9, ls=':')
ax.text(144, 18.5, 'rails also read by' + NL + 'the MCU monitor (S2)', ha='center', va='top', fontsize=5.6, color=MON, fontweight='bold')

fig.subplots_adjust(0, 0, 1, 1)
fig.savefig('documentation/board_documentation/figures/power_tree.pdf')
print('ok')
