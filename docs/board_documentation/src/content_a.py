# -*- coding: utf-8 -*-
r"""Narrative of the functional groups (part A: power supplies and safety logic). LaTeX strings.
Macros: net{NAME}, kO{4.7} (kOhm), Om{330}, MO{1}, nF{100}, uF{10}, pF{22}, V{5}, mV{80}, mA{8}, us{1}, ns{82}, ms{4}."""
C = {}


def c(i, role, how, eq=(), adj=('No adjustment.',), timing=('No intrinsic timing.',), notes=()):
    C[i] = dict(role=role, how=list(how), eq=list(eq), adj=list(adj), timing=list(timing), notes=list(notes))


# ====================================================================== POWER
c('P1', r"Brings the 12 V onto the board and protects it: resettable fuse, surge clamp and reverse-polarity protection.",
  [r"J4 (5.08 mm screw terminal): pin 2 = \net{+12V_IN}, pin 1 = GND. The 12 V jack J29 reaches the same node \emph{through the power pushbutton connector J32} (section~\ref{sec:S5}); J4 is wired in parallel and does \emph{not} pass through J32.",
   r"F1 (PTC, 1.1 A hold, 2.2 A trip, 16 V max) separates \net{+12V_IN} from \net{+12V_F}.",
   r"D9 (SMBJ15A, 15 V unidirectional TVS) clamps surges after the fuse.",
   r"Q6 (DMP3099L P-MOSFET): source on the board side (\net{+12V}), drain on the fuse side (\net{+12V_F}); R186 (\kO{100}) holds the gate at GND (conducting), D10 (15 V zener) limits $V_{GS}$. With reversed polarity Q6 turns off.",
   r"C1 (\uF{10}) and C2 (\nF{100}) decouple the 12 V rail."],
  adj=("No adjustment.",),
  timing=(r"PTC trip time: about a second at 5 A, much longer at 2--3 A (not critical).",
          r"Input capacitance C1 + C2 + C161 is about \uF{20}: inrush limited only by the supply and cable impedance."),
  notes=(r"Maximum input voltage 16 V (PTC rating). The TVS clamps near 24 V, above what the PTC withstands continuously: never supply more than 15 V.",
         r"Hot-plugging a ceramic input capacitor through a cable inductance can ring up to roughly $2\times12$ V: check the peak with a laboratory supply at first connection.",
         r"J4 is the hard 12 V entry (no power switch); the pushbutton only controls the jack path."))

c('P2', r"Step-down module (TRACO TSR 0.5-2465) from 12 V to 6.5 V. It reduces the dissipation of the 5 V and 3.3 V linear regulators.",
  [r"U80: input \net{+12V}, output \net{+6V5\_RAW}, rated 0.5 A.",
   r"C161 (\uF{10}, $\geq$25 V) on the input, C162 (\uF{10}, $\geq$16 V) on the output."],
  timing=(r"Start-up and output ripple: see the TSR 0.5 datasheet (switching ripple at several hundred kHz).",),
  notes=(r"The 0.5 A module feeds both the 5 V regulator (U7) and the 3.3 V regulator (U1). Total board current at start-up and in operation must be measured with a current-limited supply.",
         r"The three isolated DC-DC converters (U87, U90, U100) are fed from +5 V: their inrush adds to the capacitor inrush."))

c('P3', r"Protects \net{+6V5}: U83 (TPS259630) limits current and cuts the output on overvoltage (OVLO). Its fault output \net{FLT} is wired to \net{STOP\_N}.",
  [r"U83: OVLO set by R165 (\kO{49.9}) / R166 (\kO{10}); current limit set by R167 (\kO{2.05}) on pin ILM, with an optional footprint R217 in parallel; ramp-up slope set by C167 (\nF{33}) on dV/dT.",
   r"C168 (\uF{47}, 16 V) on the output."],
  eq=(r"V_{OVLO} = 1.2\,\mathrm{V}\times\frac{R_{165}+R_{166}}{R_{166}} = 1.2\times\frac{59.9}{10} = 7.19\ \mathrm{V}",
      r"I_{LIM} \approx \frac{903}{R_{167}[\Omega]} + 0.0112 = \frac{903}{2050} + 0.0112 = 0.45\ \mathrm{A}\quad\text{(matches the TPS2596 datasheet table: 0.247 A at 3.83 k}\Omega\text{, 0.125 A at 7.87 k}\Omega\text{; tolerance }\pm9\,\%\text{)}"),
  adj=(r"R167: current limit. R165/R166: overvoltage threshold. C167: output ramp time.",),
  timing=(r"Output ramp time is set by C167 (dV/dT table of the datasheet). The inrush of the downstream capacitors, including C168, is limited by this slope.",),
  notes=(r"FLT pulls \net{STOP\_N} low on a fault; \net{STOP\_N} does not drive the eFuse enables. A pure undervoltage or current limitation does not assert FLT.",
         r"With the tolerances the limit is 0.41 to 0.50 A, at or below the 0.5 A rating of U80. If the board trips at start-up or in normal operation, fit R217 (\kO{6.19}, 0603) in parallel with R167: the equivalent \kO{1.54} restores a limit of 0.54 to 0.66 A.",
         r"First bench check: start-up waveform of +6.5 V (no overshoot, no restart cycling)."))

