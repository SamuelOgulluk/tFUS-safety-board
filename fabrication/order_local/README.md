# order_local: the order actually placed for this build

The complete off-board list, for anyone reproducing the board, is in [`../purchasing/`](../purchasing/README.md).
This folder is the subset to order for this build: the same lines without the parts already available.

| File | Content |
|---|---|
| `Order_list.pdf` | the list to read: summary, then one table per supplier with the links |
| `order_lines.csv` | data of the PDF |
| `cart_Mouser.csv`, `cart_Newark.csv` | part numbers and quantities of the two main orders |

| Supplier | Items | Units | Total (USD) |
|---|---|---|---|
| Mouser | 27 | 104 | 545.08 |
| Newark | 8 | 9 | 117.85 |
| Pulsar | 1 | 1 | about 433 |
| **Total** | **36** | **114** | **about 1,095.93** |

Prices read on 4 December 2026, excluding tax and shipping. Newark prices include import tariffs, Mouser adds them at
checkout. The Adafruit 2976 wire is on back order at Mouser (due 16 December 2026).

Not in this order, although in the complete list: the 20 dB attenuator, the 100 W dummy load, the C14 inlet and its
fuses, and the two 3D printing filaments. The assembled board is ordered separately from PCBWay.
