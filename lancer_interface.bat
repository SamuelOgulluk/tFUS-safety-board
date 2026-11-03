@echo off
rem Double-clic : ouvre la console de securite tFUS (Python), MBN reste en MATLAB.
cd /d "%~dp0"
py -c "import PySide6, pyqtgraph, numpy" 2>nul || (
    echo Librairies manquantes, installation...
    py -m pip install -r python\requirements.txt || (pause & exit /b 1)
)
start "" pyw open_interface.py
