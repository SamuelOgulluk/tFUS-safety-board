# Fabrication and purchasing

| Path | Content |
|---|---|
| `fabrication.zip` | the package to send to the board house (same files as `fabrication/`) |
| `fabrication/01_Gerbers_and_drill` | Gerbers (4 layers), drill files and maps, IPC-D-356 netlist |
| `fabrication/02_BOM` | surface-mount BOM (CSV, XLSX), through-hole BOM, parts not fitted |
| `fabrication/03_Assembly` | assembly drawing, pick and place of the surface-mount parts |
| `fabrication/04_Documentation` | schematic, layer prints, 3D views, DRC report |
| `purchasing/Purchase_list_non-SMD.pdf` | everything to buy except the surface-mount parts and the PCB, one block per part with its link |
| `purchasing/liste_achat_a_jour.md` | the same lines as a short table per supplier |
| `purchasing/purchase_prices.csv`, `purchase_notes.json` | source of the purchase list |
| `purchasing/BOM_*.csv`, `DNP_optional_parts.csv` | source of the BOMs of the package and of the documentation |

## Ordering

Board: 4 layers, 248.0 x 115.8 mm, 1.6 mm, 35 um copper on all four layers (inner layers included), ENIG finish. The pick-and-place file covers the top-side surface-mount parts only.
The 53 through-hole parts, including the end-launch SMA connectors J1/J2, are fitted by hand. The parts of the
not-fitted list apply to both assembly steps. Bench acceptance: [`ACCEPTANCE_BENCH.md`](../firmware/stm32f401/ACCEPTANCE_BENCH.md).

The package is generated: do not edit `fabrication/` by hand. From the root of the project, KiCad closed:

```
bash hardware/tools/fabrication_package_20261130.sh
python hardware/tools/purchase_list_pdf.py
```
