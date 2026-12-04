# Fabrication and purchasing

## Files

| File | Content |
|---|---|
| `gerbers.zip` | Gerbers (4 layers) and drill files |
| `BOM.csv` | the bill of materials: all fitted parts, surface-mount and through-hole |
| `pick_and_place.csv` | position of every fitted part (centroid) |
| `assembly_drawing.pdf` | assembly notes and 3D view (pages 1 and 2), then the assembly drawing: overview and six enlarged areas, pin 1 marks, positions not to fit |
| `reference/` | not needed for the order: schematic, layer prints, drill maps, 3D views, netlist, DRC report |
| [`purchasing/`](purchasing/README.md) | what to buy besides the assembled board |
| [`order_local/`](order_local/README.md) | the part of that list ordered for this build |

`BOM.csv` and `purchasing/` are edited by hand. The other files are generated: from the root of the project, KiCad
closed:

```
bash hardware/tools/fabrication_package_20261130.sh
```

This script rewrites `assembly_drawing.pdf` with the drawing alone: restore the two notes pages afterwards.

## Ordering (PCBWay, complete board)

PCBWay makes the PCB and fits every part. Upload `gerbers.zip` for the PCB; `BOM.csv`, `pick_and_place.csv` and
`assembly_drawing.pdf` for the assembly.

| Board option | Value |
|---|---|
| Layers | 4 |
| Size | 248.0 x 115.8 mm |
| Thickness | 1.6 mm |
| Copper | 35 um (1 oz) on all four layers, inner layers included |
| Finish | ENIG |
| Assembly | turnkey, parts on the top side, 426 parts (373 surface-mount, 53 through-hole), 143 BOM lines |

In the pick and place file, the position of a through-hole part is its footprint origin, not necessarily its centre.

Order remark:

> Turnkey assembly of all parts in the BOM, surface-mount and through-hole. All parts are placed on the top side.
> Use the exact manufacturer part numbers in the BOM, from authorized distributors. No substitutes without my written
> approval. Report every part you cannot source before assembly; do not ship boards with unfitted positions
> without my written approval. Q2, Q3, Q4, Q5, Q7 and Q8 (TO-220): form the middle lead to fit the staggered holes
> (middle hole offset 3.81 mm from the two others), body oriented as on the drawing. J1 and J2 are end-launch SMA connectors: solder them on both sides of the board edge. LEDs D14 to D17: top
> of the lens 11.6 mm above the board surface (+/- 0.5 mm), long lead to the anode. Check the orientation of all
> polarized parts against the drawing. D5, C202 and C203 are not to be fitted. J14 and J15 are empty sockets: no module
> is supplied or fitted.

Not part of the PCBWay order: the Nucleo module and everything in the off-board purchase list. The positions D5,
C202 and C203 stay empty. Bench acceptance:
[`ACCEPTANCE_BENCH.md`](../firmware/stm32f401/ACCEPTANCE_BENCH.md).
