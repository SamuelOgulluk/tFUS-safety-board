# Purchasing: everything besides the assembled board

| File | Content |
|---|---|
| `Purchase_list_off-board.pdf` | the list to read: one block per part with its use, wiring and link |
| `purchase_list.md` | the same lines as a short table per supplier |
| `carts/cart_Mouser.csv`, `carts/cart_Newark.csv` | part numbers and quantities of the two main orders |
| `source/purchase_prices.csv`, `source/purchase_notes.json` | data of the PDF: edit these, then rebuild |

Rebuild the PDF from the root of the project: `python hardware/tools/purchase_list_pdf.py`. The short table and the
carts are edited by hand.

The parts of the board itself are in [`../BOM.csv`](../BOM.csv).
