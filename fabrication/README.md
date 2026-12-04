# Fabrication and purchasing

| Path | Content |
|---|---|
| `gerbers_PCBWay.zip` | Gerbers and drill files: the PCB upload |
| `fabrication.zip` | the whole package (same files as `fabrication/`) |
| `fabrication/01_Gerbers_and_drill` | Gerbers (4 layers), drill files and maps, IPC-D-356 netlist |
| `fabrication/02_BOM` | surface-mount BOM (CSV, XLSX), through-hole BOM, BOM of all fitted parts (CSV, XLSX), parts not fitted |
| `fabrication/03_Assembly` | assembly drawing, pick and place of the surface-mount parts and of all fitted parts |
| `fabrication/04_Documentation` | schematic, layer prints, 3D views, DRC report |
| `purchasing/Purchase_list_off-board.pdf` | everything to buy besides the assembled board, one block per part with its link |
| `purchasing/liste_achat_a_jour.md` | the same lines as a short table per supplier |
| `purchasing/cart_Mouser.csv`, `cart_Newark.csv` | part numbers and quantities of the two main orders |
| `purchasing/purchase_prices.csv`, `purchase_notes.json` | source of the purchase list |
| `purchasing/BOM_*.csv`, `DNP_optional_parts.csv` | source of the BOMs of the package and of the documentation |

## Ordering (PCBWay, complete board)

PCBWay makes the PCB and fits every part: surface-mount and through-hole.

| Upload | File |
|---|---|
| PCB | `gerbers_PCBWay.zip` |
| Assembly: BOM | `fabrication/02_BOM/BOM_all.xlsx` |
| Assembly: pick and place (centroid) | `fabrication/03_Assembly/pick_and_place_all.csv` |
| Assembly: drawing | `fabrication/03_Assembly/Assembly_drawing_top.pdf` |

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

Not part of the PCBWay order: the Nucleo module and everything in the off-board purchase list. The parts of the
not-fitted list are optional and bought with it. Bench acceptance:
[`ACCEPTANCE_BENCH.md`](../firmware/stm32f401/ACCEPTANCE_BENCH.md).

The package is generated: do not edit `fabrication/` by hand. From the root of the project, KiCad closed:

```
bash hardware/tools/fabrication_package_20261130.sh
python hardware/tools/purchase_list_pdf.py
```
