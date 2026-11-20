# Executer depuis PowerShell. Tous les tests sont sequentiels (LTspice partage son lanceur).
param([string]$Python = "python")
$ErrorActionPreference = "Stop"
$taskRoot = (Resolve-Path (Join-Path $PSScriptRoot "../..")).Path
Push-Location $taskRoot
try {
  $env:LTSPICE_TIMEOUT = "240"
  & $Python tools/run_ltspice.py simulation/ltspice/tests/nominal.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/watchdog_stuck.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/watchdog_fast.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/negative_loss.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/estop.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/cal_open.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/supply_uv.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/mean_cw.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/duty_1pct.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/mean_cap_short.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/detector_stuck.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/mean_b_cap_short.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/detector_b_stuck.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/rf_j1.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/rf_j2.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/rf_below.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/rf_j1_200k.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/startup_no_ack.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/config_update.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/dac_update.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/ack_held_after_fault.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/software_reset_after_fault.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/rearm_after_fault.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/vendor_rf_2000000_1p0.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/vendor_rf_2000000_0p25.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/vendor_rf_200000_1p0.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/vendor_rf_200000_0p25.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/spi_receivers.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/adc_acquisition.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/model_ad734_op.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/model_ad734_low.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/presence_vendor.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/pump_vendor.cir
  & $Python tools/run_ltspice.py simulation/ltspice/tests/mean_rc_corners.cir
  & $Python tools/calibrate_ad734_20261029.py
  & $Python tools/report_ltspice.py
} finally { Pop-Location }
