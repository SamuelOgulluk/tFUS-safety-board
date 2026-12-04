# -*- coding: utf-8 -*-
"""Narrative of the functional groups (part B: fast detection, RMS, ADC, amplifier interface, cut-off, MCU interface)."""
from content_a import C, c

# ====================================================================== FAST RF DETECTION
c('D1', r"Amplified buffer of channel J1 (incident wave). It brings the detected RF to the comparators with a switchable gain (range).",
  [r"U12 (OPA810): input AC-coupled by C40 (\nF{100}) and R11 (\kO{2.49}), biased to \net{VBIAS\_RF} by R12 (\kO{10}); output \net{RF\_BUF} through R10 (\Om{560}) to \net{RF\_CMP}.",
   r"Gain set by R154 (\kO{2.00}) and R155 (\kO{1}); U77A (TMUX1136) connects the bottom of R155 either to \net{VBIAS\_RF} (gain 3, sensitive range) or to \net{RF\_BUF} (gain 1, normal range), selected by \net{GAIN\_J1\_ACT}.",
   r"R158 (\kO{100}) pulls \net{GAIN\_J1\_ACT} to GND; C32, C35, C158 decouple the supplies. TP13 = \net{RF\_SENSE\_BIASED}."],
  eq=(r"G_{sens} = 1+\frac{R_{154}}{R_{155}} = 1+\frac{2.00}{1} = 3\qquad G_{norm}=1",
      r"f_{c,\,HP} = \frac{1}{2\pi\,(R_{11}+R_{12})\,C_{40}} = \frac{1}{2\pi\times12.49\,\mathrm{k\Omega}\times100\,\mathrm{nF}} = 127\ \mathrm{Hz}"),
  adj=(r"Gain: R154/R155. Bias: R12/R13/R14. Range: U77, driven by the range latch (D7).",),
  timing=(r"The input high-pass corner (127 Hz) is far below the useful band (hundreds of kHz to a few MHz).",),
  notes=(r"AC-coupled input: the response to short pulses depends on $C_{40}(R_{11}+R_{12})$ (see the robustness simulation).",
         r"Gain and threshold compensate between ranges: check each range at calibration."))

c('D2', r"Amplified buffer of channel J2 (reflected wave): same structure as D1 with a higher sensitive gain, and the shared range switch U77.",
  [r"U32 (OPA810): C81 (\nF{100}) + R60 (\kO{2.49}); bias R61 (\kO{10}) to \net{VBIAS\_RF}; gain $1+R_{156}/R_{157} = 10.1$; output \net{RF2\_BUF} through R62 (\Om{560}) to \net{RF2\_CMP}.",
   r"U77 (TMUX1136, two switches): section A for J1, section B for J2, each selected by its range latch; C158 decouples U77.",
   r"R159 (\kO{100}) pulls \net{GAIN\_J2\_ACT} to GND. TP29 = \net{RF2\_CMP}."],
  adj=(r"R156/R157: gain. R61: bias.",),
  timing=(r"Same input filter as D1.",),
  notes=(r"The sensitive gain of J2 (10.1) is higher than that of J1 (3): each channel is calibrated with its own coefficient.",))

c('D3', r"2.5 V reference (REF3025), RF bias (\net{VBIAS\_RF}) and the comparator U14 that detects RF activity.",
  [r"U38 (REF3025): 2.5 V from +5 V; C97 (\uF{1}) on the output; \net{HW\_REF2V5} feeds the threshold dividers and the bias.",
   r"R13 = R14 = \kO{10} divide \net{HW\_REF2V5}: \net{VBIAS\_RF} = 1.25 V; C41 (\nF{100}) and C42 (\uF{1}) decouple it. TP6, TP14 = \net{VBIAS\_RF}.",
   r"U14 (TLV3502, two comparators): compares \net{RF\_CMP} with \net{V\_DET\_HI} and \net{V\_DET\_LO}; the two outputs are OR-ed by U76 into \net{RF\_EVENTS}. R113 (\kO{10}) isolates the copy \net{RF\_EVENTS\_MON}."],
  eq=(r"V_{BIAS\_RF} = V_{REF}\,\frac{R_{14}}{R_{13}+R_{14}} = 2.5\times\frac{10}{20} = 1.25\ \mathrm{V}",),
  adj=(r"R13/R14: bias point. V\_DET\_*: see D5.",),
  timing=(r"Response time of the TLV3502: about 4.5 ns (datasheet).",),
  notes=(r"The bias point must stay stable: any disturbance on \net{VBIAS\_RF} shifts every threshold.",
         r"Check the stock of the REF3025 before ordering."))

c('D4', r"DAC80504: supplies the four high/low thresholds for J1 and J2, programmed by the STM32 over SPI.",
  [r"U17: four outputs \net{DAC\_J1\_HI}, \net{DAC\_J1\_LO}, \net{DAC\_J2\_HI}, \net{DAC\_J2\_LO}; internal 2.5 V reference \net{VREF\_2V5} (C46, \uF{1}); SPI2 bus; \net{DAC\_CS\_N} and \net{DAC\_LDAC\_N} pulled up by R28, R29 (\kO{10}); R30, R31 (\kO{10}) pull SCK and MOSI to GND.",
   r"C43, C44, C45, C191, C193: decoupling. TP5 = \net{VREF\_2V5}.",
   r"The DAC is protected by \net{CONFIG\_VALID}: arming requires \net{DAC\_CS\_N} and \net{DAC\_LDAC\_N} at valid levels (U75A)."],
  adj=(r"Thresholds: DAC codes written by the firmware (calibration profile).",),
  timing=(r"DAC settling: a few microseconds. SPI clock up to 5 MHz (firmware).",),
  notes=(r"The DAC is the only source of the thresholds: a wrong code is a wrong threshold. The firmware reads the thresholds back through the ADC (channels CH2 to CH5).",
         r"The SPI bus is shared with the MCP3208: the two devices use different SPI modes (the firmware changes CPHA between them)."))

