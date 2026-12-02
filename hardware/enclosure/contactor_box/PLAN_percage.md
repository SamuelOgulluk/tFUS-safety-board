# Contactor box: Hammond 1554VB2GY, drilled by hand

Box inside: 230.2 x 146.2 mm, 113.3 mm high, walls 3.5 mm (Hammond drawing 1554VB). Steel inner panel 1554VAPL (226.8 x 145.5 mm) on the M3 brass inserts of the box.

## Why plates

The Schurter outlet (3-119-051, NR020) snaps into a panel of 0.8 to 1.6 mm. The wall is 3.5 mm. So each snap-in part goes in a 1.6 mm printed plate (`stl_plates/`), screwed on the outside of the wall over a window cut in the wall. Nothing else is needed from the supplier.

| Printed file | Use |
|---|---|
| `plate_outlet_NEMA.stl` | 70 x 90 x 1.6 mm plate with the outlet window (26.2 x 47 mm) |
| `plate_inlet_C14.stl` | same plate with the C14 window (28 x 48 mm) |
| `cutting_template.stl` | 3 mm template: marks the 4 screw holes and the 40 x 60 mm window to cut in the wall |

Print in PETG or ABS, 100 % infill, flat on the bed. Regenerate with `node build_plates.mjs stl_plates` after changing the sizes at the top of `build_plates.mjs`.

## Order of work

1. **Print a plate and test the real part in it** before touching the box. The 47 mm side of the outlet window and both sides of the C14 window are assumptions. The 26.2 mm side comes from the Schurter datasheet (cut-out length at 1.6 mm). Measure, correct `OUTLET` and `INLET`, reprint.
2. Pick the end walls (146 mm wide): inlet on one, outlet on the other, centred horizontally, window centre 55 mm above the inside floor.
3. Tape the cutting template on the outside of the wall. Drill the 4 screw holes (3.4 mm) through it, drill the four corners of the window (8 mm), join them with a rotary tool or a jigsaw with a fine blade, file the edges. Slow speed, no pressure (polycarbonate cracks when it heats or when the bit grabs).
4. Snap the part into the plate, put the plate on the outside of the wall, 4 x M3 x 12 screws with nuts on the inside.
5. Coil cable: one 8 mm hole in the long wall, with a rubber grommet.
6. Mount the DIN rail on the steel panel, the contactor on the rail, the panel on the box inserts. Keep the panel away from live terminals or connect it to earth.

## Points to check

- The NEMA outlet is rated 15 A / 125 VAC (datasheet, IP20 on the front). Check it matches the mains used for the amplifier.
- Hole sizes for the screws (M3 x 12, nuts) are not in the purchase list yet: use not priced or add them.
- Height of the inner-panel standoffs is read from the drawing (about 6 mm): headroom above the contactor is about 35 mm.
