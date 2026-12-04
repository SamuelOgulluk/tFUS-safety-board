# Project tools

Scripts run from the root of `circuit_safety`.

## Current tools

| Script | Purpose |
|---|---|
| `kicad_to_ltspice_sheets.py` | writes the 8 KiCad sheets as LTspice sheets (one to one) |
| `verify_ltspice_sheets.py` | checks that the LTspice sheets connect exactly like the KiCad schematic |
| `preview_ltspice_sheets.py` | draws an LTspice sheet as a PNG |
| `build_full_board_20261130.py` | builds the full-board SPICE model from the KiCad netlist |
| `extract_parasitics_20261130.py` | extracts the PCB parasitics (run with the KiCad Python) |
| `build_full_board_bench_20261130.py` | writes the 28 test benches |
| `run_full_board_campaign_20261130.py` | runs the campaign with LTspice |
| `analyse_full_board_20261130.py` | extracts the results of the campaign |
| `kicad_edit.py`, `spice_raw.py` | helpers (KiCad file editing, LTspice raw reader) |
| `fabrication_package_20261130.sh` | builds the fabrication package |
| `assembly_drawing.py` | draws `fabrication/assembly_drawing.pdf` (called by the script above) |

For the firmware: see `firmware/stm32f401/README.md`.

The other dated scripts are design traces (schematic and PCB corrections, older simulations and verifications). Do not rerun them on the current project without reading their context: some reapply an older architecture, and several point to models that have been removed.