c('D5', r"Over-limit detection of channel J1: the buffered RF voltage is compared with a high and a low threshold; any crossing asserts \net{OV1\_TRIP}.",
  [r"U13 (TLV3502, two comparators) compares \net{RF\_CMP} with \net{V\_OV\_HI} and \net{V\_OV\_LO}. C202 (\pF{10}) is an optional footprint (not fitted): fit it only if the measured noise on \net{RF\_CMP} requires it; it slows the detection, so re-measure the cut-off delay afterwards.",
   r"Each threshold is a Thevenin combination: high = DAC through R15 (\kO{2}), reference through R109 (\kO{1.78}), GND through R110 (\kO{30.1}); low = DAC through R16 (\kO{2}), reference through R111 (\kO{30.1}), GND through R112 (\kO{1.78}). C47--C50 (\nF{1}) filter the thresholds.",
   r"Activity-detection thresholds \net{V\_DET\_HI}/\net{V\_DET\_LO}: chain R76 (\kO{4.99}) -- R77 (\Om{237}) -- RV1 (\kO{1}) $\parallel$ R78 (\kO{1}) -- R79 (\kO{4.99}) between 2.5 V and GND.",
   r"Test points: TP1 \net{V\_OV\_HI}, TP2 \net{V\_OV\_LO}, TP3 \net{V\_DET\_HI}, TP4 \net{V\_DET\_LO}."],
  eq=(r"V_{OV\_HI} = 1.2826+0.4566\,V_{DAC\_J1\_HI}\qquad V_{OV\_LO} = 0.0758+0.4566\,V_{DAC\_J1\_LO}",
      r"V_{OV\_HI}\in[1.28,\,2.42]\ \mathrm{V}\quad V_{OV\_LO}\in[0.08,\,1.22]\ \mathrm{V}\quad\text{for}\ V_{DAC}\in[0,\,2.5]\ \mathrm{V}",
      r"V_{DET\_HI}=1.279\ldots1.336\ \mathrm{V}\qquad V_{DET\_LO}=1.221\ldots1.164\ \mathrm{V}\quad(\pm29\ \text{to}\ \pm86\ \mathrm{mV}\ \text{around}\ 1.25\ \mathrm{V})"),
  adj=(r"RV1 (\kO{1}): width of the RF-activity window (from $\pm$29 to $\pm$86 mV around 1.25 V), adjusted at the bench. $V_{OV}$ thresholds: DAC codes of the firmware.",),
  timing=(r"Each threshold is filtered by 1 nF with the equivalent resistance $R_{15}\parallel R_{109}\parallel R_{110} = 0.91$ k$\Omega$: time constant 0.91 $\mu$s.",),
  notes=(r"Simulated noise on \net{RF\_CMP}: 82 $\mu$V RMS (normal range) and 268 $\mu$V (sensitive range), far below the margins ($\geq$3 mV at 98\,\% of the threshold).",
         r"A 100 mV, 20 ns pulse on \net{RF\_CMP} trips at 90\,\% of the threshold: coupling of switching noise onto this node is the main risk (see layout)."))

c('D6', r"Over-limit detection of channel J2: same structure as D5.",
  [r"U33 (TLV3502): thresholds \net{V\_OV2\_HI}/\net{V\_OV2\_LO} from \net{DAC\_J2\_*} through R17, R18 (\kO{2}) and the dividers R114--R117 (\kO{1.78} / \kO{30.1}); C203 (\pF{10}, optional, not fitted); C84--C92 filter and decouple. Outputs combined by U76 into \net{OV2\_TRIP}.",
   r"R118 (\kO{47}) isolates the copy \net{OV2\_TRIP\_MON} (STM32 and J16). TP27, TP28 = thresholds, TP29 = \net{RF2\_CMP}, TP30 = \net{OV2\_TRIP}."],
  eq=(r"V_{OV2\_HI} = 1.2826+0.4566\,V_{DAC\_J2\_HI}\qquad V_{OV2\_LO} = 0.0758+0.4566\,V_{DAC\_J2\_LO}",),
  adj=(r"Thresholds: \net{DAC\_J2\_*} codes.",), timing=(r"Same order of magnitude as D5.",),
  notes=(r"Same remarks as D5.",))

c('D7', r"Combined fault, range latches and \net{OV\_TRIP}: combines the comparator outputs and memorises the active range.",
  [r"U76 (74LVC32): \net{OV1\_TRIP} = U13A OR U13B; \net{OV2\_TRIP} = U33A OR U33B; \net{OV\_TRIP} = \net{OV1\_TRIP} OR \net{OV2\_TRIP}; \net{RF\_EVENTS} = U14A OR U14B. R119 (\kO{47}) isolates \net{OV\_TRIP\_MON}.",
   r"U78 (74HC74, D flip-flops): range latches \net{GAIN\_J1\_ACT} / \net{GAIN\_J2\_ACT}, set from \net{GAIN\_Jx\_REQ}, cleared by \net{PWR5\_OK} and \net{CONFIG\_VALID}.",
   r"U79 (74LVC2G86, XOR) + U82 (inverters): \net{GAIN\_Jx\_OK} = request XOR inverted feedback: fails if the actual range differs from the request.",
   r"J16 (1$\times$6): range readback and \net{OV2\_TRIP\_MON}. R160, R161 (\kO{10}) pull the requests to GND. TP15 = \net{OV\_TRIP}."],
  adj=(r"No hardware adjustment.",),
  timing=(r"74LVC32 propagation: a few ns; 74HC74: tens of ns.",),
  notes=(r"At power-up the range latches must be in a known state (reset through \net{CONFIG\_VALID} / \net{PWR5\_OK}).",
         r"\net{GAIN\_Jx\_OK} feed \net{CLEAR\_N}: an inconsistent range prevents arming."))