c('P4', r"5 V linear regulator (TPS7A2601) fed from the 6.5 V rail.",
  [r"U7: adjustable output set by R138 (\kO{30.9}) / R139 (\kO{10.2}).",
   r"C12 (\uF{2.2}, $\geq$25 V) on the input side (+6.5 V), C13 (\uF{4.7}, $\geq$16 V) on \net{+5V\_RAW}, C5 (\nF{330}) on the feedback network."],
  eq=(r"V_{out} = 1.24\,\mathrm{V}\times\left(1+\frac{R_{138}}{R_{139}}\right) = 1.24\times\left(1+\frac{30.9}{10.2}\right) = 5.00\ \mathrm{V}",
      r"P_{diss} = (6.5-5.0)\,\mathrm{V}\times I = 0.45\ \mathrm{W}\ \text{at}\ 0.3\ \mathrm{A}"),
  adj=(r"R138/R139: output voltage.",),
  timing=(r"Start-up: a few hundred microseconds (datasheet).",),
  notes=(r"The WSON package needs copper under its thermal pad to dissipate 0.45 W.",
         r"The regulator requires an effective output capacitance $\geq 1\ \mu$F; ceramic capacitors lose capacitance under DC bias, so check the effective value."))

c('P5', r"Protects \net{+5V}: U84 cuts on overvoltage and limits current. \net{FLT} is wired to \net{STOP\_N}.",
  [r"U84: OVLO by R168 (\kO{34}) / R169 (\kO{10}); current limit by R170 (\kO{1.82}); ramp by C169 (\nF{33}).",
   r"C16 (\uF{10}) and C17 (\nF{100}) decouple the input; C170 (\uF{47}, 16 V) on the output."],
  eq=(r"V_{OVLO} = 1.2\times\frac{34+10}{10} = 5.28\ \mathrm{V}",
      r"I_{LIM} \approx \frac{903}{1820}+0.0112 = 0.51\ \mathrm{A}"),
  adj=(r"R170: current limit. R168/R169: overvoltage threshold. C169: ramp.",),
  timing=(r"Charging of the 5 V capacitors at power-up is limited by the dV/dT slope set by C169.",),
  notes=(r"The ADL5511 detectors, the isolated DC-DC converters and the logic powered from this rail must not operate before the rail is inside its window (supervisors L1/L2).",
         r"A current limit alone does not assert FLT."))

c('P6', r"3.3 V linear regulator (MIC5239-3.3) fed from the 6.5 V rail, followed by its own eFuse U85.",
  [r"U1: \net{+6V5} to \net{+3V3\_RAW}; output capacitor C6 (\uF{4.7}, at least \uF{3.3} required).",
   r"U85: OVLO by R171 (\kO{20.5}) / R172 (\kO{10}); current limit by R173 (\kO{3.83}); ramp by C171 (\nF{33}); C172 (\uF{47}, 16 V) on the output. \net{FLT} to \net{STOP\_N}."],
  eq=(r"V_{OVLO} = 1.2\times\frac{20.5+10}{10} = 3.66\ \mathrm{V}",
      r"I_{LIM} \approx \frac{903}{3830}+0.0112 = 0.25\ \mathrm{A}",
      r"P_{diss} = (6.5-3.3)\,\mathrm{V}\times I = 0.32\ \mathrm{W}\ \text{at}\ 100\ \mathrm{mA}"),
  adj=(r"R173: current limit. R171/R172: overvoltage threshold. C171: ramp.",),
  timing=(r"Ramp of the 3.3 V rail set by C171.",),
  notes=(r"The 3.3 V rail feeds the safety logic, the DAC and the ADC: its cut-off by U85 puts the board in the safe state (intended).",
         r"The SOT-223 package dissipation depends on the copper area."))

