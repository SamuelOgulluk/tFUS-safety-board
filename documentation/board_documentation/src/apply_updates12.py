import re
S = 'documentation/board_documentation/src/'
C = 'documentation/board_documentation/chapters/'


def sub(path, pairs):
    t = open(path, encoding='utf8').read()
    for a, b in pairs:
        if a in t:
            t = t.replace(a, b)
        else:
            print('NOT FOUND', path.split('/')[-1], a[:70])
    open(path, 'w', encoding='utf8').write(t)


sub(S + 'content_b.py', [
    (r'''C182 (\nF{1}, C0G)''', r'''C182 (\nF{1.2}, C0G)'''),
    (r'''R184 (\kO{1}) with C184 (\nF{2.2})''', r'''R184 (\kO{1}) with C184 (\nF{3.3})'''),
    (r'''R189 (\kO{1}) / C198 (\nF{2.2})''', r'''R189 (\kO{1}) / C198 (\nF{3.3})'''),
    (r'''C198: opening delay at resume (\nF{2.2}).''', r'''C198: opening delay at resume (\nF{3.3}).'''),
    (r'''\tau_{ser} = R_{183}C_{182} = 1\,\mathrm{k\Omega}\times1\,\mathrm{nF} = 1.0\ \mu\mathrm{s}\qquad \tau_{sht} = R_{184}C_{184} = 2.2\ \mu\mathrm{s}''',
     r'''\tau_{ser} = R_{183}C_{182} = 1\,\mathrm{k\Omega}\times1.2\,\mathrm{nF} = 1.2\ \mu\mathrm{s}\qquad \tau_{sht} = R_{184}C_{184} = 3.3\ \mu\mathrm{s}'''),
])
sub(C + '08_amp.tex', [(r'''Transducer isolated ($\approx$1.1~$\mu$s)''', r'''Transducer isolated (series open after \SOrange{}~$\mu$s)''')])
sub(C + '01_intro.tex', [(r'''in a timed sequence of about 1.1 to 1.6~$\mu$s''', r'''in a timed sequence of about 1 to 4~$\mu$s'''), (r'''in a timed sequence of about 1 to 2~$\mu$s''', r'''in a timed sequence of about 1 to 4~$\mu$s''')])
t = open(C + '09_cutoff.tex', encoding='utf8').read()
a = t.index(r'\begin{figure}[H]\centering' + '\n' + r'\includegraphics[width=.92\linewidth]{figures/plot_cutoff_timing.pdf}')
b = t.index(r'\end{figure}', t.index('plot_resume_timing.pdf')) + len(r'\end{figure}')
fig = r'''\begin{figure}[H]\centering
\includegraphics[width=.98\linewidth]{figures/plot_sequence.pdf}
\caption{Switching sequence on a single time axis: cut-off when Blanking falls (left), resume when it rises (right, same scale). Blue: mean timing; red band: 0.1 to 99.9\,\% of 200\,000 random boards; black bar: extreme corner (all parameters at their unfavourable limits).}\label{fig:sequence}
\end{figure}'''
t = t[:a] + fig + t[b:]
t = t.replace(r'Opens after $\approx1.1~\mu$s', r'Opens after \SOrange{}~$\mu$s')
t = t.replace(r'R183 $\cdot$ C182 = 1.0~$\mu$s, Schmitt VT$-$', r'R183 $\cdot$ C182 = 1.2~$\mu$s, Schmitt VT$-$')
t = t.replace(r'R184 $\cdot$ C184 = 2.2~$\mu$s, Schmitt VT$+$', r'R184 $\cdot$ C184 = 3.3~$\mu$s, Schmitt VT$+$')
t = t.replace(r'R189 $\cdot$ C198 = 2.2~$\mu$s', r'R189 $\cdot$ C198 = 3.3~$\mu$s')
t = t.replace(r'Closes after $\approx1.6~\mu$s (RF already decayed)', r'Closes after \SCrange{}~$\mu$s (RF already decayed)')
open(C + '09_cutoff.tex', 'w', encoding='utf8').write(t)
print('ok')
