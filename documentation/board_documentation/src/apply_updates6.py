S = 'documentation/board_documentation/src/'
C = 'documentation/board_documentation/chapters/'
R = {
    C + '15_verification.tex': [
        (r'''Optional R195--R197 (not fitted) are the remedy. & Measure the unloaded voltage (bench step 2); fit R195--R197 (about 1.5~k$\Omega$) if above 17.5~V.\\ \hline''',
         r'''The optional R195--R197 would not help: the converter output resistance is about 12~$\Omega$, so 10~mA of load lowers the voltage by only about 0.1~V. & Measure the unloaded voltage (bench step 2). Recommended: replace U87, U90, U100 by the pin-compatible R05P212S/P (12~V output, same series): $V_H$ about 11.4--14~V, well inside the driver range (9.6--26~V) and far from the 18~V zeners.\\ \hline
25 & Converter U80 layout & The TSR 0.5 datasheet says to avoid routing PCB traces under the converter. Tracks of \net{PWR5\_OK}, \net{GAIN\_J1\_ACT} (F.Cu) and \net{GAIN\_J1\_REQ}, \net{PWR5\_OK} (In1.Cu) pass under U80. & Reroute them outside the converter body (about 9.5 $\times$ 13~mm at x = 154.2, y = 102.7~mm), or accept after a noise measurement on \net{PWR5\_OK}.\\ \hline'''),
        (r'''24 & Bench validation''', r'''26 & Bench validation'''),
    ],
    S + 'content_b.py': [
        (r'''Blue D17 (RF): lit when \net{RF\_PRESENT} = 1.''', r'''Blue D17 (RF): lit when \net{RF\_PRESENT} = 1; the signal follows the RF events and stays high about 10 $\mu$s after the last one, so the LED is on for the whole of a continuous emission (a 1 s sonication lights it for 1 s) and flickers at the burst duty cycle with pulsed emission.'''),
    ],
}
for f, reps in R.items():
    t = open(f, encoding='utf8').read()
    for a, b in reps:
        if a not in t:
            print('NOT FOUND', f.split('/')[-1], a[:70])
            continue
        t = t.replace(a, b)
    open(f, 'w', encoding='utf8').write(t)
print('ok')
