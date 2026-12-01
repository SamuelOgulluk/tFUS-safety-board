# Current board in LTspice (full-board transcription, 13 November netlist)

Results of the first transcription of the full KiCad topology into LTspice: the 414 references of the 8 KiCad sheets, extracted from the netlist of 13 November 2026, with mixed electrical modelling. The models of this transcription have been removed; the full-board model that replaces it is in `hardware/simulation/models/full_board`.

## What the run executed

A 2 ms start-up trial, input ramp 0 to 12 V in 1 ms, no RF emission, emergency loops closed, 50 ohm bench loads. The ARM button is not pressed. The presence of the full schematic does not mean that an emission scenario was qualified.

## Important physical limits

- OPA810: existing TI vendor model of the project. Comparators: adapted TLV3501 core used as an approximation of the TLV3502. LTC6993: existing ADI model.
- eFuses, regulators, watchdog, references, logic, DAC and relays: functional approximations inherited from the project; some thresholds and delays are assumptions. The inherited regulators do not correctly reproduce all input currents. Do NOT use this file to validate the 0.5 A budget, the inrush current or the thermal behaviour.
- ADL5511: behavioural model, not a manufacturer model. MCP3208: input capacitances only, ADC conversions and SPI protocol NOT modelled. DAC: simplified functional SPI receiver.
- STGAP: assumed 75 ns delay, assumed 12 V UVLO threshold; no validated Miller clamp, CMTI or supply-loss model. Isolated DC/DC: idealised transfer with assumed losses. TLP291: assumed CTR and dynamics.
- MOSFETs/diodes/PTC/TVS: generic models. The PTC is a cold resistance, without thermal trip. Avalanche, SOA, allowable energy, tolerance, ESR and PCB parasitics are not qualified.
- The real Tomco, the coupler and the real transducer are not part of the KiCad schematic: the bench provided does not replace them with a physical characterisation. The 50 ohm load is a bench stimulus, not an acoustic model.

This is therefore a complete transcription of the topology with mixed electrical modelling, and not a validated physical twin of each integrated circuit.
