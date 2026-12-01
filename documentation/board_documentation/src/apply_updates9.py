"""Timeless wording and corrections after the external review (TVS data, Tomco GATE timing, AQZ197, cut-off numbers via macros)."""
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
    (r'''D4 (1.5KE200CA): 171 V bidirectional TVS on the transducer output."],''', r'''D4 (1.5KE200CA): bidirectional TVS across the transducer output; stand-off voltage 171 V, breakdown 190--210 V, clamping 274 V at 5.5 A (datasheet)."],'''),
    (r'''The 171 V clamping voltage of D4 must stay inactive in normal operation (peak voltage of the system: see the simulations).''', r'''D4 must stay inactive in normal operation (peak voltage below its 171 V stand-off voltage); the peak voltages of the system are given by the simulations.'''),
    (r'''timing=(r"See C2: series open about 1.1 $\mu$s after Blanking, shunt closed about 1.9 $\mu$s, series closed about 0.9 $\mu$s after resume (tolerance study of 24 Nov).",),''',
     r'''timing=(r"See C2: series open \SOrange{} $\mu$s after Blanking, shunt closed \SCrange{} $\mu$s, series closed \SCLrange{} $\mu$s after resume (tolerance study, chapter~\ref{ch:sim}).",),'''),
    (r'''the series switch opens after about 1.1 $\mu$s; the shunt closes afterwards (about 1.9 $\mu$s).''', r'''the series switch opens after about 1 $\mu$s (\SOrange{} $\mu$s); the shunt closes afterwards (\SCrange{} $\mu$s).'''),
    (r'''adj=(r"C182, C184, C198: delays. C182 was lowered from 1.5 nF to 1.0 nF on 24 Nov 2026 after the tolerance study (chapter~\ref{ch:sim}).",),''',
     r'''adj=(r"C182, C184, C198: delays. The order rules (series open before shunt closed, shunt open before series closed, dummy load last to open) depend on them: any change requires a new tolerance study (chapter~\ref{ch:sim}).",),'''),
    (r'''timing=(r"Tolerance study with the datasheet Schmitt thresholds (200\,000 boards): series open 0.90--1.34 $\mu$s, shunt closed 1.49--2.39 $\mu$s, worst-case margin shunt minus series +162 ns (no overlap). On resume: shunt open about 0.1 $\mu$s, series closed 0.70--1.15 $\mu$s, dummy load open 1.50--2.31 $\mu$s. The nominal LTspice run of 12 Nov (symmetric 1.65 V thresholds, C182 = 1.5 nF) gave 82 / 1136 / 1606 ns.",),''',
     r'''timing=(r"Tolerance study with the datasheet Schmitt thresholds (200\,000 boards): series open \SOrange{} $\mu$s, shunt closed \SCrange{} $\mu$s, smallest margin shunt minus series \GAPmc{} ns (random draws) and \GAPcorner{} ns (extreme corner), no overlap. On resume: shunt open about 0.1 $\mu$s, series closed \SCLrange{} $\mu$s, dummy load open \DOrange{} $\mu$s. The nominal LTspice run (symmetric 1.65 V thresholds, C182 = 1.5 nF) gives 82 / 1136 / 1606 ns.",),'''),
    (r'''The 13 Nov campaign at 120 W found up to 276.4 V on VDS and about 268 V at the dummy transducer node behind its matching. These are not guaranteed limits of the real transducer.''', r'''The LTspice campaign at 120 W gives up to 276.4 V on VDS and about 268 V at the dummy transducer node behind its matching; 299 V on VDS in the fault cases. These are not guaranteed limits of the real transducer.'''),
    (r'''A resume delay of 3.4 $\mu$s lowers the simulated maximum VDS to 208.2 V but does not remove the dummy-transducer overvoltage; it is a proposal not integrated in the circuit.''', r'''A resume delay of 3.4 $\mu$s would lower the simulated maximum VDS to 208.2 V without removing the dummy-transducer overvoltage; the circuit does not include it.'''),
    (r'''With the 12 V model (R05P212S/P, chosen on 25 Nov 2026 instead of the 15 V model) the unloaded output stays''', r'''With the 12 V model (R05P212S/P) the unloaded output stays'''),
    (r'''Tomco GATE: 150 ns delay and 100 ns fall (Tomco datasheet).''', r'''Tomco GATE (datasheet): falling-edge delay 500 ns typical (no maximum given), fall time 150 ns; rising-edge delay 1 ms typical, rise time 300 ns.'''),
    (r'''R216 (\Om{330}) $\rightarrow$''', r'''R216 (\Om{301}) $\rightarrow$'''),
    (r'''I_{LED} \approx \frac{5\ \mathrm{V}-V_F}{R_{216}} \approx \frac{5-1.2}{330} \approx 11.5\ \mathrm{mA}''', r'''I_{LED} \approx \frac{5\ \mathrm{V}-V_F}{R_{216}} \approx \frac{5-1.17}{301} \approx 12.7\ \mathrm{mA}\quad(10.7\text{ to }14.2\ \mathrm{mA}\ \text{over rail and }V_F\text{; datasheet range }10\text{ to }30\ \mathrm{mA})'''),
    (r'''SHUTDOWN cuts the RF in about 2 $\mu$s (Tomco). PhotoMOS turn-on time: see AQZ197 datasheet.''', r'''AQZ197 (datasheet): turn-on 0.7 ms typical (3 ms maximum), turn-off 0.05 ms typical (1 ms maximum), at most 0.5 operations per second. The SHUTDOWN response of the amplifier itself is not given in its datasheet.'''),
])
sub(S + 'content_a.py', [
    (r'''This is deliberate (value chosen on 20 Nov so that the eFuse never cuts at start-up while the load budget is incomplete)''', r'''This is deliberate (the eFuse must not cut at start-up while the load budget is incomplete)'''),
])
sub(C + '02_architecture.tex', [(r'''Clamp at 171~V''', r'''TVS D4 clamps at 274~V (5.5~A)''')])
sub(C + '01_intro.tex', [(r'''its design has not yet been validated on the bench''', r'''its design is not validated on the bench''')])
sub(C + '08_amp.tex', [
    (r'''3 & Amplifier shutdown ($\approx$2~$\mu$s at the amplifier) &''', r'''3 & Amplifier shutdown (PhotoMOS turn-off 0.05~ms typical, 1~ms maximum) &'''),
    (r'''1 & RF gated off (ns) & GATE AND gate: \net{TXgateOut} = \net{TXgateIn} $\wedge$ \net{Blanking} (block T1)''', r'''1 & RF gated off (RF at 10\,\% after 0.5~$\mu$s typical, GATE fall 0.15~$\mu$s) & GATE AND gate: \net{TXgateOut} = \net{TXgateIn} $\wedge$ \net{Blanking} (block T1)'''),
])
sub(C + '11_operator.tex', [(r'''The enclosure is a first revision. ''', r'''''')])
sub(C + '12_firmware.tex', [
    (r'''9 & PA\_POWER & 1 byte (0/1) drives \net{PA\_PWR\_REQ}; closing refused in fault, during firing or without the output; opening always accepted''',
     r'''9 & PA\_POWER & 1 byte (0/1) drives \net{PA\_PWR\_REQ}; closing refused in fault, during firing or without the output; opening always accepted and, if a shot is running or \net{Out} is high, preceded by STOP (RF permissions removed)'''),
])
sub(C + '03_board.tex', [
    (r'''\item \textbf{RF paths.} Short, wide tracks (1.5~mm) from the BNC J21/J22 with a short 0.9~mm neck at pin~1 to keep 1.25~mm to the ground pin;''',
     r'''\item \textbf{RF paths.} The RF tracks are not impedance-controlled: \net{RF\_AMP\_IN} runs about 52~mm in 0.9--1.0~mm tracks on In1.Cu and \net{DUM\_LOAD} about 32~mm in 1.0~mm tracks on F.Cu, with a short narrow neck at pin~1 of the BNC connectors to keep 1.25~mm to the ground pin;'''),
])
sub(C + '14_bringup.tex', [
    (r'''\item Drain-source peak of Q2/Q3''', r'''\item Delay from each fault (Blanking falling, STOP, emergency loops, watchdog, loss of 5~V) to the extinction of the RF at J22 (10\,\% of the amplitude), with the amplifier GATE input honoured and then ignored; this is the figure that defines the residual energy.
\item Drain-source peak of Q2/Q3'''),
])
sub('documentation/board_documentation/main.tex', [
    (r'''\fancyfoot[RE,LO]{\small Rev.\ 1.0 -- 2026-11-24}''', r'''\fancyfoot[RE,LO]{\small Rev.\ 1.0}'''),
    (r'''\fancyfoot[RE,LO]{\small Rev.\ 1.0 -- 2026-11-24}\renewcommand''', r'''\fancyfoot[RE,LO]{\small Rev.\ 1.0}\renewcommand'''),
])
print('ok')
