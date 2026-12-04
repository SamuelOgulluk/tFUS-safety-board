# Mains contactor box

Hammond 1554VB2GY polycarbonate box (UL94-5VA, 240 x 160 x 120 mm) with the steel inner panel 1554VAPL, drilled and cut by hand. It sits between the wall outlet and the amplifier. Not built and not tried.

Inside: Finder 22.32 contactor on a 35 mm DIN rail (cut to 70 mm), C14 inlet with 10 A fuse drawer at one end, NEMA 5-15R outlet (Schurter 3-119-051) at the other, BNC jack Amphenol 031-221-RFX on the front long wall for the 12 V coil, 1N4007 across A1/A2. A BNC to BNC cable (115101-19-M1.00) links it to J25 on the board, which outputs the switched 12 V (U106, F2, R218): centre = coil positive (A1, diode cathode), shell = A2 (GND).

Wiring: inlet line (after the fuse) to contactor pole 1 to outlet line; neutral the same way through pole 2; earth straight from inlet to outlet.

## Files

| Folder | Content |
|---|---|
| `drawings/` | `contactor_box_drawing.pdf` (A3, 4 sheets: general views, inside layout, drilling, plates); `warning_labels.pdf` (A4 at 100 %: label for the 12 V BNC and flags for both ends of the J25 cable, from `tools/labels.py`) |
| `previews/` | colour 3D views (PNG) |
| `models/plates/` | printable parts: two snap-in plates and the cutting template |
| `models/assembly/` | 3D model, one STL per component; `_assembly_without_lid.stl` is the whole thing |
| `tools/` | `build_assembly.mjs`, `build_plates.mjs`, `render_assembly.py`, `drawing.py` |

## Why the plates

The outlet snaps into a panel of 0.8 to 1.6 mm, the wall is 3.5 mm. Each snap-in part goes into a 1.6 mm printed plate (PETG or ABS, 100 % infill) screwed on the outside of the wall with 4 M3 x 12 screws and nuts (not in the purchase list), over a 40 x 60 mm window.

## Order of work

1. Print a plate and test the real part in it. Correct `OUTLET` and `INLET` in `tools/build_plates.mjs` if needed.
2. Mark each end wall with `cutting_template.stl`, drill the 4 screw holes and the corners of the window, cut with a rotary tool or a fine jigsaw, file. Low speed.
3. Drill the hole of the BNC jack (9.7 mm assumed) and fit the jack; solder two wires from it to the coil.
4. Rail on the steel panel, contactor on the rail, panel on the box inserts. Keep the panel away from live terminals or earth it.
5. Stick the labels of `drawings/warning_labels.pdf` next to the BNC jack and on both ends of the J25 cable.

## To check

- BNC jack: hole size, flat and maximum panel thickness (wall 3.5 mm) are not read yet from the Amphenol customer drawing.
- Windows of the plates: only the 26.2 mm side of the outlet comes from the Schurter datasheet; the other sides are assumed.
- Contactor size (17.5 x 90 x 61 mm) from retailer pages; panel standoff height (about 6 mm) read from the Hammond drawing.
- The outlet is rated 15 A / 125 VAC: check against the mains used for the amplifier.

## Regenerate

```
cd hardware/enclosure/contactor_box/tools
npm install
node build_plates.mjs
node build_assembly.mjs
python render_assembly.py
python drawing.py
```
