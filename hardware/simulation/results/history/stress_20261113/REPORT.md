# RF Safety robustness trials - 13 November 2026

## Verdict

**The board is not validated by this campaign.** 97 LTspice scenarios completed without a relaxed-tolerance warning in the retained submodels, and 400,000 analytical draws, give margins and several counter-examples. They demonstrate neither the absence of nuisance tripping, nor universal compliance with the HV limits, nor a sufficient real power budget.

The starting KiCad files are unchanged (fingerprints in campaign_manifest.json). No hardware threshold was raised to hide a defect.

## Campaign executed and files

| File to open in LTspice | Scenarios completed | Scope |
|---|---:|---|
| ht.net | 29 | 120 W; 250 kHz, 517 kHz, 1 MHz, 2 MHz; four phases; combined RC delays ±20 %; load capacitance 1/2/4 nF; short circuit/disconnection at the connector; noise on Blanking; driver delay 50/75/90 ns; amplifier ignoring GATE |
| ht_faults.net | 10 | Gate commands at 8/12/15/17 V; loss of command forced to zero; equivalent short circuits of the series or shunt path, amplifier ignoring GATE |
| rf_current.net | 28 | Ranges 100 W, 10 W, 1 W, 0.1 W; 80/90/98/105 % of power; disturbances on RF_CMP, reference and 5 V supply; 20 ns pulses |
| rf_pulses.net | 16 | 50/100/300 mV pulses, four carrier phases; reproducible pseudo-noise white(100Meg*time+1311), four amplitude factors |
| power_smooth.net | 14 | Input 8/10/12/14.5 V; varied 5 V / 3.3 V loads; ramps 20 us/1 ms/5 ms; 12 V ripple at 100 kHz, 0.1/0.5/1 V peak |

The cases are numbered from ZERO in *_cases.json and *_results.json, but from ONE in the .meas tables of the .log files. measurements.csv gathers all the SI measurements.

## 1. Error in the explanation of STOP_N

The current netlist connects EN/UVLO of the three eFuses to their respective raw inputs, not to STOP_N. STOP_N receives the FLT outputs and drives in particular MR of supervisor U18. The TPS259630 has no MR pin. **STOP_N therefore does not directly cut the three rails.** The RF stop depends on the interlock chain, to be tested separately as a whole.

The TI TPS2596 datasheet, table 3, also states that FLT is not asserted for a simple undervoltage or current limiting. An OVLO overvoltage or overheating can assert it. The old model that made FLT = NOT(power_good) was therefore incorrect on this point. The submodel power_functional.lib corrects this distinction, without claiming to simulate the thermal latch.

Source: https://www.ti.com/lit/ds/symlink/tps2596.pdf

## 2. Supplies: margins and limits

Nominal limits computed from the CURRENT resistors and I_lim = 903/R_ILM + 0.0112 A:

| Rail | Resistor | Nominal limit | Conservative range ±10.4 %, excluding resistor tolerance |
|---|---:|---:|---:|
| 6.5 V U83 | 2.05 kohm | 451.7 mA | 404.7 to 498.7 mA |
| 5 V U84 | 2.32 kohm | 400.4 mA | 358.8 to 442.1 mA |
| 3.3 V U85 | 7.87 kohm | 125.9 mA | 112.8 to 139.0 mA |

**The maxima of the two downstream rails cannot be added without exceeding the upstream one.** The LDOs essentially draw their output currents from the 6.5 V rail, to which their own currents are added.

In the power submodel, with equivalent resistive loads nominally demanding 150 mA on 5 V and 50 mA on 3.3 V: rails settled around 6.416 V, 4.966 V, 3.290 V. These are NOT measured consumptions of the board. The DC/DC converters, the Nucleo and the measurement circuits are replaced here by the swept loads.

With an equivalent 150 mA load on 3.3 V: rail around **2.771 V**. With combined demands of 350 mA on 5 V and 120 mA on 3.3 V: rails around **5.181 V / 4.764 V / 3.158 V**. The 5 V undervoltage is then expected and is not a false trip.

At the fast 20 us connection, the ideal supply of the model delivers a peak of about 16.2 A to charge the upstream capacitances. This value depends strongly on the cable impedance, the source and the idealised PTC; it is not a guaranteed prediction of the real peak. It shows that the downstream eFuses are not enough to qualify the hot connection of the 12 V.

The perfect regulation of the converter against the 100 kHz ripple is an assumption of the model: these trials do NOT validate its physical rejection or its stability.

## 3. HV and gates

In the 29 switching cases with the current delays, the maximum observed series VDS is **276.24 V**. In the 10 additional fault cases, it reaches **299.44 V**. None of these samples crosses the 600 V nominal of the component used. The older studies giving about 428 V concern other sequences and remain distinct scenarios; the present figure does not cancel them.

The terminal of the fictitious transducer reaches **270.13 V peak** in the main campaign, and 262.45 V in the frequency/phase subset without fault. **No conclusion on its real withstand is possible without its allowable voltage and its measured network.**

VGS observed between about -0.54 V and 17.01 V over the variants tested. The isolated supplies are here ideal command sources: their regulation at low load, their transients and their start-up are NOT validated.

