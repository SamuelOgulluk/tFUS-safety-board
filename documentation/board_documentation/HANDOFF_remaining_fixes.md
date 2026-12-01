# Handoff: state of the documentation review fixes

Most of the list of the previous handoff is applied (text, tables, figures, appendices, fabrication package). What remains is below. Project root = `circuit_safety/`; scripts are run from that root.

## Rules from the author (unchanged)
- English, sober, timeless: no dates, no "before/after" history words, no file paths, no supplier links or prices, no sentences addressed to the reader/author, no Reminder/Warning boxes.
- Tables have grid lines (`grid.py` adds them). Every image is in a numbered captioned figure. No TikZ. Keep heading + figure on the same page.
- Schematic: never modify existing items (only add), do not route the PCB, never edit `.kicad_sch` while eeschema is open, back up before edits.
- Shell quirk: heredocs and `sed` mangle backslashes. Edit LaTeX with the Edit tool or with Python scripts written with the Write tool.

## Build pipeline (from `circuit_safety/`)
```
S=documentation/board_documentation/src
python hardware/simulation/simulations_20261124/run_currents.py   # rail currents (figure 4.3)
for s in gen_netjson gen_sim_tex gen_plots gen_crops gen_nucleo gen_tex fix_net grid; do python $S/$s.py; done
"C:/Program Files/KiCad/10.0/bin/python.exe" $S/dump_in2.py ; python $S/gen_layers.py    # silkscreen, copper layers, schematic sheets
python $S/gen_power_tree.py
python $S/gen_block_paths.py                                                              # Fig. 2.1
cd documentation/board_documentation && pdflatex -interaction=nonstopmode main.tex                 # twice
```
`gen_netjson.py` builds `src/net.json` from `board_safety.net`. `gen_crops.py` leaves decoupling capacitors, supply-only units and distant units of multi-unit parts out of the extracts. The two functional diagrams are drawio files (`documentation/schemas/*.drawio`), exported with `draw.io.exe -x -f pdf --crop`.

## Still open
- PCB rearranged around U87, U90, U100 (DRC: 0 error, 4 warnings: three silkscreen overlaps and a 0.4 mm DUM_SRC stub on In2). The enclosure heights have not been re-checked with the 9.8 mm converter bodies.
- Converters: Murata MEJ1S0512SC applied (design files, BOM, purchases, documentation). Measure the no-load input current of one converter: about 50 mA expected, above 70 mA the margin to U83 (0.45 A) is too small: fit R217 (on the board, not fitted), within the rating of U80, now a TSR 1-2465 (1 A).
- Supply budget: simulation 0.33 A (0.29 to 0.40) in emission on the 6.5 V rail, eFuse 0.45 A.
- Schematic MPN fields stale (report only, not changed): R138, R139, R146, R148, R152, D7, D8, Q2-Q5 (BOM CSV is the truth); R217 copies the fields of R167.
- Ch. 9: the "208.2 V with a resume delay of 3.4 us" sentence is kept (it is in the LTspice results); re-check if the campaign is re-run.
- Ch. 16 / limitation 17: the cut-off campaign used 1.5/2.2/2.2 nF and ideal 15 V gate sources; re-run with the fitted values, 12 V drivers and an open transducer port.
- R217 part number in Appendix C (RC0603FR-076K19L) comes from the DNP list; confirm against the order.
- Hardware, routing and bench measurements remain with the author.

- J1 sensitive gain is 3 (R154 = 2k), J2 stays 10.1; firmware tries the sensitive range first (J1 coefficient 0.240 V/sqrt(W) to be confirmed at calibration). The native C test at tests/test_firmware.c:49 (CW fault 1024) failed before this change; the later core tests only run once it is fixed.
