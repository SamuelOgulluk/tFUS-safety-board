# Mains contactor box

**Current choice: Hammond 1554VB2GY polycarbonate box (UL94-5VA) drilled by hand, see `PLAN_percage.md`. The printed PLA box described below is the earlier design, kept for reference only.**

Design not printed and not tried. Holds the Finder 22.32.0.012.4320 contactor between the wall outlet and the Tomco amplifier. Two printed parts: `stl/base.stl` and `stl/lid.stl` (each fits a 220 mm bed).

| | |
|---|---|
| Outside | 157 x 117 mm, 96 mm high with the lid 100.5 mm |
| Walls, floor, lid | 3.6 / 4 / 4.5 mm |
| Lid | 4 M3 countersunk screws into M3 heat-set inserts in inner posts, 2 notches to pry it open |
| Mass | about 440 g of solid PLA |

## Layout

- **Contactor** on a 35 mm DIN rail (Wieland WS.005.3542 cut to 70 mm), rail on two 6 mm bosses with M4 heat-set inserts. Contactor 17.5 x 90 mm, its terminals face west and east, 30 mm of wall clearance each side, 17 mm of headroom under the lid.
- **West wall**: IEC C14 inlet with fuse drawer (mains in), at the north end.
- **East wall**: NEMA 5-15R outlet Schurter 3-119-051 (to the amplifier), at the south end. The wall is thinned to 1.6 mm around it (snap-in, panel 0.8 to 1.6 mm).
- **South wall**: 8 mm hole for the 2-core 12 V coil cable (to J25 side), rubber grommet.
- Inlet and outlet are on different sides of the contactor so that their bodies do not collide with it (checked in the generator: 0 mm3 of overlap).

## Wiring (see the amplifier chapter of the documentation)

Inlet L (after the fuse) to contactor pole 1, pole 1 to outlet L. Neutral the same way through pole 2. Earth: inlet PE straight to outlet PE, not through the contactor. 1N4007 across A1/A2 (cathode on the positive terminal). Coil cable to J25.

## To check before printing

1. **Mains safety**: PLA is not flame retardant and this is up to 25 A at 115 V. A V-0 rated box (metal or flame-retardant plastic) is the safer choice; if PLA is kept, no live part may touch the walls and the earth wire must be continuous.
2. **Inlet and outlet cut-outs**: lab parts, not measured. 28 x 48 mm (inlet, 2 mm panel) and 26.2 x 47 mm (outlet) are guesses; the Schurter NR020 drawing gives the outlet cut-out. Change `C14` and `NEMA` at the top of `build_contactor_box.mjs`.
3. **Contactor size**: 17.5 wide, about 89 high (TME) and 60.8 deep (Octopart), from retailer pages. The Finder drawing is not in the repository.
4. **DIN rail hole pitch**: 50 mm with M4 inserts assumed. Check on the rail in hand.
5. **Coil cable**: J25 on the board is an SMA, so the cable needs an SMA end on the board side. Cable type not chosen.
6. No labels engraved yet (230 V warning, IN / OUT).

## Regenerate

```
cd hardware/enclosure/contactor_box
npm install
node build_contactor_box.mjs stl
```
