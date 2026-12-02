# circuit_safety

RF safety board for tFUS (STM32F401 Nucleo, Tomco amplifier).

| Folder | Content |
|---|---|
| `software/` | `GUI_tfus` graphical interface (Python, MATLAB, tests) |
| `firmware/` | STM32 firmware (`firmware/stm32f401`), calibration profiles, tests |
| `hardware/` | KiCad board (`board_safety`), enclosure (`enclosure`), simulations (`simulation`), design and verification scripts (`tools`) |
| `fabrication/` | Fabrication package (Gerbers, BOM, pick and place) and purchasing documents (`purchasing`) |
| `documentation/` | Board documentation (`board_documentation`, PDF REV 1.0), bench to-do list (`todo.pdf`), references, schematics, presentations |

The scripts in `hardware/tools` and `documentation/board_documentation/src` are run from the root of this folder.

## Cloning

`software/GUI_tfus` is a submodule whose history lives on the `gui-tfus` branch of this repository:

```
git clone --recurse-submodules https://github.com/SamuelOgulluk/tFUS-safety-board.git
```

The MBN tools of the GUI also need `software/GUI_tfus/vendor/tFUS_neuronavigation` (separate clone of github.com/bastpg/tFUS_neuronavigation, not included).