# ====================================================================== RMS
for jid, name, u, ref, rin, flt in (
        ('M1', 'J1 (incident)', 'U8', 'R1 (\\kO{4.99}) / R8 (\\kO{20})', ('R6', 'C18', 'J1'), 'FLT1: C19 \\nF{1} to GND; FLT2: C26 \\nF{4.7}; FLT3: C24 \\nF{8.2}; FLT4: C22 \\nF{22} (the last three to +5 V)'),
        ('M2', 'J2 (reflected)', 'U9', 'R2 (\\kO{4.99}) / R9 (\\kO{20})', ('R7', 'C20', 'J2'), 'FLT1: C21 \\nF{1} to GND; FLT2: C25 \\nF{4.7}; FLT3: C23 \\nF{22} ; FLT4: C27 \\nF{8.2} (see the schematic for the exact pin assignment)')):
    k = jid[1]
    c(jid, r"RMS measurement of channel %s with an ADL5511 detector (%s). The output \net{Analog%s} is read by the STM32 and by the MCP3208." % (name, u, k),
      [r"%s (SMA): RF input, \Om{75} termination %s to GND, coupling %s (\nF{100})." % (rin[2], rin[0], rin[1]),
       r"%s (ADL5511): RMS-responding detector; averaging capacitors on FLT1 to FLT4 (%s)." % (u, flt),
       r"Output: divider %s to \net{Analog%s}; C%s (\pF{100}) filters it; test point TP%s and header J1%s (\net{VRMS\_J%s\_RAW}). Supply decoupled by C%s, C%s." % (ref, k, '3' if k == '1' else '4', '11' if k == '1' else '12', '0' if k == '1' else '1', k, '28' if k == '1' else '29', '30' if k == '1' else '31'),
       r"ENBL is driven by \net{RF\_RMS\_EN5V} (M3)."],
      eq=(r"V_{Analog} = V_{RMS}\,\frac{R_8}{R_1+R_8} = V_{RMS}\times\frac{20}{24.99} = 0.80\,V_{RMS}",
          r"V_{RMS}\approx a\sqrt{P} + b\ \ (\text{profile coefficients: }a = 89.57\ \mathrm{mV/\sqrt{W}},\ b = 15.33\ \mathrm{mV};\ \text{placeholders until calibration})"),
      adj=(r"FLT capacitors set the response time (see timing).",),
      timing=(r"The response time is set by the FLT capacitors; the RMS detector is slow compared with the fast comparator detection (D1--D6): it serves the average-power measurement, not the fast cut-off.",
              r"LTspice behavioural model at 517 kHz, 50 $\mu$s pulses: about $-$0.4\,\% error on the last 5 $\mu$s after DC calibration; integrating the squared calibrated signal over the 50 $\mu$s recovers about 80.6\,\% of the energy, so the decay after the pulse must be taken into account."),
      notes=(r"A slow detector can underestimate a short pulse: the firmware checks the average-power limit conservatively (bounded by the instantaneous ceiling and the GATE time).",
             r"The ADL5511 needs ENBL $\geq$ 3.6 V: the enable is a buffered 5 V signal (M3)."))

c('M3', r"Enable of the RMS detectors: inverts \net{PWR5\_OK\_N} into a firm 5 V level.",
  [r"U66 (SN74AHCT1G14, 5 V supply): \net{RF\_RMS\_EN5V} = NOT \net{PWR5\_OK\_N} = \net{PWR5\_OK}; C130 (\nF{100})."],
  timing=(r"Propagation: a few ns.",), notes=(r"The 5 V level is required (ENBL $\geq$ 3.6 V).",))

# ====================================================================== ADC
c('A1', r"MCP3208 12-bit, 8-channel ADC with its 3.0 V reference (REF3030).",
  [r"U28: SPI2 bus; chip select \net{ADC\_CS\_N} pulled up by R52 (\kO{10}); R53 (\Om{100}) in series on MISO.",
   r"U30 (REF3030): \net{ADC\_REF\_3V} with C76 (\uF{1}); decoupling C74, C75, C77--C80. TP16 = \net{ADC\_REF\_3V}."],
  eq=(r"\mathrm{LSB} = \frac{3.0\ \mathrm{V}}{4096} = 0.73\ \mathrm{mV}",),
  timing=(r"The firmware reads one channel per millisecond (full 8-channel scan = 8 ms); SPI clock 625 kHz.",),
  notes=(r"The 3.0 V reference is close to the 3.3 V rail: check that \net{ADC\_REF\_3V} stays below VDD (0.3 V margin).",))

