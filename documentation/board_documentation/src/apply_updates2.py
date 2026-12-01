C = 'documentation/board_documentation/chapters/'
R = {
    '09_cutoff.tex': [
        (r'''Series switch open & 1136~ns & R183 $\cdot$ C182 = 1.5~$\mu$s\\ \hline''', r'''Series switch open & 0.90--1.34~$\mu$s (nominal 1.1) & R183 $\cdot$ C182 = 1.0~$\mu$s, Schmitt VT$-$\\ \hline'''),
        (r'''Shunt closed & 1606~ns & R184 $\cdot$ C184 = 2.2~$\mu$s\\ \hline''', r'''Shunt closed & 1.49--2.39~$\mu$s (nominal 1.9) & R184 $\cdot$ C184 = 2.2~$\mu$s, Schmitt VT$+$\\ \hline'''),
        (r'''Series switch closed (resume) & 1118~ns & R183 $\cdot$ C182\\ \hline''', r'''Series switch closed (resume) & 0.70--1.15~$\mu$s & R183 $\cdot$ C182, Schmitt VT$+$\\ \hline'''),
        (r'''Dummy load open (resume) & 1616~ns & R189 $\cdot$ C198 = 2.2~$\mu$s\\''', r'''Dummy load open (resume) & 1.50--2.31~$\mu$s & R189 $\cdot$ C198 = 2.2~$\mu$s\\'''),
        (r'''Dummy load closed & 82~ns & D12 (fast), driver delay\\ \hline''', r'''Dummy load closed & about 0.1~$\mu$s & D12 (fast), driver delay\\ \hline'''),
        (r'''Shunt open (resume) & 98~ns & D6 (fast)\\ \hline''', r'''Shunt open (resume) & about 0.1~$\mu$s & D6 (fast)\\ \hline'''),
    ],
    '15_verification.tex': [
        (r'''Cut-off sequence & LTspice simulation (12 Nov 2026): no open-circuit-with-RF window, no series/shunt overlap; delays in section~\ref{sec:C2}.\\ \hline''',
         r'''Cut-off sequence & LTspice simulation (12 Nov 2026, nominal): no open-circuit-with-RF window. Tolerance study (24 Nov 2026, datasheet thresholds): overlap found with C182 = 1.5~nF, removed by C182 = 1.0~nF (worst-case margin +162~ns); delays in section~\ref{sec:C2}.\\ \hline'''),
        (r'''7 & Datasheet values & Not re-read for this document: TPS3808 release delay (C52, CT), LTC6993 hold time (R88), TPS3702 thresholds, TPS259630 current-limit formula, TPS7A2601 reference, TSR 0.5 start-up. & Confirm against datasheets and bench.\\ \hline''',
         r'''7 & Datasheet values & Read and confirmed on 24 Nov: TPS3808, TPS3702, TPS3700, TPS3430, TPS7A26, TPS2596 (eFuse), SN74LVC1G14/G17, TLV3502, DAC80504. Not read: LTC6993 hold time (R88), TRACO TSR 0.5 (tolerance, short-circuit behaviour, start-up), UA78M33, ADL5511, STGAP2SCM, RECOM converters. & Provide these datasheets.\\ \hline'''),
        (r'''9 & 6.5~V eFuse limit & Nominal limit (0.60~A) is above the 0.5~A rating of U80. & Measure the real current; consider a lower ILM resistor.\\ \hline''',
         r'''9 & 6.5~V eFuse limit & Limit 0.54 to 0.66~A (R167 = 1.54~k$\Omega$), above the 0.5~A rating of U80; chosen on 20 Nov so that it never cuts at start-up while the load budget is incomplete. & Measure the real current; R167 = 2.05~k$\Omega$ (0.40--0.50~A) if the load is well below 0.4~A; confirm U80 short-circuit protection.\\ \hline'''),
        (r'''22 & Cut-off order & With the asymmetric Schmitt thresholds the series switch can open after the shunt closes (chapter~\ref{ch:sim}). & Bench check; consider C182 = 1.0~nF and C184 = 3.3~nF.\\
23 & 5~V overvoltage margin & Worst-case margin about 6~mV between U63 and the 5~V rail (chapter~\ref{ch:sim}). & Check datasheets; measure U7.\\''',
         r'''22 & Cut-off order & C182 lowered to 1.0~nF on 24 Nov; the study (chapter~\ref{ch:sim}) uses datasheet thresholds and assumed driver delays (40--120~ns). & Confirm the order on the bench (series $V_{GS}$ falls before shunt $V_{GS}$ rises).\\ \hline'''),
    ],
}
for f, reps in R.items():
    t = open(C + f, encoding='utf8').read()
    for a, b in reps:
        if a not in t:
            print('NOT FOUND', f, a[:60])
            continue
        t = t.replace(a, b)
    open(C + f, 'w', encoding='utf8').write(t)
print('ok')
