# Full circuit: functional mode (13 November)

Results of the nine scenarios of the functional version of the full-board model (414 references). Their models have been removed; the full-board model that replaces them is in `hardware/simulation/models/full_board`.

The nine cases run from 0 to 320 ms. The manual arming is held to check that a return to normal after a fault does not rearm automatically. The nominal scenario must present a continuous GATE during the verification window: a GATE that stays low cannot make the tests pass.

## Model and limits

The connections and components come from the KiCad netlist of the time. The analog macros of that folder are functional: they allow testing the start-up and the interlock without using the vendor RF models outside their supply domain. They do not prove noise, stability, thermal behaviour or physical delays.

Corrections: auxiliary input of AND U97 tied to VDD, LDO currents reported at their input, progressive LDO enable and functional UVLO floor, eFuse FLT not active for a simple UV/limitation, ADL consumption depending on the rail, functional OPA and comparators at start-up. The monostable has an assumed 1 ms hold. The drivers and isolated converters remain approximate; their UVLO, inrush current and real gate voltage remain to be measured.

The added 150 ohm loads on 5 V and 3.3 V are test loads, NOT the certified budget of the board. The firmware is not executed by LTspice; the MCU outputs are SPI/GPIO stimuli. The ADC conversions and the acoustic calibration are not modelled.