c('P7', r"Interface connectors to the STM32 (J5) and observation header (J9), with pull-downs on the critical signals.",
  [r"J5 (2$\times$16): signals to the STM32, see Appendix~\ref{app:conn}. J9 (2$\times$10): observation of \net{WD}, \net{Out}, \net{RESERVED\_RESET}, \net{CONFIG\_VALID}, \net{WD\_OK\_MON}, \net{Blanking\_MON}, each followed by a ground pin.",
   r"R3, R4, R5 (\kO{10}) pull \net{WD}, \net{Out} and \net{RESERVED\_RESET} to GND: the STM32 outputs read low (safe) while the firmware is not running."],
  timing=(r"The STM32 must keep \net{Out} and \net{CONFIG\_VALID} low at start-up and kick \net{WD} within the window of section~\ref{sec:L6}.",),
  notes=(r"In the final assembly the Nucleo plugs in through J14/J15 (section~\ref{sec:N2}); J5 gives access to the same signals for a stand-alone MCU board. Do not drive the same signals from J5 and from the Nucleo at the same time.",))

# ====================================================================== SAFETY LOGIC
c('L1', r"Monitors the 5 V rail and handles the STOP button. Its stop bus \net{STOP\_N} is the common stop signal of the whole board; U18 turns it into \net{PWR5\_OK}.",
  [r"U18 (TPS3808G01): 5 V divider R19 (\kO{100}) / R20 (\kO{10}) on SENSE. Its manual-reset input (MR) is \net{STOP\_N}: whenever \net{STOP\_N} is low, \net{PWR5\_OK} is held low. C52 (\nF{33}) on CT sets the release delay; C51 (\nF{1}) filters SENSE.",
   r"\net{STOP\_N} is an open-drain wired bus pulled low by: SW1 and J30 (STOP buttons), U63, U64, U65 (supply windows), U81 (external stop), U83, U84, U85 (eFuse fault outputs). R25 (\kO{10}) pulls it up to +3.3 V.",
   r"R21 (\kO{10}) pulls \net{PWR5\_OK} up to +3.3 V."],
  eq=(r"V_{5V,\,trip} = 0.405\ \mathrm{V}\times\frac{R_{19}+R_{20}}{R_{20}} = 0.405\times 11 = 4.46\ \mathrm{V}",),
  adj=(r"R19/R20: undervoltage threshold. C52: release delay of \net{PWR5\_OK}.",),
  timing=(r"Release delay of \net{PWR5\_OK}: $t_d\approx5.5\ \mathrm{ms/nF}\times C_T+0.5$ ms, about 0.18 s with C52 = \nF{33} (TPS3808 datasheet, $\pm$40\,\%).",),
  notes=(r"The 4.46 V threshold is lower than the 5 V window of L2 (UV 4.81 V): U18 is a redundant monitor.",
         r"Because \net{STOP\_N} is shared by many open-drain outputs, check that none of them holds it low at start-up."))

c('L2', r"Voltage window on the 5 V rail: two separate supervisors (U64 undervoltage, U63 overvoltage) with outputs on \net{STOP\_N}.",
  [r"U63 (overvoltage): divider R148 (\Om{536}) / R149 (\kO{1}) to SENSE.",
   r"U64 (undervoltage): divider R146 (\Om{487}) / R147 (\kO{1}) to SENSE.",
   r"TPS3702AX33 with SET tied to +3.3 V (datasheet Table 10-2): UV 3.23 V and OV 3.37 V on SENSE, accuracy $\pm$0.9\,\% over temperature, hysteresis 0.55\,\%.",
   r"C134, C135 (\nF{100}) decouple the supply pins."],
  eq=(r"V_{5V,\,UV} = 3.23\times\frac{487+1000}{1000} = 4.80\ \mathrm{V}\qquad V_{5V,\,OV} = 3.37\times\frac{536+1000}{1000} = 5.18\ \mathrm{V}",),
  adj=(r"R146/R147: undervoltage threshold. R148/R149: overvoltage threshold.",),
  timing=(r"Detection delay: see the TPS3702 datasheet (tens of microseconds to milliseconds depending on overdrive).",),
  notes=(r"The regulated 5 V is 4.93--5.06 V: the thresholds leave about 120 mV below and 110 mV above. The 0.1\,\% tolerance of the resistors matters.",))