c('A2', r"Channels CH0 and CH1: buffered copies of the two RMS measurements to the ADC (U29A/B) and to the STM32.",
  [r"U29A/B (MCP6004) as followers on \net{Analog1} / \net{Analog2}; R40, R41 (\Om{100}) + C66, C67 (\nF{1}) filter the ADC inputs; R136, R137 (\kO{1}) to \net{Analog1\_MCU} / \net{Analog2\_MCU} (PA0, PA1).",
   r"TP17, TP18 = \net{ADC\_CH0}, \net{ADC\_CH1}."],
  eq=(r"R_{40}C_{66} = 100\,\Omega\times1\,\mathrm{nF} = 100\ \mathrm{ns}",),
  timing=(r"ADC input filter 100 ns.",),
  notes=(r"The MCP6004 runs at 3.3 V: its input/output range must cover the maximum RMS voltage (check that \net{Analog1/2} stays below about 3 V).",))

c('A3', r"Channels CH2 to CH5: readback of the four thresholds (\net{V\_OV\_HI}, \net{V\_OV\_LO}, \net{V\_OV2\_HI}, \net{V\_OV2\_LO}) by the ADC.",
  [r"R42--R45 (\kO{1}) + C68--C71 (\nF{100}): input filters. TP19--TP22 = \net{ADC\_CH2}...\net{ADC\_CH5}."],
  eq=(r"\tau = 1\,\mathrm{k\Omega}\times100\,\mathrm{nF} = 100\ \mu\mathrm{s}",),
  timing=(r"Filter 100 $\mu$s.",),
  notes=(r"Lets the firmware verify that the thresholds written to the DAC are really present; tolerance 10 mV.",))

c('A4', r"Channels CH6 and CH7: monitoring of the +5 V and +3.3 V rails by the ADC (divided by two).",
  [r"U29C/D as followers; R48/R49 (\kO{10}/\kO{10}): $V_{5V}/2$; R50/R51 (\kO{10}/\kO{10}): $V_{3.3V}/2$; R46, R47 (\kO{1}) + C72, C73 (\nF{100}). TP23, TP24 = \net{ADC\_CH6}, \net{ADC\_CH7}."],
  eq=(r"V_{rail} = 2\,V_{ADC}",), timing=(r"Filter: $1\,\mathrm{k\Omega}\times100\,\mathrm{nF} = 100\ \mu$s.",),
  notes=(r"Control measurement (not critical): a reading error does not cut the RF.",))

c('A5', r"Feedback of the input and output GATE signals to the STM32 and to the hardware logic.",
  [r"U31 (74LVC2G17, Schmitt): inputs from \net{TXgateIn} (R54, \kO{1}) and \net{TXgateOut} (R55, \kO{1}); outputs \net{GATE\_IN\_MON} (R56, \kO{10}) and \net{GATE\_OUT\_MON} / \net{HW\_GATE\_ACTUAL} (R57, \kO{10}); R58, R59 (\kO{100}) pull the monitor lines to GND. TP25, TP26 = monitor lines."],
  timing=(r"Propagation: a few ns. The firmware timestamps both edges with TIM4 (1 $\mu$s resolution).",),
  notes=(r"Both rising and falling edges must be measured: a GATE stuck high must be detected.",))

# ====================================================================== AMPLIFIER INTERFACE
c('T1', r"Interface with the amplifier: GATE input (J6) and GATE output (J7), ANDed with Blanking.",
  [r"J6 (BNC): generator GATE (\net{TXgateIn}); J7 (BNC): GATE to the amplifier (\net{TXgateOut}).",
   r"U27 (SN74AHCT1G08): \net{TOMCO\_GATE\_DRV} = \net{TXgateIn} AND \net{Blanking}; R35 (\Om{33}) in series to J7; R36, R37, R38 (\kO{10}) pull \net{TXgateIn}, \net{TXgateOut} and \net{Blanking} to GND; C65 (\nF{100})."],
  eq=(r"\mathrm{TXgateOut} = \mathrm{TXgateIn}\wedge\mathrm{Blanking}",),
  timing=(r"AHCT1G08 propagation: about 5--8 ns. Tomco GATE (datasheet): falling-edge delay 500 ns typical (no maximum given), fall time 150 ns; rising-edge delay 1 ms typical, rise time 300 ns.",),
  notes=(r"A low GATE means blanking: the AND gate forces GATE low as soon as Blanking is low.",
         r"If Blanking floats at power-up, R38 pulls it to GND: safe state."))

c('T2', r"Emergency stop channel 2 and SHUTDOWN command of the Tomco amplifier: the PhotoMOS relay U4 connects the Tomco auxiliary 5 V to SHUTDOWN through the emergency loop.",
  [r"Q1 (DMN3404L) switches the LED of U4 from \net{ARMED}: R33 (\Om{100}) gate series, R34 (\kO{10}) gate pull-down; the LED path is +5 V $\rightarrow$ U4 anode, U4 cathode $\rightarrow$ R216 (\Om{301}) $\rightarrow$ \net{SSR\_RETURN} (Q1 drain). D1 (1N4148WS) clamps the node to +5 V.",
   r"U4 (Panasonic AQZ192 PhotoMOS, 1 Form A): output pin 11 = \net{TOMCO\_AUX5\_AU} (+), pin 14 = \net{TOMCO\_SHUTDOWN\_N} ($-$).",
   r"Loop: Tomco auxiliary 5 V (J13 pin 1, DB25 pin 18) $\rightarrow$ J19 (NC contact, channel 2) $\rightarrow$ \net{ESTOP2\_A} $\rightarrow$ M8 socket J28 $\rightarrow$ \net{TOMCO\_AUX5\_AU} $\rightarrow$ U4 $\rightarrow$ \net{TOMCO\_SHUTDOWN\_N} $\rightarrow$ J13 pin 2 (DB25 pin 19). R39 (\kO{1}) pulls SHUTDOWN to the Tomco ground (J13 pin 3): an open path = stop.",
   r"C14 (\uF{10}) and C15 (\nF{100}) decouple the +5 V of the LED."],
  eq=(r"I_{LED} \approx \frac{5\ \mathrm{V}-V_F}{R_{216}} \approx \frac{5-1.17}{301} \approx 12.7\ \mathrm{mA}\quad(10.7\text{ to }14.2\ \mathrm{mA}\ \text{over rail and }V_F\text{; datasheet range }10\text{ to }30\ \mathrm{mA})",),
  timing=(r"AQZ192 (datasheet): turn-on 1.0 ms typical (3 ms maximum), turn-off 0.11 ms typical (1 ms maximum), at most 0.5 operations per second. The SHUTDOWN response of the amplifier itself is not given in its datasheet.",),
  notes=(r"If \net{ARMED} falls, U4 opens: SHUTDOWN falls and the Tomco stops (positive safety). Without a plug in J28 the path is open.",
         r"D1 must be oriented with its cathode to +5 V (check on the board)."))

