# Purchasing: everything besides the assembled board

| File | Content |
|---|---|
| `Purchase_list_off-board.pdf` | the list to read: summary, then one table per supplier with the links |
| `purchase_list.md` | the same lines as a short table per supplier |
| `carts/cart_Mouser.csv`, `carts/cart_Newark.csv` | part numbers and quantities of the two main orders |
| `source/purchase_prices.csv` | data of the PDF: edit it, then rebuild |
| `source/purchase_notes.json` | where each part goes and how it is wired (not printed in the PDF) |

Rebuild the PDF from the root of the project: `python hardware/tools/purchase_list_pdf.py`. The short table and the
carts are edited by hand.

The parts of the board itself are in [`../BOM.csv`](../BOM.csv).