c('L3', r"Monitors the 3.3 V rail and the 2.5 V reference. A fault drives \net{HW\_SUPPLY\_OK} low.",
  [r"U44 (TPS3808G01) monitors 3.3 V through R83 (\kO{63.4}) / R84 (\kO{10}).",
   r"U45 (TPS3808G01) monitors the 2.5 V reference \net{HW\_REF2V5} through R85 (\kO{48.7}) / R86 (\kO{10}).",
   r"C103, C106 (\nF{1}) filter SENSE; C105, C108 (\nF{10}) on CT set the release delay; C104, C107 (\nF{100}) decouple.",
   r"R87 (\kO{10}) pulls the shared open-drain output \net{HW\_SUPPLY\_OK} up to +3.3 V."],
  eq=(r"V_{3.3V,\,trip} = 0.405\times\frac{63.4+10}{10} = 2.97\ \mathrm{V}\qquad V_{2.5V,\,trip} = 0.405\times\frac{48.7+10}{10} = 2.38\ \mathrm{V}",),
  adj=(r"R83/R84 and R85/R86: thresholds. C105/C108: release delay.",),
  timing=(r"Release delay $\approx5.5\ \mathrm{ms/nF}\times C_T+0.5$ ms: about 56 ms with CT = \nF{10} (TPS3808 datasheet, $\pm$40\,\%).",),
  notes=(r"The 2.5 V reference is 4.9\,\% above its threshold: a drift of the REF3025 ($\pm0.2\,\%$) does not trip, a 5\,\% drop does.",
         r"Check the availability of the TPS3808 before ordering (long lead time reported)."))

c('L4', r"Voltage window on the 12 V input (TPS3700): a fault is signalled on \net{STOP\_N} when the 12 V leaves its range.",
  [r"U65: INA+ from R150 (\kO{237}) / R151 (\kO{10}), ratio 0.0405; INB$-$ from R152 (\kO{348}) / R153 (\kO{10}), ratio 0.0279.",
   r"Both outputs are connected to \net{STOP\_N}. C136 (\nF{100}) decouples U65."],
  eq=(r"V_{12V,\,UV} = \frac{0.4\ \mathrm{V}}{0.0405} \approx 9.9\ \mathrm{V}\qquad V_{12V,\,OV} = \frac{0.4\ \mathrm{V}}{0.0279} \approx 14.3\ \mathrm{V}",),
  adj=(r"R150/R151: lower threshold. R152/R153: upper threshold.",),
  timing=(r"Threshold accuracy $\pm$1\,\% over temperature (TPS3700 datasheet).",),
  notes=(r"The 12 V input cannot exceed 16 V (PTC); the upper threshold of about 14.3 V is a safety margin.",
         r"If the thresholds are changed, recompute both ratios (threshold input 0.4 V)."))

c('L5', r"External emergency stop, channel 1: a normally-closed loop. An open loop (wire cut or button pressed) pulls \net{STOP\_N} low.",
  [r"The loop runs from J18 (screw terminal) through the M8 socket J27 (pins 1--3, section~\ref{sec:S5}): \net{+3.3V} $\rightarrow$ R162 (\kO{1}) $\rightarrow$ \net{ESTOP1\_B} $\rightarrow$ J27 $\rightarrow$ \net{ESTOP1\_A} $\rightarrow$ J18 $\rightarrow$ node J18 pin 1.",
   r"R163 (\kO{10}) and C163 (\nF{100}) pull that node to GND. With the loop closed it sits at about +3.3 V$\times$10/11 = 3.0 V; with the loop open R163 pulls it to GND.",
   r"U81 (74LVC1G07, open drain) senses the node: closed loop $\rightarrow$ output released; open loop $\rightarrow$ output pulls \net{STOP\_N} low. C164 (\nF{100}) decouples U81."],
  timing=(r"Input filter: $R_{163}C_{163} = 10\,\mathrm{k\Omega}\times100\,\mathrm{nF} = 1\ \mathrm{ms}$.",),
  notes=(r"Fail-safe: a missing plug, a cut wire or a pressed button all open the loop. Without a plug in J27 the loop is open.",
         r"Check at the bench with the real button the voltage at J18 and the propagation to \net{STOP\_N}."))