# ====================================================================== TRANSDUCER CUT-OFF
c('C1', r"RF path: series switch (Q2/Q3) in series with the transducer, damped shunt (Q4/Q5 + R174) in parallel, protection TVS.",
  [r"J21 (BNC): amplifier input \net{RF\_AMP\_IN}; J22 (BNC): output to the transducer.",
   r"Q2, Q3 (IPA60R360P7, 600 V, back to back): series switch, gate \net{SER\_G}, common source \net{SER\_SRC}.",
   r"Q4, Q5 + R174 (\Om{4.7}, 2 W): damped shunt to GND, gate \net{SHT\_G}, common source \net{SHT\_SRC}.",
   r"D4 (1.5KE200CA): bidirectional TVS across the transducer output; stand-off voltage 171 V, breakdown 190--210 V, clamping 274 V at 5.5 A (datasheet)."],
  eq=(r"V_{rms}=\sqrt{P R} = \sqrt{120\times50} = 77\ \mathrm{V}\qquad P_{R174} = \frac{V_{rms}^2}{4.7\,\Omega}\approx1.3\ \mathrm{kW}\ \ (\text{if RF were present})",),
  adj=(r"R174: damping of the shunt (\Om{4.7}).",),
  timing=(r"See C2: series open \SOrange{} $\mu$s after Blanking, shunt closed \SCrange{} $\mu$s, series closed \SCLrange{} $\mu$s after resume (tolerance study, chapter~\ref{ch:sim}).",),
  notes=(r"R174 (2 W) cannot withstand any RF: at 120 W into 50 $\Omega$ it would dissipate about 1.3 kW. It is protected by the sequence ``blanking first, shunt closed only after the RF has decayed''. Do not shorten the C2 delays without re-running the simulation.",
         r"D4 must stay inactive in normal operation (peak voltage below its 171 V stand-off voltage); the peak voltages of the system are given by the simulations."))

c('C2', r"Timing of the commands derived from Blanking: the dummy load closes at once; the series switch opens after about 1 $\mu$s (\SOrange{} $\mu$s); the shunt closes afterwards (\SCrange{} $\mu$s).",
  [r"Series: R183 (\kO{1}) with C182 (\nF{1.2}, C0G); D5 (BAT46) is not fitted (no fast opening); U93 (Schmitt) drives U86.",
   r"Shunt: U92 inverts \net{Blanking} into \net{TRX\_BLK\_N}; R184 (\kO{1}) with C184 (\nF{3.3}) and D6 (fast discharge); U94 drives U89.",
   r"C181, C183, C185 (\nF{100}) decouple. TP31 = \net{SER\_CMD}, TP32 = \net{SHT\_CMD}."],
  eq=(r"\tau_{ser} = R_{183}C_{182} = 1\,\mathrm{k\Omega}\times1.2\,\mathrm{nF} = 1.2\ \mu\mathrm{s}\qquad \tau_{sht} = R_{184}C_{184} = 3.3\ \mu\mathrm{s}",),
  adj=(r"C182, C184, C198: delays. The order rules (series open before shunt closed, shunt open before series closed, dummy load last to open) depend on them: any change requires a new tolerance study (chapter~\ref{ch:sim}).",),
  timing=(r"Tolerance study with the datasheet Schmitt thresholds (200\,000 boards): series open \SOrange{} $\mu$s, shunt closed \SCrange{} $\mu$s, smallest margin shunt minus series \GAPmc{} ns (random draws) and \GAPcorner{} ns (extreme corner), no overlap. On resume: shunt open about 0.1 $\mu$s, series closed \SCLrange{} $\mu$s, dummy load open \DOrange{} $\mu$s. The nominal LTspice run (symmetric 1.65 V thresholds, C182 = 1.5 nF) gives 82 / 1136 / 1606 ns.",),
  notes=(r"Unmeasured assumption: driver and MOSFET response 40--120 ns. Measure the gate delays with two differential probes (bench checklist).",
         r"The full-board LTspice campaign (60 W bursts, 130 W overpower) gives up to 269 V on VDS and 209 V at the transducer node behind its matched network. These are not guaranteed limits of the real transducer.",
         r"A resume delay of 3.4 $\mu$s would lower the simulated maximum VDS to 208.2 V without removing the dummy-transducer overvoltage; the circuit does not include it."))

