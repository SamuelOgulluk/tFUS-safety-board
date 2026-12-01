"""Corrections after the datasheet review (TSR 0.5, LTC6993, UA78M, ADL5511, STGAP2S, RxxP2xx) and the DNP options."""
S = 'documentation/board_documentation/src/'
C = 'documentation/board_documentation/chapters/'
R = {
    S + 'content_b.py': [
        (r'''C202 (\pF{10}) at the comparator input.",''', r'''C202 (\pF{10}) is an optional footprint (not fitted): fit it only if the measured noise on \net{RF\_CMP} requires it; it slows the detection, so re-measure the cut-off delay afterwards.",'''),
        (r'''C203 (\pF{10}) at the comparator input;''', r'''C203 (\pF{10}, optional, not fitted);'''),
        (r'''R176 (\kO{10}) and R195 (\kO{3.3}, between \net{SER\_VH} and \net{SER\_SRC}) bleed the isolated side;''',
         r'''R176 (\kO{10}) pulls the gate to the source; R195 (\kO{3.3}, optional, not fitted) can load \net{SER\_VH} if the converter voltage is too high without load;'''),
        (r'''R196 (\kO{3.3});''', r'''R196 (\kO{3.3}, optional, not fitted);'''),
        (r'''R188 (\kO{10}) + R197 (\kO{3.3}) bleed,''', r'''R188 (\kO{10}) gate pull-down, R197 (\kO{3.3}, optional, not fitted) load,'''),
        (r'''notes=(r"The DC-DC output is unregulated: the 17 V no-load figure is a simulation assumption, not a manufacturer bound. Check voltage and $V_{GS}$ at start-up, no load and operation.",''',
         r'''notes=(r"RECOM RxxP2xx datasheet: unregulated output, accuracy $\pm$5\,\% at full load, load regulation 10\,\% (typical) between 100\,\% and 10\,\% load, no minimum load. This board loads the converter with only about 1.5 mA (driver quiescent current), about 1\,\% of the 133 mA rating, so the unloaded output can exceed 17 V. The 18 V zener D7 limits the gate; if \net{SER\_VH} measures above about 17.5 V with the switch on, fit R195 (start with \kO{1.5}, 0.25 W). Check voltage and $V_{GS}$ at start-up, no load and operation.",'''),
        (r'''Hold time set by R88 = \kO{499}; the real value must be measured at the bench.''', r'''XX'''),
    ],
    S + 'content_a.py': [
        (r'''adj=(r"R88: hold time of \net{RF\_PRESENT} (LTC6993 datasheet formula).",),''', r'''adj=(r"R88: pulse width of \net{RF\_PRESENT} (formula below); the DIV pin is tied to GND, so $N_{DIV}=1$.",),'''),
        (r'''timing=(r"Hold time set by R88 = \kO{499}; the real value must be measured at the bench.",),''',
         r'''timing=(r"LTC6993-2 (rising-edge, retriggerable; datasheet): $t_{OUT}=N_{DIV}\,R_{SET}/50\,\mathrm{k\Omega}\times1\ \mu\mathrm{s}$ with $N_{DIV}=1$ (DIV pin to GND): 9.98 $\mu$s $\pm$6\,\%. \net{RF\_PRESENT} therefore stays high only about 10 $\mu$s after the last RF event (the 517 kHz events retrigger it every 2 $\mu$s). A longer hold needs a resistor divider on the DIV pin (for example 1~M$\Omega$ / 392~k$\Omega$: $N_{DIV}=4096$, about 41 ms) and is a layout change.",),'''),
    ],
    C + '03_board.tex': [
        (r'''each has a 10~pF capacitor (C202, C203).''', r'''each has an optional (not fitted) 10~pF footprint, C202 and C203, for filtering if the measured noise requires it.'''),
    ],
    C + '06_detect.tex': [
        (r'''R10 / R62, C202 / C203 &''', r'''R10 / R62, optional C202 / C203 (not fitted) &'''),
    ],
    C + '15_verification.tex': [
        (r'''11 & Isolated converters & Outputs are unregulated (15--17~V assumed), start-up at low load not characterised, inrush unknown. & Measure (bench steps 1 and 2).\\ \hline''',
         r'''11 & Isolated converters & RECOM RxxP2xx outputs are unregulated ($\pm$5\,\% at full load, +10\,\% at 10\,\% load); this board draws about 1\,\% load, so the output can exceed 17~V and load the 18~V zeners. Optional R195--R197 (not fitted) are the remedy. & Measure the unloaded voltage (bench step 2); fit R195--R197 (about 1.5~k$\Omega$) if above 17.5~V.\\ \hline'''),
        (r'''7 & Datasheet values & Read and confirmed on 24 Nov: TPS3808, TPS3702, TPS3700, TPS3430, TPS7A26, TPS2596 (eFuse), SN74LVC1G14/G17, TLV3502, DAC80504. Not read: LTC6993 hold time (R88), TRACO TSR 0.5 (tolerance, short-circuit behaviour, start-up), UA78M33, ADL5511, STGAP2SCM, RECOM converters. & Provide these datasheets.\\ \hline''',
         r'''7 & Datasheet values & Read and confirmed on 24 Nov: TPS3808, TPS3702, TPS3700, TPS3430, TPS7A26, TPS2596 (eFuse), SN74LVC1G14/G17, TLV3502, DAC80504, TRACO TSR 0.5, LTC6993, UA78M33, ADL5511, STGAP2S, RECOM RxxP2xx. Not read: OPA810, TMUX1136, MCP3208, MCP6004, REF3025/3030, TLP291, AQY212GS, AQZ197, 74HC/74LVC/74AHCT gates. & Provide if a check is wanted.\\ \hline
24 & RF\_PRESENT hold time & LTC6993-2 with the DIV pin on GND gives only 9.98~$\mu$s; the idle check before arming and the blue LED see RF only during a burst plus 10~$\mu$s. & Decide whether a longer hold is wanted (DIV divider, layout change).\\ \hline'''),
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
