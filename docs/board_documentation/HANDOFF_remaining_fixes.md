# Handoff: state of the documentation review fixes

Most of the list of the previous handoff is applied (text, tables, figures, appendices, fabrication package). What remains is below. Project root = `circuit_safety/`; scripts are run from that root.

## Rules from the author (unchanged)
- English, sober, timeless: no dates, no "before/after" history words, no file paths, no supplier links or prices, no sentences addressed to the reader/author, no Reminder/Warning boxes.
- Tables have grid lines (`grid.py` adds them). Every image is in a numbered captioned figure. No TikZ. Keep heading + figure on the same page.
- Schematic: never modify existing items (only add), do not route the PCB, never edit `.kicad_sch` while eeschema is open, back up before edits.
- Shell quirk: heredocs and `sed` mangle backslashes. Edit LaTeX with the Edit tool or with Python scripts written with the Write tool.

## Build pipeline (from `circuit_safety/`)
```
S=docs/board_documentation/src
python simulation/simulations_20261124/run_currents.py   # rail currents (figure 4.3)
for s in gen_netjson gen_sim_tex gen_plots gen_crops gen_nucleo gen_tex fix_net grid; do python $S/$s.py; done
"C:/Program Files/KiCad/10.0/bin/python.exe" $S/dump_in2.py ; python $S/gen_layers.py    # silkscreen, copper layers, schematic sheets
python $S/gen_power_tree.py
python $S/gen_block_paths.py                                                              # Fig. 2.1
cd docs/board_documentation && pdflatex -interaction=nonstopmode main.tex                 # twice
```
`gen_netjson.py` builds `src/net.json` from `board_safety.net`. `gen_crops.py` leaves decoupling capacitors, supply-only units and distant units of multi-unit parts out of the extracts. The two functional diagrams are drawio files (`docs/schemas/*.drawio`), exported with `draw.io.exe -x -f pdf --crop`.

## Still open
- **PCB to rearrange before ordering**: the footprint of U87, U90, U100 now draws the real body (19.5 x 9.8 mm); the DRC reports 16 courtyard overlaps (C174-C176, R175-R177, C178-C180, R179, U89, C194-C196, R188, R197). Placement and routing by the author. Afterwards: DRC 0/0/0, regenerate the fabrication package (fabrication_20261130 is obsolete), the layer figures and the documentation. Schematic: `docs/empreinte_convertisseurs_20261130.png`.
- Converters: R05P12S/P (1 W) applied to the BOM, purchase CSV and documentation. The schematic Value/MPN fields of U87, U90, U100 still read R05P212S/P. Purchase price to be read. Measure the no-load input current.
- Supply budget: with the 1 W converters the simulation gives 0.30 A in emission on the 6.5 V rail (eFuse 0.45 A). To be confirmed on the bench.
- Schematic MPN fields stale (report only, not changed): R138, R139, R146, R148, R152, D7, D8, Q2-Q5 (BOM CSV is the truth); R217 copies the fields of R167.
- Ch. 9: the "208.2 V with a resume delay of 3.4 us" sentence is kept (it is in the LTspice results); re-check if the campaign is re-run.
- Ch. 16 / limitation 17: the cut-off campaign used 1.5/2.2/2.2 nF and ideal 15 V gate sources; re-run with the fitted values, 12 V drivers and an open transducer port.
- R217 part number in Appendix C (RC0603FR-076K19L) comes from the DNP list; confirm against the order.
- Hardware, routing and bench measurements remain with the author.