c('C3', r"Isolated driver of the series switch: STGAP2SCM (U86) powered by an isolated 5 V to 12 V DC-DC converter (U87).",
  [r"U86: IN+ driven by U93, output through R175 (\Om{4.7}) to \net{SER\_G}; R176 (\kO{10}) pulls the gate to the source; R195 (\kO{1.3}) loads \net{SER\_VH} with the minimum load of the converter; D7 (18 V zener) protects the gate.",
   r"U87 (Murata MEJ1S0512SC): 5 V $\rightarrow$ 12 V, 1 W, 83 mA; C174 (\uF{2.2}) + C175 (\nF{100}) on \net{SER\_VH}; C176 (\uF{4.7}) + C173 (\nF{100}) on the 5 V side.",
   r"U88 (TLP291): gate-state feedback; R177 (\kO{2.2}) on the LED, R178 (\kO{2.2}) pull-up of \net{SER\_ON\_FB\_N}."],
  eq=(r"I_{G,\,peak}\approx\frac{12\ \mathrm{V}}{R_{175}+R_{int}} \approx\frac{12}{4.7+2}\approx1.8\ \mathrm{A}",),
  adj=(r"R175: gate switching speed. R177: LED current of the feedback.",),
  timing=(r"Driver delay: about 75 ns (assumption to verify). Gate charge of the IPD60R360P7: about 20 nC.",),
  notes=(r"Murata MEJ1 datasheet: unregulated output, load regulation 4.5\,\% typical (7\,\% maximum) between 10\,\% and 100\,\% load; no minimum load. This board loads the converter with only about 1.5 mA (driver quiescent current), about 2\,\% of the 83 mA rating. With the 12 V model (MEJ1S0512SC) the unloaded output stays between about 11.4 and 14 V: inside the driver range (9.6--26 V), above its UVLO (9.6 V maximum turn-on) and far from the 18 V zener D7. The optional R195 does not change this (converter output resistance about 12 $\Omega$). Check voltage and $V_{GS}$ at start-up, no load and operation.",
         r"The isolated return is the common source of the MOSFETs: any connection of this node to ground outside the intended path creates a dangerous current path."))

c('C4', r"Isolated driver of the damped shunt: same structure as C3 (U89, U90, U91).",
  [r"U89 STGAP2SCM; U90 Murata MEJ1S0512SC; U91 TLP291; R179 (\Om{4.7}), R180 (\kO{10}), R181 (\kO{2.2}), R182 (\kO{2.2}), R196 (\kO{1.3}, minimum load of the converter); D8 (18 V zener); C177--C180."],
  adj=(r"As C3.",), timing=(r"As C3.",), notes=(r"As C3.",))

c('C5', r"Dummy load: closes immediately on Blanking so that the amplifier sees a load during the switching; switch (Q7/Q8) toward BNC J23, command U101 + R189/D12/C198, driver U99.",
  [r"U101 (74LVC1G14): \net{DUM\_CMD} = NOT \net{DUM\_N}; \net{DUM\_N} = Blanking filtered by R189 (\kO{1}) / C198 (\nF{3.3}); D12 gives fast closing and delayed opening.",
   r"U99 (STGAP2SCM): drives \net{DUM\_G} through R187 (\Om{4.7}); R188 (\kO{10}) gate pull-down, R197 (\kO{1.3}) converter minimum load, D11 (18 V zener), C197 (\nF{100}).",
   r"Q7, Q8 (IPA60R360P7): switch between \net{RF\_AMP\_IN} and \net{DUM\_LOAD} (J23)."],
  adj=(r"C198: opening delay at resume (\nF{3.3}).",),
  timing=(r"Closes at 82 ns after Blanking falls and opens at 1616 ns after it rises in the nominal simulation, which assumes a stiff Blanking source.",),
  notes=(r"The dummy load is rated 100 W while the Tomco can deliver about 120 W: check dissipation and duty."))

c('C6', r"Isolated 12 V supply of the dummy-load driver: DC-DC U100 (Murata) and its capacitors.",
  [r"U100: 5 V to \net{DUM\_VH}; C194 (\uF{2.2}) + C195 (\nF{100}) on VH; C196 (\uF{4.7}) on +5 V."],
  timing=(r"Unregulated converter (datasheet: $\pm$5\,\% at full load, +10\,\% at 10\,\% load): expected 11.4 to 14 V at the very light load of this board; to be measured.",),
  notes=(r"Isolation voltage 5.2 kVDC: keep the PCB clearance (1.25 mm rule on high-voltage nets).",))

c('C7', r"State check of the switches: \net{TRX\_CUT\_OK} = 1 when the series and shunt switches are in the state commanded by Blanking (eighth condition of CLEAR\_N).",
  [r"U95 and U96 (74LVC1G86 XOR) compare each active-low feedback with the expected command; U97 (AND) combines them; R185 (\kO{47}) + C189 (\nF{4.7}) filter; U98 (Schmitt) produces \net{TRX\_CUT\_OK}.",
   r"D7, D8 (BZT52C18): 18 V gate zeners on \net{SER\_G}, \net{SHT\_G}; C186--C188, C190 decoupling. TP33 = \net{TRX\_CUT\_OK}."],
  eq=(r"\tau = R_{185}C_{189} = 47\,\mathrm{k\Omega}\times4.7\,\mathrm{nF} = 221\ \mu\mathrm{s}",),
  timing=(r"Filter 221 $\mu$s: longer than the switch-over and than the turn-off time of the feedback optocouplers (about 70 $\mu$s with the 2.2 k$\Omega$ pull-ups R178 and R182, datasheet curve).",),
  notes=(r"Both ON and OFF states of the series and shunt switches are checked after filtering. A supply loss is detected only if it prevents the expected state.",
         r"The feedback observes the gate voltage: it does not prove drain-source opening, and it does not cover the dummy load, which has no state feedback."))