c('L6', r"Hardware watchdog (TPS3430): if the STM32 does not toggle \net{WD} inside the window, \net{WD\_OK} goes low and the board falls back to safe.",
  [r"U43: \net{WD} on WDI (falling edges); CWD and CRST tied to +3.3 V through R80, R81 (\kO{10}) (default timing); WDO = \net{WD\_OK}.",
   r"R82 (\kO{10}) pulls \net{WD\_OK} up; R122 (\kO{47}) isolates the copy \net{WD\_OK\_MON} (J9, MCU); C102 (\nF{100}) decouples."],
  adj=(r"Times are fixed by the CWD/CRST pins.",),
  timing=(r"TPS3430 with SET0 = SET1 = 1 and CWD to VDD through \kO{10} (datasheet): lower boundary 1.48--2.22 ms, upper boundary 9.35--12.65 ms. A kick period between 2.22 and 9.35 ms never trips; the firmware period is 4 ms.",),
  notes=(r"The firmware loop must keep kicking even when interrupts are loaded (TR capture, ADC).",
         r"The watchdog does not detect an MCU that kicks correctly but computes wrongly: the other interlocks cover that."))

c('L7', r"RF presence: keeps \net{RF\_PRESENT} high for a while after RF activity (LTC6993). Arming is refused while RF is present.",
  [r"U46 (LTC6993-2): triggered by \net{RF\_EVENTS}; R88 (\kO{499}) on SET sets the pulse width; C109 (\nF{100}) decouples.",
   r"U47 (74HC32, OR): \net{HW\_RF\_ACTIVITY} = \net{RF\_PRESENT} OR \net{HW\_GATE\_ACTUAL}; \net{HW\_BUSY} = \net{HW\_RF\_ACTIVITY} OR \net{Out}. Unused gates have grounded inputs.",
   r"R123 (\kO{47}) isolates the copy \net{RF\_PRESENT\_MON}. TP8 = \net{RF\_PRESENT}."],
  adj=(r"R88: pulse width of \net{RF\_PRESENT} (formula below); the DIV pin is tied to GND, so $N_{DIV}=1$.",),
  timing=(r"LTC6993-2 (rising-edge, retriggerable; datasheet): $t_{OUT}=N_{DIV}\,R_{SET}/50\,\mathrm{k\Omega}\times1\ \mu\mathrm{s}$ with $N_{DIV}=1$ (DIV pin to GND): 9.98 $\mu$s $\pm$6\,\%. \net{RF\_PRESENT} therefore stays high only about 10 $\mu$s after the last RF event (the 517 kHz events retrigger it every 2 $\mu$s). A longer hold needs a resistor divider on the DIV pin (for example 1~M$\Omega$ / 392~k$\Omega$: $N_{DIV}=4096$, about 41 ms) and is a layout change.",),
  notes=(r"\net{RF\_PRESENT} also drives the blue front-panel LED (section~\ref{sec:S4}).",))

c('L8', r"Manual arming: the ARM button (SW2 or the external J31) produces a clean edge \net{HW\_ACK} that clocks the arming latch.",
  [r"SW2 connects +3.3 V to \net{ARM\_SW}; R105 (\kO{10}) pulls \net{ARM\_SW} to GND; J31 (JST XH) is wired in parallel for the lid button.",
   r"R124 (\kO{22}) + C126 (\uF{1}) filter the contact; U53 (SN74HC14 Schmitt trigger) regenerates \net{HW\_ACK\_N} then \net{HW\_ACK}."],
  eq=(r"\tau = R_{124}C_{126} = 22\,\mathrm{k\Omega}\times1\,\mu\mathrm{F} = 22\ \mathrm{ms}",),
  adj=(r"R124 $\times$ C126: debounce time.",),
  timing=(r"Debounce $\tau = 22$ ms: arming cannot occur before that delay.",),
  notes=(r"A held button does not re-arm: a new edge is required (intended).",
         r"Check at the bench that the physical button, not only the software, is required to arm."))

