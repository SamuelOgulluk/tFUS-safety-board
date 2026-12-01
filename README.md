# circuit_safety

Carte de sécurité RF pour la tFUS (STM32F401 Nucleo, amplificateur Tomco).

| Dossier | Contenu |
|---|---|
| `software/` | Interface graphique `GUI_tfus` (Python, MATLAB, tests) |
| `firmware/` | Firmware STM32 (`firmware/stm32f401`), profils de calibration, tests |
| `hardware/` | Carte KiCad (`board_safety`), boîtier (`boitier`), simulations (`simulation`), scripts de conception et de vérification (`tools`) |
| `fabrication/` | Paquets de fabrication (Gerbers, BOM, positions) et documents d'achat (`achats`) |
| `documentation/` | Documentation de la carte (`board_documentation`, PDF REV 1.0), références, schémas, audits, archives |

Les scripts de `hardware/tools` et de `documentation/board_documentation/src` se lancent depuis la racine de ce dossier.
