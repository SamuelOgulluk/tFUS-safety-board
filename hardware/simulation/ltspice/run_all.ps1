# Executer depuis PowerShell. Tous les tests sont sequentiels (LTspice partage son lanceur).
param([string]$Python = "python")
$ErrorActionPreference = "Stop"
$taskRoot = (Resolve-Path (Join-Path $PSScriptRoot "../..")).Path
Push-Location $taskRoot
try {
  $env:LTSPICE_TIMEOUT = "240"
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/nominal.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/watchdog_stuck.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/watchdog_fast.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/negative_loss.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/estop.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/cal_open.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/supply_uv.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/mean_cw.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/duty_1pct.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/mean_cap_short.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/detector_stuck.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/mean_b_cap_short.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/detector_b_stuck.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/rf_j1.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/rf_j2.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/rf_below.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/rf_j1_200k.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/startup_no_ack.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/config_update.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/dac_update.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/ack_held_after_fault.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/software_reset_after_fault.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/rearm_after_fault.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/vendor_rf_2000000_1p0.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/vendor_rf_2000000_0p25.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/vendor_rf_200000_1p0.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/vendor_rf_200000_0p25.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/spi_receivers.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/adc_acquisition.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/model_ad734_op.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/model_ad734_low.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/presence_vendor.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/pump_vendor.cir
  & $Python hardware/tools/run_ltspice.py hardware/simulation/ltspice/tests/mean_rc_corners.cir
  & $Python hardware/tools/calibrate_ad734_20261029.py
  & $Python hardware/tools/report_ltspice.py
} finally { Pop-Location }
