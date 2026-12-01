"""Switch to the RECOM R05P212S/P (12 V) converters: text updates."""
import re
S = 'documentation/board_documentation/src/'
C = 'documentation/board_documentation/chapters/'


def sub(path, pairs, regex=False):
    t = open(path, encoding='utf8').read()
    for a, b in pairs:
        if (re.search(a, t) if regex else a in t):
            t = re.sub(a, b, t) if regex else t.replace(a, b)
        else:
            print('NOT FOUND', path.split('/')[-1], a[:60])
    open(path, 'w', encoding='utf8').write(t)


sub(S + 'content_b.py', [
    (r'''powered by an isolated 5 V to 15 V DC-DC converter (U87).''', r'''powered by an isolated 5 V to 12 V DC-DC converter (U87).'''),
    (r'''U87 (RECOM R05P215S/P): 5 V $\rightarrow$ 15 V, 2 W, 133 mA;''', r'''U87 (RECOM R05P212S/P): 5 V $\rightarrow$ 12 V, 2 W, 167 mA;'''),
    (r'''U90 RECOM R05P215S/P;''', r'''U90 RECOM R05P212S/P;'''),
    (r'''Isolated 15 V supply of the dummy-load driver''', r'''Isolated 12 V supply of the dummy-load driver'''),
    (r'''Start-up and low-load voltage are not characterised: 15 V ideal in the model, 17 V assumed ceiling; to be measured.''', r'''Unregulated converter (datasheet: $\pm$5\,\% at full load, +10\,\% at 10\,\% load): expected 11.4 to 14 V at the very light load of this board; to be measured.'''),
    (r'''This board loads the converter with only about 1.5 mA (driver quiescent current), about 1\,\% of the 133 mA rating, so the unloaded output can exceed 17 V. The 18 V zener D7 limits the gate; if \net{SER\_VH} measures above about 17.5 V with the switch on, fit R195 (start with \kO{1.5}, 0.25 W). Check voltage and $V_{GS}$ at start-up, no load and operation.''',
     r'''This board loads the converter with only about 1.5 mA (driver quiescent current), about 1\,\% of the 167 mA rating. With the 12 V model (R05P212S/P, chosen on 25 Nov 2026 instead of the 15 V model) the unloaded output stays between about 11.4 and 14 V: inside the driver range (9.6--26 V), above its UVLO (9.6 V maximum turn-on) and far from the 18 V zener D7. The optional R195 does not change this (converter output resistance about 12 $\Omega$). Check voltage and $V_{GS}$ at start-up, no load and operation.'''),
])
sub(C + '09_cutoff.tex', [(r'''R05P215S/P converter (5~V to 15~V, 2~W, 6.4~kVDC isolation)''', r'''R05P212S/P converter (5~V to 12~V, 2~W, 6.4~kVDC isolation)''')])
sub(S + 'gen_sim_tex.py', [(r'''RECOM R05P215S/P (U87, U90, U100)', '5 V to 15 V, 133 mA, unregulated''', r'''RECOM R05P212S/P (U87, U90, U100)', '5 V to 12 V, 167 mA, unregulated''')])
sub(C + '14_bringup.tex', [
    (r'''expected 15--18~V, \textbf{never above 19~V} (gate limit 20~V, 18~V zener protection). The RECOM converters are unregulated and see only about 1\,\% load: if a \net{*\_VH} is above about 17.5~V, fit the optional load resistor of that converter (R195 series, R196 shunt, R197 dummy load; start with 1.5~k$\Omega$, 0.25~W) and measure again.''',
     r'''expected 11.4--14~V (R05P212S/P, unregulated, almost unloaded), \textbf{never above 16~V}; a value above 16~V means the converter is not the 12~V model.'''),
])
sub(C + '15_verification.tex', [
    (r'''RECOM RxxP2xx outputs are unregulated ($\pm$5\,\% at full load, +10\,\% at 10\,\% load); this board draws about 1\,\% load, so the output can exceed 17~V and load the 18~V zeners. The optional R195--R197 would not help: the converter output resistance is about 12~$\Omega$, so 10~mA of load lowers the voltage by only about 0.1~V. & Measure the unloaded voltage (bench step 2). Recommended: replace U87, U90, U100 by the pin-compatible R05P212S/P (12~V output, same series): $V_H$ about 11.4--14~V, well inside the driver range (9.6--26~V) and far from the 18~V zeners.''',
     r'''RECOM RxxP2xx outputs are unregulated ($\pm$5\,\% at full load, +10\,\% at 10\,\% load) and this board draws about 1\,\% load. U87, U90, U100 changed on 25 Nov from R05P215S/P (15~V, up to about 17~V unloaded, close to the 18~V zeners) to the pin-compatible R05P212S/P: $V_H$ about 11.4--14~V. & Measure the unloaded voltage (bench step 2). Check availability and price of R05P212S/P (Newark: minimum 25, 28 weeks; Farnell: none in stock) and update the purchase list.'''),
])
print('ok')
