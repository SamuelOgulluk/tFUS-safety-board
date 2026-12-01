# LTspice: filter consistency at 517 kHz, minimum 50 µs shots

## Conclusion limited to the model

The 12 trials finished in LTspice. With the ideal model described below, the current values give a reading close to steady state within the last 5 microseconds of a 50 µs shot. This result is not a guaranteed accuracy of the real component.

On the nominal shot, the average of the analog measurement at the ADC input, brought back to RF volts RMS by a simulated continuous calibration, is 0.319809 V, against 0.321081 V RMS for the real signal at the RFIN node of the model, that is -0.396 %. This error is the model error, not that of the real ADL5511.

An integration of the squared calibrated RMS measurement limited strictly to the 50 µs recovers only 80.57 % of the simulated shot energy. Extended to 250 µs after the shot, it recovers 99.88 %. This almost complete recovery comes essentially from the area conservation of the ideal filter; it does not validate the energy measured by the real circuit.

The four phases tested give an end-of-shot error from -0.396 to -0.096 %. The common ±5 % sweep of the capacitors gives about -0.335 to -0.468 %. These are not accuracy bounds: gain, offset, temperature, nonlinearity and internal filter errors remain outside the model. Going from a 10 ns to a 5 ns maximum step changes the end-of-shot error by 0.00170 percentage point.

## Circuit and assumptions

The values are checked against the export of the active schematic: R6 = 75 Ω, C18 = 100 nF, R1 = 10 kΩ, R8 = 20 kΩ, C3 = 100 pF, R40 = 100 Ω, C66 = 1 nF, fast RF branch 8.87 kΩ / 2.2 kΩ and C40 = 100 nF. The supply and the buffers are assumed ideal and already settled.

The generator has a 50 Ω source resistance and represents 0.30 V RMS incident equivalent loaded by 50 Ω, nominally 30 V RMS on the line before a 40 dB coupling. The 75 Ω in parallel with the detector modelled as 250 Ω and the fast branch give about 0.321 V RMS at the detector. This difference is a loading effect in the model, not an RMS error.

The RMS filter is represented by the square of the RF signal, 400 Ω and 22 nF + 20 pF, then a square root. The illustrative gain 1.9 and the illustrative offset 23 mV are not parameters calibrated at 517 kHz. The reading gain is corrected by comparison with a continuous 1 ms simulation, over the last 50 whole periods; the zero is subtracted before squaring the readings. The ADC is not digitised: only its analog input signal and the RC networks before it are modelled.

FLT1 (10 kΩ, 1 nF + 5 pF), FLT2 (400 Ω, 4.7 nF + 0.4 pF) and FLT3 (250 Ω, 8.2 nF + 0.8 pF) are represented as separate diagnostic branches, with ideal detection buffers. They are not artificially cascaded in the RMS path. Their full interaction with the internal algorithm of the component is therefore not validated. The manufacturer page consulted offers S-parameters but no usable ADL5511 transient macromodel was identified.

The trials include 10, 50, 100, 200 and 1000 µs; four phases for 50 µs; two common capacitor variations; a twice finer step and a 50 µs ON / 50 µs OFF train. For the train, the energy is compared over a whole period: counting an isolated "tail" would include the following shots and would be wrong.

## Consequences for the future firmware

An amplitude reading during the shot should be synchronised towards its end; the model does not check that the eight-channel ADC scan reaches this 5 µs window. For power averages, avoid arbitrarily truncating the readings at RF stop: also process the decay or characterise a correction. Calibration and characterisation of the shots on the real component remain indispensable. No capacitor, schematic, PCB or firmware change is made.

## Reproduce

The LTspice trial files and the analysis scripts (`build_adl_517k_50us.py`, `run_adl_517k_50us.py`, `analyze_adl_517k_50us.py` in `hardware/tools`) belong to this historical campaign; its models have been removed and only the results are kept here (logs, plots and `.json` files).

Sources: [ADL5511, description and filter equations](https://www.analog.com/media/en/technical-documentation/data-sheets/adl5511.pdf), [manufacturer resources](https://www.analog.com/en/products/adl5511.html). The old full-board simulations remain historical and are not reused to conclude here.
