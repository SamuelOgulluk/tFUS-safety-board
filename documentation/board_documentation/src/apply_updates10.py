p = 'documentation/board_documentation/src/gen_plots.py'
t = open(p, encoding='utf8').read()
a = t.index("timing([('Blanking', [(0, 0)]")
b = t.index("# 4. watchdog window")
new = r"""import json
_R = json.load(open('hardware/simulation/simulations_20261124/results.json'))['cutoff']['C182 = 1.0 nF, C184 = 2.2 nF (fitted)']
_m = lambda k: int(round(_R[k]['mean']))
timing([('Blanking', [(0, 0)], 1, 'falls at t = 0 (RF is already off)'),
        ('Dummy load switch', [(_m('dummy_close'), 1)], 0, 'closes at %d ns' % _m('dummy_close')),
        ('Series switch', [(_m('series_open'), 0)], 1, 'opens at %d ns' % _m('series_open')),
        ('Shunt switch', [(_m('shunt_close'), 1)], 0, 'closes at %d ns' % _m('shunt_close'))],
       'Time after Blanking falls (ns)', 'Cut-off sequence (mean of the tolerance study)', 'plot_cutoff_timing.pdf')
timing([('Blanking', [(0, 1)], 0, 'rises at t = 0'),
        ('Shunt switch', [(_m('shunt_open'), 0)], 1, 'opens at %d ns' % _m('shunt_open')),
        ('Series switch', [(_m('series_close'), 1)], 0, 'closes at %d ns' % _m('series_close')),
        ('Dummy load switch', [(_m('dummy_open'), 0)], 1, 'opens at %d ns' % _m('dummy_open'))],
       'Time after Blanking rises (ns)', 'Resume sequence (mean of the tolerance study)', 'plot_resume_timing.pdf')

"""
t = t[:a] + new + t[b:]
open(p, 'w', encoding='utf8').write(t)
print('ok')