No series/shunt overlap and no open-circuit window with RF according to the criterion VGS > 3.5 V in the 29 main cases. The criterion is a command indicator, not a proof of the real current of each MOSFET. Command faults can of course leave the switches in a different state.

The loss-of-command trials also force an RF resumption at 60 us while the commands stay at zero: an unloaded amplifier output is then observed. This bench imposes Blanking and bypasses the real interlock. It does not prove that the board rearms this way; it identifies the scenario that the interlock must forbid.

Generic MOSFET without avalanche validation, PCB parasitics absent, imposed Tomco delay, fictitious transducer: **no universal HV guarantee**. The pulsed energy and power of R174 must be compared with its datasheet, not with its sole continuous 2 W value.

## 4. Noise and trips below the setpoint

In the nominal fast detection trials at 517 kHz:

| Example profile limit | 80 % | 90 % | 98 % | 105 % |
|---|---|---|---|---|
| 100 W | No trip | No trip | Trip | Trip |
| 10 W | No trip | No trip | Trip | Trip |
| 1 W | No trip | No trip | Trip | Trip |
| 0.1 W | No trip | **Trip** | Trip | Trip |

Trip means the output of at least one comparator > 2.5 V in the 40-100 us window. The latch, CLEAR_N and the Tomco cut are not simulated in this RF bench. They are therefore detection events, not complete stop times.

At 90 W for a 100 W limit:

- 20 MHz sine of 10 mV on RF_CMP: no trip observed; 100 and 300 mV: trip.
- A positive pulse of **50 mV for 20 ns**, near a positive RF peak, is enough to produce a trip. The same pulse at three other phases tested does not produce it. 100 and 300 mV have the same phase dependence in this grid.
- Pseudo-noise on RF_CMP: no trip for factors 0.01 and 0.03; trip for factors 0.1 and 0.3. The white factors are NOT equated with a measured RMS value.
- 1 MHz sine disturbances of 10/100/300 mV on the reference or the supply: no event in this bench under the conditions retained. The voltage supervisor and the other circuits sharing these rails are not included; this does NOT prove the absence of a global stop.

The 400,000 analytical draws (100,000 per range) use independent uniform resistors ±0.1 %, reference ±0.2 %, DAC error ±1.5 mV and assumed comparator offset ±5 mV. They give a median trip power close to 95.5 % of the 100 W/1 W limits, but **86.5 %** of the 10 W/0.1 W limits. The fixed 15 mV margin of the example profile and the tolerances explain these early trips. This calculation is not a statistical certification: distributions and independence are assumptions, and the dynamics of the vendor model differ from the static calculation.

## 5. Limits and missing trials

The complete global schematic was launched: its start-up loses convergence around 1.05 ms. The initial power submodel also lost convergence at the idealised EN threshold of the LDO (~0.9 V). In power_smooth.net, the enable is regularised by an assumed ramp and the LDO currents are reported to their inputs. The 14 cases converge without tolerance relaxation, but this modification does not qualify the start-up of the real component.

The simulations completed here are therefore **subsystems**, not 97 valid simulations of all 414 components.

Not validated: real consumption budget, inrush current of the three RECOM, thermal behaviour of the LDOs/MOSFETs/PTC, transducer withstand, PCB couplings, tolerances of all the drivers, real CMTI/UVLO, ground drops, normative ESD/EFT, stuck DAC or corrupted SPI, ADC conversions, firmware/watchdog loop under load, complete start-up/rearm sequencing, Nucleo USB connection and supply back-feeds, RMS measurement of short shots, absolute calibration of the coupler and the two channels.

The RF bench simulates J1. J2 was not executed separately: a schematic symmetry does not replace a calibration or a test of its complete channel.

## Concrete priorities

1. Measure or bound the 5 V / 3.3 V consumptions and their inrush currents, with margin against the minimum limits, before choosing any threshold change.
2. Calibrate the two channels and define the margin between working power and cut-off power; do not aim for noise immunity without a defined threshold margin.
3. Obtain the maximum transducer voltage and measure the GATE/RF delays and the gates on the bench, first on a dummy load.
4. Verify in the complete circuit that loss of 15 V, a failed MOSFET, the emergency stop and the watchdog prevent any resumption; the imposed stimuli of the submodels do not demonstrate it.
5. Correct the STOP_N/eFuse descriptions and make the global model converge with justified start-up behaviours before declaring an end-to-end result.

## Reproduction and traces

The five .net files of the table belong to this historical campaign; their models have been removed and the results are kept here (`.log` files with the .meas per step, `.raw` curves, `campaign_manifest.json` with the fingerprints and the state of the sources).

Generation: hardware/tools/build_stress_20261113.py. Analysis: hardware/tools/analyse_stress_20261113.py. Report: hardware/tools/report_stress_20261113.py.

rf.net and its old results are NOT part of the 97 retained trials: a first stimulus was badly normalised between the 50 ohm source and the 75 ohm input. rf_current.net corrects this normalisation. verification.net and power.net stopped for non-convergence do not count as successes.
