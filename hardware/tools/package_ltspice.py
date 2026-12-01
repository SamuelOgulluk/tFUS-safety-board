"""Native LTspice launch sheets and reproducible, local entry points."""
from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parents[2];P=ROOT/'hardware/simulation/ltspice'
entries=[('carte_complete','nominal','Demarrage et fonctionnement nominal',.7),('moyenne_10s','mean_cw','Depassement de la moyenne analogique J1',7),('redondance_filtre_A','mean_cap_short','Filtre A court-circuite : coupure par la voie B',7),('securite_RF_J1','rf_j1','Depassement RF sur J1 apres armement',.50006)]
for entry,case,title,end in entries:
 text=(P/'tests'/f'{case}.cir').read_text().replace('.include ../','.include ')
 text='\n'.join(x for x in text.splitlines() if x.strip().lower()!='.end')+'\n'
 analysis=[x for x in text.splitlines() if x.startswith(('.tran ','.options '))]
 circuit='\n'.join(x for x in text.splitlines() if not x.startswith(('.tran ','.options ','.save ','.meas ')))+'\n'
 (P/f'scenario_{case}.inc').write_text(circuit,encoding='ascii')
 (P/f'{entry}.net').write_text(text+'\n.end\n',encoding='ascii')
 asc=f'''Version 4
SHEET 1 1300 1080
TEXT 48 32 Left 3 ;CARTE DE SECURITE - LTspice
TEXT 48 80 Left 2 ;{title}
TEXT 48 128 Left 2 ;356 reperes / 6 feuilles - connexions extraites des schemas KiCad
RECTANGLE Normal 48 208 408 320
RECTANGLE Normal 464 208 824 320
RECTANGLE Normal 880 208 1240 320
RECTANGLE Normal 48 400 408 512
RECTANGLE Normal 464 400 824 512
RECTANGLE Normal 880 400 1240 512
TEXT 72 232 Left 2 ;Alimentations et connecteurs
TEXT 72 272 Left 2 ;+12 V / +5 V / +3.3 V / NEG12
TEXT 488 232 Left 2 ;RMS J1 A / J1 B / J2
TEXT 488 272 Left 2 ;ADL5511 - modele comportemental
TEXT 904 232 Left 2 ;Detection RF J1 et J2
TEXT 904 272 Left 2 ;Fenetre de seuils et DAC
TEXT 72 424 Left 2 ;Interverrouillage materiel
TEXT 72 464 Left 2 ;Watchdog / moyenne / memoire
TEXT 488 424 Left 2 ;Interface amplificateur TOMCO
TEXT 488 464 Left 2 ;Autorisation et contacts isoles
TEXT 904 424 Left 2 ;Monitoring ADC huit voies
TEXT 904 464 Left 2 ;STM32 remplace par un stimulus
TEXT 48 568 Left 2 !.include scenario_{case}.inc
TEXT 48 632 Left 2 ;Cliquer Run. Les courbes sont configurees dans le fichier .plt associe.
TEXT 48 680 Left 2 ;Netlist detaillee : board_slow.inc / board_functional_fast.inc
TEXT 48 728 Left 2 ;Modeles et limites par composant : coverage.csv. Resultats : RAPPORT.md.
TEXT 48 792 Left 2 ;Modele fonctionnel de developpement ; aucune qualification medicale.
'''
 asc=asc.replace('TEXT 48 632','TEXT 48 800').replace('TEXT 48 680','TEXT 48 848').replace('TEXT 48 728','TEXT 48 896').replace('TEXT 48 792','TEXT 48 960')
 asc+='TEXT 48 616 Left 2 !'+r'\n'.join(analysis)+'\n'
 asc+='TEXT 48 688 Left 2 !'+r'\n'.join(['.save V(ARMED) V(CLEAR_N) V(TXgateOut) V(Blanking) V(WD_OK)', '.save V(AVG_J1_POWER_BUFFER) V(AVG_B_POWER_BUFFER) V(AVG_J1_LIMIT)', '.save V(AVG_A_OK) V(AVG_B_OK) V(VRMS_J1_RAW) V(VRMS_J1_B_RAW) V(OV_TRIP)'])+'\n'
 (P/f'{entry}.asc').write_text(asc,encoding='ascii')
 panes=[(['V(ARMED)','V(CLEAR_N)','V(TXgateOut)'],0,5.5),(['V(AVG_J1_POWER_BUFFER)','V(AVG_B_POWER_BUFFER)','V(AVG_J1_LIMIT)'],.24,.28),(['V(AVG_A_OK)','V(AVG_B_OK)','V(WD_OK)'],0,3.5)]
 plot='[Transient Analysis]\n{\n   Npanes: 3\n'
 for nodes,lo,hi in panes:
  traces=' '.join('{'+str(524290+i)+',0,"'+n+'"}' for i,n in enumerate(nodes))
  plot+=f'''   {{
      traces: {len(nodes)} {traces}
      X: (' ',0,0,{end/10:.10g},{end:.10g})
      Y[0]: (' ',0,{lo},{(hi-lo)/10},{hi})
      Y[1]: ('_',0,1e+308,0,-1e+308)
      Volts: (' ',0,0,1,{lo},{(hi-lo)/10},{hi})
      Log: 0 0 0
      GridStyle: 1
   }}
'''
 (P/f'{entry}.plt').write_text(plot+'}\n',encoding='ascii')
 (P/'tests'/f'{case}.plt').write_text(plot+'}\n',encoding='ascii')
suite=json.loads((P/'cases.json').read_text())
names=[c['name'] for c in suite]+['vendor_rf_2000000_1p0','vendor_rf_2000000_0p25','vendor_rf_200000_1p0','vendor_rf_200000_0p25','spi_receivers','adc_acquisition','model_ad734_op','model_ad734_low','presence_vendor','pump_vendor','mean_rc_corners']
ps='''# Executer depuis PowerShell. Tous les tests sont sequentiels (LTspice partage son lanceur).
param([string]$Python = "python")
$ErrorActionPreference = "Stop"
$taskRoot = (Resolve-Path (Join-Path $PSScriptRoot "../..")).Path
Push-Location $taskRoot
try {
  $env:LTSPICE_TIMEOUT = "240"
'''
for n in names:ps+=f'  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/{n}.cir\n'
ps+='  & $Python hardware/tools/calibrate_ad734_20261029.py\n  & $Python hardware/tools/report_ltspice.py\n} finally { Pop-Location }\n'
(P/'run_all.ps1').write_text(ps,encoding='utf-8-sig')
files=list((ROOT/'hardware/board_safety').glob('*.kicad_sch'))
(P/'hardware_hashes.json').parent.mkdir(exist_ok=True)
(P/'hardware_hashes.json').write_text(json.dumps({x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in files},indent=2))
print(f'Created {len(entries)} native LTspice launch sheets, plot configurations, and sequential test runner.')

# Short aliases also avoid Windows/LTspice failures observed on some open filenames.
for old,new in [("carte_complete","carte"),("moyenne_10s","moyenne"),("securite_RF_J1","rf"),("redondance_filtre_A","redondance")]:
 for ext in ["asc","plt","net"]:(P/f"{new}.{ext}").write_bytes((P/f"{old}.{ext}").read_bytes())