c('L9', r"Validation: combines all good-operation conditions into \net{CLEAR\_N}, which releases the arming latch.",
  [r"U74 (CD74HC30, 8-input NAND): \net{PWR5\_OK}, \net{HW\_SUPPLY\_OK}, \net{WD\_OK}, \net{GAIN\_J1\_OK}, \net{GAIN\_J2\_OK}, \net{TRX\_CUT\_OK}, \net{OV\_OK}, \net{CONFIG\_OK} $\rightarrow$ \net{FAULT\_ANY}.",
   r"U53 inverts \net{FAULT\_ANY} into \net{CLEAR\_N}. D3 (BAT54WS), R164 (\kO{47}) and C165 (\pF{22}) hold \net{OV\_TRIP} in \net{OV\_TRIP\_STR}; \net{OV\_OK} is derived from it by U53.",
   r"TP9 = \net{CLEAR\_N}."],
  eq=(r"\begin{aligned}\mathrm{CLEAR\_N} ={}& \mathrm{PWR5\_OK}\wedge\mathrm{HW\_SUPPLY\_OK}\wedge\mathrm{WD\_OK}\wedge\mathrm{GAIN\_J1\_OK}\\ &\wedge\mathrm{GAIN\_J2\_OK}\wedge\mathrm{TRX\_CUT\_OK}\wedge\mathrm{OV\_OK}\wedge\mathrm{CONFIG\_OK}\end{aligned}",),
  timing=(r"Memory of \net{OV\_TRIP}: $R_{164}C_{165} = 47\,\mathrm{k\Omega}\times22\,\mathrm{pF} \approx 1\ \mu$s; the reset is performed by the latch, not by this RC alone.",),
  notes=(r"A single missing condition forces \net{CLEAR\_N} low and makes arming impossible (intended).",
         r"The firmware reads the eight inputs of U74 through the copies of section~\ref{sec:S3} to tell which condition is missing."))

c('L10', r"Arming latch (U58) and GATE authorization: Blanking = ARMED AND Out AND WD\_OK AND CLEAR\_N AND CONFIG\_OK.",
  [r"U58 (74LVC1G175): D = \net{HW\_MASTER\_D}, clock = \net{HW\_ACK}, clear = \net{CLEAR\_N}; output \net{ARMED}.",
   r"U75A/B (74HC21): \net{Blanking} = \net{ARMED} AND \net{Out} AND \net{WD\_OK} AND \net{CLEAR\_N}; \net{CONFIG\_OK} = \net{CONFIG\_VALID} AND \net{DAC\_CS\_N} AND \net{DAC\_LDAC\_N}.",
   r"R32 (\kO{10}) holds \net{ARMED} low; R125, R127 (\kO{47}) isolate the copies \net{ARMED\_MON} and \net{Blanking\_MON}; C123 (\nF{100}) decouples. TP7 = \net{ARMED}, TP10 = GND."],
  eq=(r"\mathrm{Blanking} = \mathrm{ARMED}\wedge\mathrm{Out}\wedge\mathrm{WD\_OK}\wedge\mathrm{CLEAR\_N}",
      r"\mathrm{CONFIG\_OK} = \mathrm{CONFIG\_VALID}\wedge\mathrm{DAC\_CS\_N}\wedge\mathrm{DAC\_LDAC\_N}"),
  timing=(r"74HC21 propagation at 3.3 V: tens of nanoseconds, negligible against the cut-off delays of section~\ref{sec:C2}.",),
  notes=(r"Blanking is the central signal: it must be low at power-up.",
         r"\net{Blanking} drives the GATE AND gate, the cut-off timing network, the yellow LED and the dummy-load command."))

c('L11', r"Configuration interlock: \net{CONFIG\_VALID} is held low by R27.",
  [r"R27 (\kO{10}) keeps \net{CONFIG\_VALID} low until the STM32 validates the configuration."],
  notes=(r"The gate that uses it (U75) is described in section~\ref{sec:L10}.",))

c('L12', r"Safety status header J20 (10 pins) and decoupling of the logic circuits.",
  [r"J20: \net{PWR5\_OK}, \net{HW\_SUPPLY\_OK}, \net{WD\_OK}, \net{GAIN\_J1\_OK}, \net{GAIN\_J2\_OK}, \net{OV\_OK}, \net{CONFIG\_OK}, \net{CLEAR\_N}, 2 $\times$ GND.",
   r"C110, C118, C156, C157, C192 (\nF{100}): one decoupling capacitor per logic circuit."],
  notes=(r"Each logic circuit needs its 100 nF as close as possible to its VCC pin (placement constraint).",))