# ====================================================================== NUCLEO / MCU INTERFACE
c('N1', r"BNC input J24 for the MRI TR signal, isolated by an optocoupler, read by timer TIM4\_CH1 of the Nucleo (PB6) and sent to the PC.",
  [r"J24 (BNC) $\rightarrow$ R190 (\Om{470}) $\rightarrow$ LED of U102 (TLP291), with D13 (1N4148WS) in anti-parallel; LED current $=(5-1.2)/470 = 8$ mA.",
   r"Phototransistor output: R191 (\kO{2.2}) to +3.3 V; U103 (74LVC1G14) regenerates a clean edge; \net{TR\_IN} goes to J15 pin 18 (PB6). C200 (\nF{100}). TP34 = \net{TR\_IN}."],
  eq=(r"I_{LED} = \frac{5-1.2}{470} \approx 8\ \mathrm{mA}",),
  adj=(r"No hardware adjustment. Firmware: 3.2 $\mu$s input filter, rejection of edges closer than 200 $\mu$s.",),
  timing=(r"Rising-edge delay 0.05--0.12 $\mu$s (nominal), 3.5 $\mu$s worst case (2.4 V high level, CTR 0.7). The falling edge is delayed by 5--26 $\mu$s (no consequence: only the rising edge is used).",),
  notes=(r"Functional isolation only (optocoupler plus a copper-free zone under the MRI side): not medical-grade isolation.",
         r"Input: TTL 0--5 V; above about 23 V the LED exceeds its 50 mA maximum: add protection if the source is not guaranteed."))

c('N2', r"2$\times$19 female sockets for the Nucleo F401RE (J14 = CN7, J15 = CN10) and the three M2 nylon standoffs.",
  [r"J14, J15 carry the Nucleo above the board; the used pins are listed in Table~\ref{tab:nucleopins}.",
   r"H1--H3: M2 nylon standoffs supporting the Nucleo."],
  notes=(r"Keep the volume under the Nucleo outline free of tall components (BNC, relays).",
         r"The pad numbers are swapped pairwise with respect to the official CN7/CN10 numbers: use Table~\ref{tab:nucleopins}."))

c('S1', r"Amplifier mains contactor channel (PA\_PWR): the board switches its 12 V onto J25 through a PhotoMOS, to feed the coil of an external 2-pole contactor. No mains voltage enters the board.",
  [r"U104 (74LVC1G11, 3-input AND): \net{PA\_PWR\_REQ} (PC10, J14 pin 2) AND \net{PWR5\_OK} AND \net{WD\_OK}. R192 (\kO{100}) holds \net{PA\_PWR\_REQ} low at start-up; C201 (\nF{100}) decouples U104.",
   r"U104 output (TP35 = \net{PA\_PWR\_CMD}) $\rightarrow$ R194 (\Om{270}) $\rightarrow$ LED of U106 (Panasonic AQY212GS PhotoMOS, 60 V, about 1.5 kV isolation) $\rightarrow$ contact of U106.",
   r"Power path: \net{+12V} $\rightarrow$ F2 (1206L025/24 PTC, 0.25 A hold) $\rightarrow$ R218 (\Om{4.7}, 2512) $\rightarrow$ contact of U106 $\rightarrow$ centre of the BNC J25; the shield is GND. F2 and R218 keep a shorted cable within the rating of U106 (3 A for 100 ms).",
   r"Off the board: a BNC cable feeds the 12 V coil of the Finder 22.32.0.012.4320 contactor (coil about 2.2 W; centre = A1, shield = A2). \textbf{Fit a flyback diode across the coil terminals in the mains box} (reverse-biased in normal operation): the Finder coil has an internal varistor, but its clamp voltage is not given and the PhotoMOS withstands 60 V. Board unpowered, in fault, or request removed: J25 is no longer fed and the contactor drops."],
  eq=(r"\mathrm{PA\_PWR\_CMD} = \mathrm{PA\_PWR\_REQ}\wedge\mathrm{PWR5\_OK}\wedge\mathrm{WD\_OK}",
      r"I_{LED}\approx\frac{3.3-1.2}{270}\approx7.8\ \mathrm{mA}"),
  timing=(r"No hardware delay: the contactor opens more than 10 ms after the gate blanking and SHUTDOWN (ns to $\mu$s), so the RF is already off.",),
  notes=(r"Amplifier inrush (Tomco): 25 A at 115 V, 40 A at 230 V, 1 kVA maximum, 110--240 V. The contactor making capacity at that inrush must be confirmed on its datasheet.",
         r"Tomco procedure: stop = RF off (STOP), then the amplifier is disabled and shut down, then \texttt{PA\_POWER 0}, then mains; start-up is the reverse. The firmware refuses \texttt{START} until the request has been active for 2 s.",
         r"U106 footprint SO-4 4.4$\times$3.9 mm: confirm the land pattern on the Panasonic datasheet before ordering."))

