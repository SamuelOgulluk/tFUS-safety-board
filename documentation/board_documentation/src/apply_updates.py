"""One-off text updates of the block descriptions after the datasheet review of 24 Nov 2026."""
B = {
    'content_b.py': [
        (r'''timing=(r"See C2: series open about 1.1 $\mu$s after Blanking, shunt closed about 1.6 $\mu$s, series closed about 1.1 $\mu$s after resume (simulation of 12 Nov).",),''',
         r'''timing=(r"See C2: series open about 1.1 $\mu$s after Blanking, shunt closed about 1.9 $\mu$s, series closed about 0.9 $\mu$s after resume (tolerance study of 24 Nov).",),'''),
        (r'''the series switch opens after about 1.1 $\mu$s; the shunt closes afterwards.''', r'''the series switch opens after about 1.1 $\mu$s; the shunt closes afterwards (about 1.9 $\mu$s).'''),
        (r'''with C182 (\nF{1.5}); D5''', r'''with C182 (\nF{1}, C0G); D5'''),
        (r'''1\,\mathrm{k\Omega}\times1.5\,\mathrm{nF} = 1.5\ \mu\mathrm{s}''', r'''1\,\mathrm{k\Omega}\times1\,\mathrm{nF} = 1.0\ \mu\mathrm{s}'''),
        (r'''adj=(r"C182, C184, C198: delays (values chosen with the LTspice simulation of 12 Nov 2026).",),''',
         r'''adj=(r"C182, C184, C198: delays. C182 was lowered from 1.5 nF to 1.0 nF on 24 Nov 2026 after the tolerance study (chapter~\ref{ch:sim}).",),'''),
        (r'''timing=(r"Simulation: dummy load closed at 82 ns; series open at 1136 ns after Blanking; shunt closed at 1606 ns. On resume: shunt open at 98 ns, series closed at 1118 ns, dummy load open at 1616 ns. ``Open circuit with RF'' window: 0 ns; series/shunt overlap: 0 ns.",),''',
         r'''timing=(r"Tolerance study with the datasheet Schmitt thresholds (200\,000 boards): series open 0.90--1.34 $\mu$s, shunt closed 1.49--2.39 $\mu$s, worst-case margin shunt minus series +162 ns (no overlap). On resume: shunt open about 0.1 $\mu$s, series closed 0.70--1.15 $\mu$s, dummy load open 1.50--2.31 $\mu$s. The nominal LTspice run of 12 Nov (symmetric 1.65 V thresholds, C182 = 1.5 nF) gave 82 / 1136 / 1606 ns.",),'''),
        (r'''notes=(r"Unmeasured assumptions: driver delay 75 ns and gate thresholds 1.65 V. Measure the gate delays with two differential probes (bench checklist).",''',
         r'''notes=(r"Unmeasured assumption: driver and MOSFET response 40--120 ns. Measure the gate delays with two differential probes (bench checklist).",'''),
    ],
    'content_a.py': [
        (r'''timing=(r"Release delay set by C52 (CT) according to the TPS3808 datasheet.",),''',
         r'''timing=(r"Release delay of \net{PWR5\_OK}: $t_d\approx5.5\ \mathrm{ms/nF}\times C_T+0.5$ ms, about 0.18 s with C52 = \nF{33} (TPS3808 datasheet, $\pm$40\,\%).",),'''),
        (r'''timing=(r"Release delay set by CT = \nF{10} (datasheet formula).",),''',
         r'''timing=(r"Release delay $\approx5.5\ \mathrm{ms/nF}\times C_T+0.5$ ms: about 56 ms with CT = \nF{10} (TPS3808 datasheet, $\pm$40\,\%).",),'''),
        (r'''timing=(r"Delay of the TPS3700: a few microseconds (datasheet).",),''', r'''timing=(r"Threshold accuracy $\pm$1\,\% over temperature (TPS3700 datasheet).",),'''),
        (r'''timing=(r"Guaranteed kick window: 2.22 to 9.35 ms between falling edges; latest fault indication 12.65 ms (project audit of 23 Oct). Firmware period: 4 ms.",),''',
         r'''timing=(r"TPS3430 with SET0 = SET1 = 1 and CWD to VDD through \kO{10} (datasheet): lower boundary 1.48--2.22 ms, upper boundary 9.35--12.65 ms. A kick period between 2.22 and 9.35 ms never trips; the firmware period is 4 ms.",),'''),
        (r'''r"TPS3702AX33 internal thresholds: about 3.234 V (UV) and 3.366 V (OV) on SENSE.",''',
         r'''r"TPS3702AX33 with SET tied to +3.3 V (datasheet Table 10-2): UV 3.23 V and OV 3.37 V on SENSE, accuracy $\pm$0.9\,\% over temperature, hysteresis 0.55\,\%.",'''),
        (r'''V_{5V,\,UV} = 3.234\times\frac{487+1000}{1000} = 4.81\ \mathrm{V}\qquad V_{5V,\,OV} = 3.366\times\frac{536+1000}{1000} = 5.17\ \mathrm{V}''',
         r'''V_{5V,\,UV} = 3.23\times\frac{487+1000}{1000} = 4.80\ \mathrm{V}\qquad V_{5V,\,OV} = 3.37\times\frac{536+1000}{1000} = 5.18\ \mathrm{V}'''),
        (r'''timing=(r"Output ramp time is set by C167''', r'''timing=(r"Output ramp time is set by C167'''),
    ],
}
for f, reps in B.items():
    t = open('documentation/board_documentation/src/' + f, encoding='utf8').read()
    for a, b in reps:
        if a not in t:
            print('NOT FOUND in', f, ':', a[:70])
            continue
        t = t.replace(a, b)
    open('documentation/board_documentation/src/' + f, 'w', encoding='utf8').write(t)
print('done')