c('S2', r"Supply rail monitor: four dividers feed free ADC pins of the STM32, independent of the board regulators.",
  [r"+12 V: R198 (\kO{47}) / R199 (\kO{10}) $\rightarrow$ \net{RAIL\_12V\_MON} (PC5, J15 pin 5), C204 (\nF{100}).",
   r"+6.5 V: R200 (\kO{22}) / R201 (\kO{10}) $\rightarrow$ \net{RAIL\_6V5\_MON} (PA6, J15 pin 14), C205.",
   r"+5 V: R202 / R203 (\kO{10}/\kO{10}) $\rightarrow$ \net{RAIL\_5V\_MON} (PA7, J15 pin 16), C206.",
   r"+3.3 V: R204 / R205 (\kO{10}/\kO{10}) $\rightarrow$ \net{RAIL\_3V3\_MON} (PB1, J15 pin 23), C207."],
  eq=(r"V_{pin}=V_{rail}\frac{R_{low}}{R_{high}+R_{low}}:\quad k_{12}=0.175,\ k_{6.5}=0.3125,\ k_5=0.5,\ k_{3.3}=0.5",
      r"V_{rail,\,max}=\frac{3.3\ \mathrm{V}}{k}:\ 18.8\ \mathrm{V},\ 10.6\ \mathrm{V},\ 6.6\ \mathrm{V},\ 6.6\ \mathrm{V}"),
  timing=(r"Each divider with its 100 nF forms a low-pass of 190--320 Hz (source resistance 5--8 k$\Omega$): the measurement is slow and averaged by design.",),
  notes=(r"Firmware windows: 12 V 9.0--14.5 V; 6.5 V 6.0--7.0 V; 5 V 4.75--5.25 V; 3.3 V 3.0--3.55 V. After configuration, two consecutive out-of-window readings raise fault F\_RAIL.",
         r"The Nucleo supply is also measured (from VREFINT); the Nucleo is powered through the ST-LINK USB with jumper JP5 on U5V so that it survives a board rail failure."))

c('S3', r"Readback of the RF detection threshold and of the conditions of CLEAR\_N to the MCU (diagnostics only).",
  [r"\net{V\_DET\_HI} $\rightarrow$ R206 (\kO{10}) $\rightarrow$ \net{V\_DET\_HI\_MON} (C208, \nF{100}) $\rightarrow$ PC4 (J15 pin 33). The half-window of the detector is $V_{DET\_HI}-1.25$ V (the divider is symmetric).",
   r"47 k$\Omega$ copies of the conditions that feed U74A: \net{PWR5\_OK} (R207, PA11), \net{HW\_SUPPLY\_OK} (R208, PA12), \net{TRX\_CUT\_OK} (R209, PC12), \net{CLEAR\_N} (R210, PD2), \net{CONFIG\_OK} (R211, PC11); \net{WD\_OK\_MON} on PB7."],
  notes=(r"\net{GAIN\_Jx\_OK} are deduced from the requested and observed ranges and \net{OV\_OK} from \net{OV\_TRIP\_MON}. These copies cut nothing: they tell the PC which condition is missing.",))

c('S4', r"Front-panel indicators: four LEDs driven by a single 74AHCT14, independent of the STM32.",
  [r"Each LED: +5 V $\rightarrow$ 470 $\Omega$ resistor $\rightarrow$ LED $\rightarrow$ inverter output (current sink). The inputs are high-impedance and load no safety signal. With no power no LED lights.",
   r"Green D14 (OK): lit when \net{CLEAR\_N} = 1 (U107A output \net{LED\_OK\_N}). Red D15 (FAULT): lit when \net{CLEAR\_N} = 0 (U107B, input \net{LED\_OK\_N}). Yellow D16 (ARMED): lit when \net{Blanking} = 1. Blue D17 (RF): lit when \net{RF\_PRESENT} = 1; the signal follows the RF events and stays high about 10 $\mu$s after the last one, so the LED is on for the whole of a continuous emission (a 1 s sonication lights it for 1 s) and flickers at the burst duty cycle with pulsed emission.",
   r"R212--R215 (\Om{470}); C209 (\nF{100}) decouples U107. The two unused inverters have grounded inputs."],
  eq=(r"I_{LED}\approx\frac{5-V_F-0.1}{470}\approx6\ \mathrm{mA}\ (\text{green, red, yellow})\ \ /\ \ 4\ \mathrm{mA}\ (\text{blue})",),
  notes=(r"The red LED may light together with the others (for example the yellow LED during a fault is impossible because Blanking requires CLEAR\_N).",
         r"LEDs are through-hole 5 mm parts on the board; light reaches the lid through a transparent PETG light-guide plate."))

c('S5', r"Panel buttons, M8 emergency-stop sockets and 12 V jack: all detachable so that the enclosure opens easily.",
  [r"J30 (JST XH 2-pin) STOP\_BTN in parallel with SW1 (\net{STOP\_N} / GND). J31 ARM\_BTN in parallel with SW2 (+3.3 V / \net{ARM\_SW}).",
   r"J32 PWR\_BTN in series in the jack path: J29 $\rightarrow$ \net{+12V\_JACK} $\rightarrow$ power button $\rightarrow$ \net{+12V\_IN}. Without a mating plug the jack does not power the board (J4 stays in parallel).",
   r"J29 (CUI PJ-102AH): 12 V DC jack, 2.0 mm centre pin, 5.5 mm outer diameter, centre positive.",
   r"J27, J28 (Amphenol LTW M8S-03PMMR-SF8001): M8 3-pin sockets in series with the emergency loops of channel 1 (\net{ESTOP1\_A}/\net{ESTOP1\_B}) and channel 2 (\net{ESTOP2\_A}/\net{TOMCO\_AUX5\_AU}); footprint pads 1, 2 and 3 are the connector pins 1, 4 and 3; pins 1 and 3 are used and pin 4 is not connected. A loop-back plug or an external button closes the loop; without a plug the loop is open (stop)."],
  notes=(r"Wiring of the push-buttons and of the e-stop head is shown in the wiring figures of this chapter.",))
