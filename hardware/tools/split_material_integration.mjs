import fs from 'node:fs/promises';
import path from 'node:path';
import {createRequire} from 'node:module';
import {fileURLToPath,pathToFileURL} from 'node:url';
const require=createRequire('~/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/runtime.cjs');
const {Workbook,SpreadsheetFile}=await import(pathToFileURL(require.resolve('@oai/artifact-tool')).href);
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const hardware=[],integration=[];
function H(block,item,ref,...specs){hardware.push({block,item,ref,specs});}
function I(block,item,ref,...specs){integration.push({block,item,ref,specs});}
const TBD='To select';
const G='Renesas TP65B110HRU\nCandidate; RF qualification pending';
const GD='TI UCC21520 or compatible driver\nCandidate';
const sources={
 'Renesas':'https://www.renesas.com/en/document/dst/tp65b110hru-datasheet',
 'TI UCC':'https://www.ti.com/lit/ds/symlink/ucc21520.pdf',
 'Tomco':'https://www.tomco.com.au/assets/standard_cw/DS006697C.pdf'
};

H('System design envelope','RF electrical ratings','Provisional design inputs',
 'Frequency range: 200 kHz–2 MHz.','Nominal impedance: 50 Ω.','Maximum CW power: 120 W provisional; actual bound TBD.',
 'Incident voltage at 120 W: 77.46 V RMS / 109.54 V peak.','Incident current at 120 W: 1.55 A RMS / 2.19 A peak.',
 'Full-reflection local voltage: up to 219.09 V peak.','Full-reflection local current: up to 4.38 A peak.',
 'Transient voltage/current margin: TBD.','LC/piezo voltage/current envelope: TBD.');
H('External RF equipment','Waveform generator','To purchase',
 'Output frequency: 200 kHz–2 MHz.','Adjustable output amplitude.','Programmable burst duration / cycle count.',
 'Programmable pulse repetition frequency.','Programmable duty cycle.','Maximum output voltage and power: TBD.',
 'Output impedance compatible with the 50 Ω input chain.');
H('External RF equipment','RF power amplifier','Tomco BT00100-AlphaS-CW\nPresent',
 'Nominal RF impedance: 50 Ω.','Design maximum: 120 W CW, provisional.','Actual maximum and tolerances: TBD.',
 'External GATE/INHIBIT electrical levels: confirm from unit.','Transient mismatch withstand: TBD.');
H('Safety1 RF','Absorptive RF switch',TBD,
 'RF paths: 1.','Bandwidth: 200 kHz–2 MHz.','Nominal RF impedance: 50 Ω.',
 'Input power rating: maximum AWG power + margin.','Absorptive input termination: 50 Ω in blocked state.',
 'Unpowered transmission state: OFF.','ON insertion-loss limit: TBD.','OFF isolation requirement: TBD.',
 'Switching-time limit: TBD.','Distortion limit: TBD.','Logic voltage / current: compatible with selected driver.');
H('Safety1 RF','50 Ω termination','Internal to switch or external network',
 'Resistance: 50 Ω.','RF range: 200 kHz–2 MHz.','CW dissipation: maximum AWG output + margin.',
 'Pulse energy rating: AWG transient envelope.','Resistance tolerance and temperature derating: TBD.');
H('Safety1 logic','AND gate',TBD,
 'Logic inputs: remote enable, no interlock stop, supply valid, knob valid and arming position valid.','Logic output: 1.','Logic levels: compatible with enable buffer.',
 'Maximum propagation delay: TBD.','Supply-voltage range: TBD.');
H('Safety1 logic','Logic buffer / driver',TBD,
 'Command channels: 1.','Output voltage: compatible with switch enable pin.',
 'Output current: selected switch control load.','Maximum propagation delay: TBD.',
 'Unpowered / startup output behavior: inhibit-compatible.');
H('Safety1 power','Supply supervisor',TBD,
 'Undervoltage trip threshold: TBD.','Threshold tolerance: TBD.','Hysteresis: TBD.',
 'Maximum detection delay: TBD.','Output type / polarity: compatible with enable logic.');
H('Safety2 trip detection','Burst-power comparator',TBD,
 'Analog inputs: 2.','Input range: detector output and burst-power threshold.',
 'Offset / hysteresis: trip error budget.','Maximum propagation delay: shutdown budget.');
H('Safety1 fault logic','Local fault OR + latch',TBD,
 'Fault inputs: knob validity, arming-position validity and local supply status.','Asynchronous SET; SET dominates RESET.',
 'Startup state: inhibited.','Outputs: local stop and remote fault interface.',
 'Maximum delay / output drive: shutdown budget.');
H('Safety1 interlocks','Physical reset + qualification logic',TBD,
 'Momentary reset input: 1.','Input capacity: local faults and required interlocks.',
 'Fault SET priority over RESET.','Startup / stuck-reset response: inhibit-compatible.');
H('Inter-stage diagnostics','Fail-safe fault-link driver / receiver',TBD,
 'Diagnostic link channels: 1 minimum.','Voltage / current / cable-load rating: selected interface.',
 'Link-loss detection delay: shutdown budget.','Unpowered output: inhibit-compatible.');
for(const metric of ['BURST POWER LIMIT','AVERAGE POWER LIMIT'])H('Shared operator controls',`${metric} dual-gang potentiometer`,TBD,
 'Physical shafts: 1 per knob.','Electrically separate tracks: 2 per knob.',
 'Total knobs: 2; total tracks: 4.','Resistance / taper: threshold-circuit range.',
 'Track A: Safety1 integrity/arming interlock only; no power threshold.',
 'Track B: Safety2 power ceiling. Arming position and tolerance: TBD.',
 'Track voltage / wiper current / dissipation: reference ratings.',
 'Mechanical life / shaft retention: operating environment.');
for(const stage of [2]){
 H(`Safety${stage} manual thresholds`,'Local stable voltage reference',TBD,
  'Reference domains: 1 local to this stage.','Voltage / current: two potentiometer tracks and guards.',
  'Accuracy / noise / drift: power-limit error budget.');
 for(const metric of ['Burst','Average']){
  H(`Safety${stage} manual thresholds`,`${metric} threshold circuit + track guard`,TBD,
   'Potentiometer measurement channels: 1.','Fixed absolute ceiling independent of knob position.',
   'Input / output range: local power calibration.',
   'Offset / gain / drift: power-limit error budget.','Open-wiper / wire detection capability required.',
   'Fault response time / output drive: shutdown budget.');
 }
}
H('Safety2 RF sensing','Integrated V/I directional sensing','Voltage sampler + current transformer + RF sum/difference network; to design',
 'Main RF line: 1; reconstructed RF outputs: forward and reverse.','RF bandwidth: 200 kHz–2 MHz.','Nominal reference impedance: 50 Ω.',
 'CW power target: ≥ 150 W, subject to thermal qualification.','Coupling target: −30 to −40 dB.',
 'Directivity target: ≥ 25 dB.','Insertion-loss target: < 0.2 dB.',
 'Mismatch voltage/current rating: design envelope + margin.','V/I gain and phase matching, core saturation and thermal drift: to qualify.');
for(const [ch,signal] of [[1,'Forward'],[2,'Reverse']]){
 H(`Safety2 measurement CH${ch}`,`${signal} RF attenuator`,TBD,
  'Attenuator channels: 1.','RF impedance: 50 Ω.','RF bandwidth: 200 kHz–2 MHz.',
  'Attenuation: TBD from detector input range.','Attenuation tolerance target: ±0.2 dB.',
  'CW/pulse rating: coupled-port envelope + margin.');
 H(`Safety2 measurement CH${ch}`,`${signal} RF power detector`,TBD,
  'Detector channels: 1.','Input bandwidth: 200 kHz–2 MHz.','Input power range: TBD.',
  'Output transfer function: calibrated power scale.','Response time: TBD for minimum burst duration.',
  'Saturation-recovery limit: TBD.','Noise / offset / temperature-drift budget: TBD.');
}
for(const [ch,place] of [[3,'Amplifier-side'],[4,'Output-side']]){
 H(`Safety2 measurement CH${ch}`,`${place} RF voltage divider`,'Compensated resistive/capacitive divider',
  'RF bandwidth: 200 kHz–2 MHz.','Input-impedance target: > 5 kΩ over band.',
  'Peak-voltage rating: ≥ design envelope + margin.','Division ratio: TBD from detector range.',
  'Ratio tolerance / phase-error limits: TBD.','Resistor/capacitor voltage and dissipation ratings: TBD.');
 H(`Safety2 measurement CH${ch}`,`${place} input protection / buffer`,TBD,
  'Analog channels: 1.','Bandwidth: compatible with RF sample / detector.',
  'Input-voltage limits: divider output envelope.','Clamp level: below detector maximum rating.',
  'Input capacitance: within divider loading budget.','Recovery time after overload: TBD.');
}
H('Safety2 measurement CH3','Peak detector',TBD,
 'Detector channels: 1.','Input-frequency range: 200 kHz–2 MHz.','Peak polarity coverage: as defined by voltage metric.',
 'Acquisition time: TBD.','Droop / peak-error limits: TBD.','Input/output voltage ranges: TBD.');
H('Safety2 measurement CH4','Envelope detector',TBD,
 'Detector channels: 1.','Input-frequency range: 200 kHz–2 MHz.',
 'Sensitivity: required residual-RF threshold.','Noise floor: below residual-RF threshold.',
 'Attack / decay time limits: TBD.','Input/output voltage ranges: TBD.');
for(const id of ['PS1','PS2','DA','DB']){
 H('Safety2 RF switching',`Bidirectional power switch ${id}`,G,
  'RF conduction and blocking: both polarities.','Gate-control channels: 2 for proposed dual-gate device.',
  'Unpowered state: normally OFF.','Application frequency: 200 kHz–2 MHz; RF qualification pending.',
  'Required voltage withstand: local worst case + transients + margin.',
  'Required current/energy rating: branch worst case + margin.',
  'Continuous power application: 120 W provisional; verify losses.',
  'ON loss / OFF leakage / distortion limits: TBD.',
  'Switching-time requirement: allocated system timing budget.',
  'Candidate blocking rating: 650 V in both directions.',
  'Candidate total ON resistance: 110 mΩ typical at specified 25 °C conditions.',
  'Candidate gate ON voltage: 9 V recommended.');
}
H('Safety2 loads','Resistor load A','50 Ω RF load to select',
 'RF impedance: 50 Ω over 200 kHz–2 MHz.',
 'CW rating: above confirmed amplifier maximum, after derating.',
 'Provisional source power: 120 W CW.','Peak voltage/current rating: switching envelope + margin.',
 'Impedance / VSWR limit: TBD.','Maximum operating temperature: TBD.');
H('Safety2 loads','Load A heatsink / cooling',TBD,
 'Heat removal: full load dissipation at worst ambient.',
 'Thermal resistance: TBD from allowed load temperature.',
 'Ambient-temperature range: TBD.','Airflow / fan ratings: TBD if forced cooling is needed.');
H('Safety2 loads','Damping resistor load B',TBD,
 'Resistance: TBD from LC/cable/piezo model; not assumed 50 Ω.',
 'Peak voltage/current rating: stored-energy discharge envelope.',
 'Pulse energy rating: worst-case stored energy + margin.',
 'Repetition / average dissipation rating: worst fault rate.',
 'Parasitic inductance/capacitance limits: TBD.', 'Temperature rating: TBD.');
H('Safety2 transients','Voltage clamps',TBD,
 'Clamp voltage: below protected-device maximum.',
 'Pulse energy/current rating: interrupted-energy envelope.',
 'Repetitive pulse capability: worst fault rate.',
 'Parasitic capacitance: within RF loading / isolation budget.');
H('Safety2 transients','RC snubber components',TBD,
 'Resistance and capacitance: TBD from transient model.',
 'Capacitor voltage rating: clamped transient + margin.',
 'Resistor pulse-energy / average-power ratings: TBD.',
 'RF parasitic / temperature limits: TBD.');
for(const id of ['PS1','PS2','DA','DB']){
 H('Safety2 gate drive',`${id} isolated gate driver — CH1 / CH2`,GD,
  'Driver channels: 2.','Floating supply domains: 2 for proposed architecture.',
  'Gate-voltage range: selected transistor requirements.',
  'UVLO thresholds: compatible with allowed gate rail.',
  'Peak source/sink current: required gate-charge slew rate.',
  'Maximum delay and channel skew: system timing allocation.',
  'Isolation voltage / inter-channel isolation: local switching envelope.',
  'CMTI: above expected source-node dv/dt.',
  'Isolation capacitance: within RF leakage budget.',
  'Patient-switch driver: hardware disable input required.',
  'Candidate propagation delay: 33 ns typical; not a system guarantee.');
}
H('Safety2 gate drive','Gate resistors / pull-downs',TBD,
 'Gate networks: 8 for the proposed four dual-gate switches.',
 'Gate resistance / pull-down resistance: TBD.',
 'Pulse power / voltage ratings: gate-drive envelope.',
 'Default gate bias: OFF-compatible.');
H('Safety2 gate drive','Gate-voltage clamps',TBD,
 'Protected gate/source pairs: 8.', 'Clamp level: below gate absolute maximum.',
 'Pulse rating / parasitic capacitance: gate-drive envelope.');
H('Safety2 trip detection','Reflection scaling circuit',TBD,
 'Analog measurement inputs: 2.', 'Transfer scale: calibrated forward/reverse power.',
 'Ratio setting α: TBD.', 'Gain/offset/drift budget: TBD.',
 'Bandwidth / settling time: trip timing budget.');
H('Safety2 trip detection','Reflection comparators',TBD,
 'Required functions: ratio and absolute reverse-power limit.',
 'Input common-mode range: detector/scaling output range.',
 'Input offset / hysteresis: allocated threshold-error budget.',
 'Maximum propagation delay: trip timing allocation.',
 'Output logic type / voltage: compatible with fault logic.');
H('Safety2 trip detection','Peak-voltage comparator',TBD,
 'Analog inputs: 2.','Propagation target: < 20 ns, to qualify.',
 'Input common-mode range: peak and threshold voltages.',
 'Offset / hysteresis: threshold-error budget.',
 'Output logic levels: fault-logic compatible.');
H('Safety2 trip detection','Average-power filter / integrator',TBD,
 'Analog measurement channels: 1.','Averaging window: protocol-defined, TBD.',
 'Dynamic range: forward detector output.',
 'Offset / gain / saturation-recovery limits: TBD.');
H('Safety2 trip detection','Average-power comparator',TBD,
 'Analog inputs: 2.','Input range: averaged level and power threshold.',
 'Offset / hysteresis: threshold-error budget.',
 'Output type: fault-logic compatible.','Maximum propagation delay: TBD.');
H('Safety2 trip detection','RF-presence comparator',TBD,
 'Analog inputs: 2.','Input range: forward level and RF-on threshold.',
 'Threshold accuracy / hysteresis: noise and minimum-RF budget.',
 'Response time: minimum-burst timing budget.',
 'Output logic levels: timing-controller compatible.');
H('Safety2 timing','Hardware burst timer',TBD,
 'Timing channels: 1.','Maximum RF-on interval: protocol-defined, TBD.',
 'Timing resolution / accuracy: TBD.', 'Trigger input: compatible with RF_PRESENT logic.',
 'Fault output: fault-logic compatible.');
H('Safety2 timing','Sliding-window duty controller',TBD,
 'RF-on measurement channels: 1.','Sliding-window capacity: required window length.',
 'Window duration: protocol-defined, TBD.','Duty limit: protocol-defined, TBD.',
 'Counter resolution / memory depth: window accuracy budget.',
 'Clock frequency / stability: timing accuracy budget.');
H('Safety2 timing','Clock source',TBD,
 'Clock frequency: timing resolution requirement.',
 'Frequency tolerance / drift: timing-error budget.',
 'Startup time / supply range: TBD.');
H('Safety2 timing','Independent watchdog',TBD,
 'Timeout range / accuracy: controller fault-detection budget.',
 'Independent time base required.', 'Startup / unpowered output: inhibit-compatible.',
 'Output logic levels: fault-logic compatible.');
H('Safety2 fault logic','Multi-input OR gate / logic network',TBD,
 'Logical fault inputs: at least 11 groups currently shown.',
 'Output fan-out: both latch SET inputs.',
 'Logic supply / input levels: detector-output compatible.',
 'Maximum propagation delay: trip timing budget.',
 'Defined startup / unpowered behavior required.');
for(const id of [1,2])H('Safety2 fault logic',`Fault latch ${id}`,TBD,
 'Asynchronous fault SET required.','SET priority over RESET required.',
 'Power-up output: stopped / inhibited.',
 'Output drive / fan-out: driver-disable and controller inputs.',
 'Maximum propagation delay: trip timing budget.');
H('Safety2 control','Hardware transfer controller',TBD,
 'Switch-command outputs: 4 separate channels.',
 'Timing resolution / maximum jitter: transition budget.',
 'Hardware stop inputs: at least 2.',
 'I/O voltage levels: latch and driver compatible.',
 'Defined reset / unpowered output states required.');
H('Safety2 control','RF-enable logic / output buffer',TBD,
 'Logical input count: 3.',
 'Command output channels: 1.',
 'Voltage / current rating: Safety1 enable interface.',
 'Maximum propagation delay: allocated shutdown budget.');
H('Safety2 control','Amplifier-inhibit line driver',TBD,
 'Output channels: 1.', 'Voltage / polarity / current: exact amplifier interface.',
 'Cable-load drive rating: actual connection.',
 'Maximum propagation delay: TBD.');
H('Safety2 interlocks','E-stop button','Normally closed physical contact',
 'Contact type: NC.', 'Contact voltage/current rating: monitored-loop supply.',
 'Mechanical durability / actuation requirements: TBD.',
 'Cable / connector contact ratings: loop envelope.');
H('Safety2 interlocks','E-stop loop monitor',TBD,
 'Loop channels: 1 minimum; diagnostic coverage TBD.',
 'Loop voltage / current: contact ratings.',
 'Open-circuit detection delay: E-stop timing budget.',
 'Short-circuit diagnostic capability: required risk coverage.');
H('Safety2 interlocks','Manual reset button','Local normally open pushbutton',
 'Contact type: momentary NO.',
 'Contact voltage/current rating: reset-input circuit.',
 'Debounce / mechanical-life ratings: TBD.');
H('Safety2 interlocks','Reset qualification logic',TBD,
 'Input capacity: reset request plus required interlocks.',
 'Output channels: both latch resets.',
 'Logic levels / power-up behavior: fault-logic compatible.');
H('Safety2 interlocks','Residual-RF comparator / timeout',TBD,
 'RF-level measurement inputs: 1.',
 'Threshold accuracy: residual-RF detection budget.',
 'Timeout range / resolution: RF-off acceptance budget.',
 'Output logic levels: fault-logic compatible.');
H('Safety2 thermal','Temperature sensors',TBD,
 'Sensor channels required: at least 2; final count TBD.',
 'Additional sensor count: thermal-model dependent.',
 'Temperature range / accuracy: component thermal limits.',
 'Sensor fault-detection compatibility required.');
H('Safety2 thermal','Temperature comparators',TBD,
 'One comparator channel per hardware thermal trip.',
 'Threshold accuracy / hysteresis: thermal-error budget.',
 'Input range: selected sensors.',
 'Fault output type: fault-logic compatible.');
H('Safety2 supervision','Microcontroller','STM32G4 family or equivalent candidate',
 'Interfaces: DAC bus, ADC readings, status I/O, isolated PC link.',
 'Analog input count: complete measurement / readback plan.',
 'Processing / memory capacity: required supervision workload.',
 'Independent watchdog interface required.',
 'Logic voltage / operating-temperature range: TBD.');
for(const ch of ['RX','TX'])H('Safety2 supervision',`Digital isolator — ${ch}`,'ISO77xx / ADuM family or equivalent candidate',
 'Data channels: 1 minimum for this direction.',
 'Data rate / propagation delay: serial-link requirements.',
 'Isolation rating: actual protection boundary.',
 'Input/output supply ranges: PC-side and control-side logic.',
 'Default output state: defined for supply loss.');
for(const ch of [1,2,3]){
 H('Safety2 thresholds',`DAC channel ${ch}`,TBD,
  'DAC outputs required in total: 3.', 'Resolution target: ≥ 12 bits.',
  '16 bits if required by threshold-error budget.',
  'Output range / drive: comparator and readback load.',
  'Offset / gain / INL / noise / drift limits: TBD.',
  'Reference input: stable selected voltage.',
  'Startup output state: inhibit-compatible.');
 H('Safety2 thresholds',`Hardware threshold limiter CH${ch}`,TBD,
  `Threshold inputs: ${ch===3?'1 PC setting + fixed ceiling':'manual ceiling + PC setting + fixed ceiling'}.`,
  'Independent absolute threshold ceiling: TBD.',
  'Input/output voltage range: DAC and comparator.',
  'Tolerance / drift: threshold-error budget.',
  'Open/short failure behavior: required fault coverage.');
 H('Safety2 readback',`ADC readback channel ${ch}`,'MCU ADC or external ADC',
  'Readback channels required in total: 3.', 'Resolution target: ≥ 12 bits.',
  'Input range: bounded DAC threshold.',
  'Input accuracy / acquisition time: readback-error budget.',
  'Input impedance / protection ratings: selected source.');
}
H('Safety2 thresholds','Stable voltage reference',TBD,
 'Reference voltage: selected DAC requirements.',
 'Initial drift target: < 5 ppm/°C.',
 'Initial accuracy / noise: threshold-error budget.',
 'Output current / capacitive-load stability: all three DAC channels.');
H('Safety2 telemetry','Additional ADC channels','MCU ADC or external ADC',
 'At least 4 analog levels plus temperatures / rails.',
 'Input count: complete pinout and monitoring plan.',
 'Input ranges / protection: each sensor output.',
 'Sampling rate / resolution: telemetry requirements.');
H('Power','Isolated AC/DC supply','Traco TPP / Recom Medical family or equivalent candidate',
 'Output rails and total power: actual power budget.',
 'Historical rails +5 V / −5 V / +12 V: confirm need.',
 'Isolation / leakage rating: actual application protection plan.',
 '2 MOPP module rating: if required by protection plan.',
 'Ripple / regulation / transient limits: analog and driver budgets.',
 'Ambient-temperature derating / EMC ratings: actual enclosure.');
H('Power','Floating gate-driver DC/DC supplies',TBD,
 'Floating domains: 8 for proposed dual-gate topology.',
 'Output voltage: transistor and driver UVLO compatibility.',
 'Output power: gate charge plus driver consumption.',
 'Domain isolation: repeated source-node voltage envelope.',
 'Isolation capacitance / ripple: RF leakage and gate budgets.',
 'Startup / shutdown / load regulation ratings: TBD.');
H('Power','Rail supervisors / UVLO monitors',TBD,
 'Channel count: all critical monitored rails.',
 'Thresholds / hysteresis / accuracy: rail operating windows.',
 'Detection delay: loss-of-power response budget.',
 'Fault output levels: stop logic compatible.');
H('Power','Hold-up energy storage / fallback',TBD,
 'Stored energy: required controller/driver hold-up duration.',
 'Voltage / current ratings: supported power rails.',
 'ESR / capacitance / discharge limits: hold-up budget.',
 'Lifetime / ambient-temperature ratings: availability target.');
H('External RF equipment','LC matching components',TBD,
 'Nominal input impedance: 50 Ω.', 'L and C values: measured cable/piezo impedance.',
 'Component voltage/current ratings: resonant worst case.',
 'Inductor saturation / loss / temperature limits: TBD.',
 'Capacitor ESR / loss / ripple ratings: TBD.',
 'Component parasitics / self-resonance: selected operating band.');
H('External RF equipment','RF cables / connectors',TBD,
 'Nominal line impedance: 50 Ω where applicable.',
 'Voltage/current rating: RF design envelope + margin.',
 'Frequency range: 200 kHz–2 MHz.',
 'Cable attenuation / shielding / connector ratings: TBD.',
 'Length / bend / mechanical-life limits: actual setup.');
H('Mechanical','Enclosure',TBD,
 'Size: PCB, cooling, connectors and isolation spacing.',
 'Thermal dissipation: complete equipment power budget.',
 'Shielding / grounding provisions: EMC requirements.',
 'Material / ingress / mechanical ratings: use environment.');
H('External RF equipment','Ultrasound transducer','BrainSonix single-element\nPresent; exact model to confirm',
 'Reported focal distance: 35 mm; confirm model.',
 'Operating frequency / impedance: measured or manufacturer specified.',
 'Permitted voltage / power / temperature: manufacturer limits.',
 'Resonant Q / stored energy / ring-down: measured setup.');
H('Optional backup','Mechanical RF relay','Deferred option; not the fast-trip element',
 'CW rating: above confirmed amplifier maximum.',
 'Voltage/current rating: installed RF envelope.',
 'Bandwidth / insertion loss / OFF isolation: application targets.',
 'Contact topology / default state: selected backup architecture.',
 'Switching time / hot-switch capability: qualified conditions.');

// Connections, PCB layout and control/validation belong to a separate file.
I('External connections','Safety1 enclosure','RF + command ports',
 'GENERATOR RF → Safety1 RF IN.', 'Safety1 RF OUT → amplifier RF IN.',
 'Safety2 RF_ENABLE → Safety1 enable input.', 'DC POWER → local switch, logic and supply monitor.');
I('External connections','Safety2 enclosure','RF + operator + PC ports',
 'Amplifier RF OUT → Safety2 RF IN.', 'Safety2 RF OUT → matching network → cable → transducer.',
 'Connect monitored E-stop loop and physical reset button.',
 'Connect isolated PC command/status link.',
 'Connect Safety2 RF_ENABLE output to Safety1.',
 'Connect supplementary INHIBIT output to the exact amplifier interface.');
I('RF connections','Integrated V/I directional sensing','Page 3 → page 4; commercial coupler replaced',
 'Sample voltage and current at the same RF reference plane.',
 'Calibrated V + 50 Ω × I RF combination → FORWARD_RF conditioning.',
 'Calibrated V − 50 Ω × I RF combination → REVERSE_RF conditioning.',
 'Keep the two sampled paths separate.',
 'RF RETURN is the coax return, not protective earth.',
 'Combine phase-preserving RF samples before envelope detection; amplitudes alone do not separate waves.',
 'Validate gain/phase balance, directivity and transient response over 200 kHz–2 MHz.',
 'Test matched, open, short and reactive loads; include core saturation and full-power thermal tests.');
for(const [ch,a,b] of [[1,'FORWARD_RF','FORWARD_LEVEL'],[2,'REVERSE_RF','REVERSE_LEVEL']]){
 I('Measurement connections',`Measurement CH${ch}`,'RF sample → DC level',
  `${a} → dedicated fixed attenuator.`,
  'Attenuator output → dedicated RF power detector.',
  `Detector output → ${b}.`,
  'Forward/reverse levels must share a calibrated power scale.',
  'Do not compare log/amplitude outputs as if they were linear power.');
}
I('Measurement connections','Measurement CH3','Amplifier-side peak voltage',
 'Node A before PS1 → RF voltage divider.',
 'AMPLIFIER_V_SAMPLE → protection/buffer → peak detector.',
 'Peak detector output → PEAK_LEVEL.',
 'Check whether piezo voltage needs a separate sensor after LC.');
I('Measurement connections','Measurement CH4','RF-off verification',
 'Node B after PS2 → RF voltage divider.',
 'OUTPUT_V_SAMPLE → protection/buffer → envelope detector.',
 'Envelope detector output → OUTPUT_RF_LEVEL.',
 'OUTPUT_RF_LEVEL → RF-off comparator / timeout.');
I('RF connections','Series power switches','PS1 / PS2',
 'Node A → PS1 → PS2 → node B.',
 'Node B → Safety2 RF OUT.',
 'Provide independent gate-driver assemblies for PS1 and PS2.',
 'Include driver, supply and sensing common causes in the fault analysis.');
I('RF connections','Load branch A','DA + resistor load A',
 'Node A → DA → 50 Ω load A → RF RETURN.',
 'Mount load A on the designed cooling assembly.',
 'Sense load/dissipator temperature at the relevant thermal point.');
I('RF connections','Load branch B','DB + damping resistor',
 'Proposed route: node B → DB → load B → RF RETURN.',
 'Confirm connection point using LC/cable/piezo model.',
 'Do not assume 50 Ω directly across the piezo.',
 'Keep the damping loop inductance within the transient model.');
for(const id of ['PS1','PS2','DA','DB']){
 I('Gate connections',`${id} gate driver`,'Two separate electrical channels',
  `${id}_ON → both driver COMMAND inputs.`,
  'Driver CH1 output → gate 1, return → source 1.',
  'Driver CH2 output → gate 2, return → source 2.',
  'Use one local floating supply reference per channel.',
  id.startsWith('PS')?`${id==='PS1'?'STOP_1':'STOP_2'} → both hardware DISABLE inputs.`:'DRIVER_SUPPLY_OK → driver supply-valid logic.',
  'Keep stop/disable priority independent of normal command.');
}
I('Trip connections','Reflection trip','REFLECTION_FAULT',
 'REVERSE_LEVEL and FORWARD_LEVEL → scaling/comparison inputs.',
 'Trip when P_rev ≥ α × P_fwd.',
 'Add absolute reverse-power limit.',
 'Define behavior below minimum reliable forward level.',
 'Combine comparator outputs through logic, not tied push-pull outputs.');
I('Trip connections','Peak-voltage trip','VOLTAGE_FAULT',
 'PEAK_LEVEL → voltage-comparator measurement input.',
 'PEAK_LIMIT → comparator threshold input.',
 'Comparator fault output → fault OR input.');
I('Trip connections','Burst-power trip','BURST_POWER_FAULT',
 'FORWARD_LEVEL → burst-power comparator measurement input.',
 'S2_BURST_LIMIT → comparator threshold input.',
 'Comparator output → separate fault-OR input.',
 'Measure RF-on power; keep peak-voltage protection separate.');
I('Trip connections','Average-power trip','AVG_POWER_FAULT',
 'FORWARD_LEVEL → averaging circuit → comparator measurement input.',
 'S2_AVG_LIMIT → comparator threshold input.',
 'Use the protocol-defined averaging window.',
 'Do not equate incident electrical power with acoustic power.');
I('Trip connections','RF-on detection','RF_PRESENT',
 'FORWARD_LEVEL and RF_ON_THRESHOLD → RF-presence comparator.',
 'RF_PRESENT → burst timer and duty controller on separate inputs.',
 'Detect actual RF after the amplifier, not only the AWG trigger.',
 'Avoid false OFF intervals between RF cycles.');
I('Hardware behavior','Burst watchdog','BURST_FAULT',
 'RF_PRESENT and BURST_TIME_LIMIT → hardware burst timer.',
 'Continuous RF-on beyond the limit → BURST_FAULT.',
 'New triggers must not defer the absolute RF-on ceiling.',
 'Define the minimum OFF interval required to clear the timing history.');
I('Hardware behavior','Sliding-duty controller','DUTY_FAULT',
 'RF_PRESENT and bounded duty/window settings → accumulator.',
 'Use a true sliding window, not consecutive fixed windows.',
 'Preserve relevant history across stop/restart.',
 'Derive duty/window limits from the validated protocol.',
 'Do not derive a universal duty limit from the ITRUSST 30 s window.');
I('Fault connections','Fault aggregation','Multi-input OR network',
 'Keep each detector output on a separate logical input.',
 'Include reflection, voltage, power, burst and duty faults.',
 'Include E-stop, supply, temperature and self-test faults.',
 'Include burst-power, average-power, S1_FAULT and S2_KNOB_FAULT.',
 'OR output TRIP → both fault-latch SET inputs.',
 'Define active polarity and fail-safe input bias per signal.');
for(const id of [1,2])I('Fault connections',`Fault latch ${id}`,`STOP_${id}`,
 'TRIP → asynchronous SET.', 'Qualified physical reset → RESET.',
 `STOP_${id} → PS${id} hardware driver disables.`,
 `STOP_${id} → transfer controller and RF-enable logic.`,
 'SET must remain dominant over RESET.',
 'Boot and power recovery must start inhibited.');
I('Hardware behavior','Transfer sequencing','PS1_ON / PS2_ON / DA_ON / DB_ON',
 'Normal authorized state: PS1/PS2 ON; DA/DB OFF.',
 'Fault target: PS1/PS2 OFF; DA/DB connect their loads.',
 'Direct STOP inhibits must not be overridable by the sequencer.',
 'Model open intervals and simultaneous branch conduction.',
 'Neither break-before-make nor make-before-break is assumed safe.',
 'Validate the transition with the amplifier still producing RF.',
 'Validate clamps against interrupted resonant energy.');
I('Hardware behavior','Safety1 enable','RF_ENABLE',
 'STOP_1, STOP_2 and ARM_OK → Safety2 enable logic.',
 'Any STOP or absent ARM_OK → RF_ENABLE low.',
 'Safety1 AND input 1: RF_ENABLE.',
 'Safety1 AND input 2: no LOCAL_STOP; interlock memory only.',
 'Additional enable conditions: KNOB_VALID and ARM_POSITION_OK.',
 'Safety1 AND input 3: S1_SUPPLY_OK.',
 'AND output → S1_SWITCH_ENABLE; buffer only if drive is needed.',
 'Open command cable or lost local power must block transmission.');
I('Hardware behavior','Amplifier inhibit','Supplementary action',
 'Hardware stop → inhibit line driver → amplifier GATE/INHIBIT.',
 'Confirm polarity and open-cable behavior on the actual unit.',
 'Do not credit internal Tomco protection as the patient cutoff.');
I('Operator interlocks','E-stop loop','E_STOP_FAULT',
 'Loop opening, cable loss or monitor failure → latched stop.',
 'Set monitoring current within contact ratings.',
 'Set debounce within the emergency-stop timing budget.',
 'Implement short-circuit diagnostics to the required coverage.',
 'E-stop action must not depend on PC software.');
I('Operator interlocks','Manual reset / pre-arm checks','RESET / ARM_OK',
 'Physical reset button → reset-qualification circuit.',
 'Require cleared faults and valid rail/driver/load checks.',
 'Verify cutoff before arming using a safe self-test method.',
 'A held reset must not mask a new fault.',
 'Reset, arm and emission command are distinct actions.',
 'No PC-issued automatic fault reset.');
I('Diagnostic connections','Residual RF','SELF_TEST_FAULT',
 'OUTPUT_RF_LEVEL and commanded-OFF state → RF-off check.',
 'Persistent RF after allowed timeout → fault; inhibit rearming.',
 'Distinguish ring-down, capacitive leakage and shorted switch.',
 'A disconnected sensor must not be accepted as RF-off proof.');
I('Diagnostic connections','Temperature / supply faults','SUPPLY / TEMP_FAULT',
 'Each temperature sensor → its own threshold comparator.',
 'Combine thermal faults through logic.',
 'Detect open/short sensor conditions where required.',
 'Monitor critical control and floating driver rails.',
 'Include fan failure if forced cooling is used.');
I('Supervision connections','PC interface','RX / TX isolation channels',
 'RX channel: PC commands → isolator → MCU.',
 'TX channel: MCU status → isolator → PC.',
 'Count every crossing signal at the actual isolation boundary.',
 'Define supply-loss defaults and communication timeout behavior.');
for(const ch of [1,2,3]){
 const signal=['S2_BURST_LIMIT','S2_AVG_LIMIT','PEAK_LIMIT'][ch-1];
 I('Threshold connections',`DAC / limiter / ADC CH${ch}`,signal,
  `MCU setting ${ch} → DAC CH${ch}.`,
  'DAC_REFERENCE → DAC reference input.',
  `DAC output → hardware limiter → ${signal}.`,
  `${signal} → comparator threshold and ADC readback CH${ch}.`,
  'Mismatch between requested and measured threshold → fault.',
  'Check shared DAC/ADC reference failure modes.');
}
I('Threshold connections','Power-setting caps','S2_BURST_HARD / S2_AVG_HARD',
 'Effective burst threshold = minimum(manual, PC, fixed ceiling).',
 'Effective average threshold = minimum(manual, PC, fixed ceiling).',
 'Implement the minimum in hardware on the calibrated power scale.',
 'DAC, bus or reference failure must not bypass manual ceilings.',
 'Peak-voltage ceiling is separate from both power knobs.');
for(const metric of ['BURST','AVG'])I('Shared operator controls',`${metric} dual-gang knob`,'Page 9: separate track A / track B',
 'One mechanical shaft; electrically separate A and B tracks.',
 'Track A: REF1 / WIPER A / RETURN1 → Safety1 integrity/arming monitor.',
 'Track B: REF2 / WIPER B / RETURN2 → Safety2 threshold circuit.',
 `Track A circuit → S1_${metric}_KNOB_VALID and position status; no power limit.`,
 `Track B circuit → S2_${metric}_HARD.`,
 'Keep stage references and wiper circuits electrically separate.',
 `S1_${metric}_KNOB_FAULT → Safety1 knob-fault OR → S1_KNOB_FAULT.`,
 `S2_${metric}_KNOB_FAULT → Safety2 knob-fault OR → S2_KNOB_FAULT.`,
 'Combine track faults through logic; do not tie driven outputs.',
 'PC knob readback is telemetry only.');
I('Hardware behavior','Safety1 interlock','Pages 2 / 10',
 'No RF sampling, power detector, power comparator or power averaging in Safety1.',
 'Safety2 performs all RF power measurements and power-trip decisions.',
 'KNOB_VALID and ARM_POSITION_OK must be true to enable RF.',
 'Required arming position, tolerance and applicable knob(s): TBD before implementation.',
 'Invalid knob, invalid position or invalid supply → local interlock stop.',
 'S1_FAULT reports interlock/supply faults only, not a power measurement.',
 'Safety2 removes RF_ENABLE on a trip; Safety1 blocks the amplifier input.',
 'Lost command, power loss and startup → RF blocked; no automatic restart.',
 'Qualified manual reset cannot bypass a present fault.',
 'Both RF actuators now depend on Safety2 power detection; no independent Safety1 power protection.');
I('Hardware behavior','Manual setting integrity','Both stages',
 'Open wiper or wire → interlock stop; Safety2 owns all power thresholds.',
 'Validate shorted wiper and failed-reference responses.',
 'Fixed absolute ceilings remain independent of knobs.',
 'Permit limit increases only while stopped.',
 'Detect unsafe setting changes while armed; require qualified rearm.',
 'Validate knob decreases and end stops without threshold spikes.',
 'Shared shaft is a common-cause failure; do not claim full independence.',
 'Power trips permit finite overshoot; verify worst-case fault energy.');
I('Supervision connections','Additional ADC channels','Separate analog inputs',
 'Route FORWARD_LEVEL and REVERSE_LEVEL to separate ADC inputs.',
 'Route PEAK_LEVEL and OUTPUT_RF_LEVEL to separate ADC inputs.',
 'Provide separate temperature and rail-monitor inputs.',
 'Telemetry acquisition must not load the fast-trip analog paths.');
I('Power integration','Floating domains','Gate-source references',
 'Assign one local domain per gate-driver channel.',
 'Do not join source-referenced rails as a common ground.',
 'Check domain-to-domain repetitive voltage and parasitic currents.',
 'Place local bypass components beside each driver.');
I('Power integration','Power-loss response','Hold-up / fallback',
 'Loss of command energy must turn PS1/PS2 OFF.',
 'Normally-OFF DA/DB do not remain connected without energy.',
 'Provide validated hold-up or passive fallback.',
 'Coordinate one-rail loss with the dump transition.',
 'Inhibit arming when required hold-up energy is unavailable.');
I('PCB layout','High-power RF paths','RF region',
 'Maintain the intended 50 Ω line geometry where applicable.',
 'Size copper and connectors for worst-case current and heating.',
 'Avoid return-path discontinuities at RF transitions.',
 'Include trace/via inductance in the switching-transient model.',
 'Keep high-current dump loops short.');
I('PCB layout','Gate-drive loops','Each switch assembly',
 'Keep gate and source-return loops short.',
 'Use the selected device’s Kelvin-source connection where provided.',
 'Place gate resistors/clamps close to the controlled gate.',
 'Separate sensitive command traces from power switching nodes.');
I('PCB layout','Analog measurement paths','RF samples / detectors / thresholds',
 'Keep forward and reverse sample paths identifiable and matched as needed.',
 'Prevent power-node coupling into low-level detector traces.',
 'Keep threshold/reference paths away from switching-current returns.',
 'Preserve each divider’s compensation and input loading.',
 'Provide protected test access without uncontrolled RF stubs.');
I('PCB layout','Isolation / grounding','Boundary plan',
 'Set creepage and clearance from the actual protection requirements.',
 'Include repeated RF/source-node voltage, not only DC ratings.',
 'Identify RF return, control grounds, chassis and protective earth.',
 'Account for all PC, RF, PSU and heatsink isolation bypass paths.',
 'Follow device-tab electrical-isolation requirements.');
I('PCB layout','Clamps / snubbers / cooling','Switch and load assemblies',
 'Place protection networks at the modeled transient source.',
 'Limit protection-loop inductance.',
 'Keep heat sources away from references and detectors.',
 'Place temperature sensors at meaningful thermal locations.',
 'Allow access to dump loads, cooling and protected probes.');
I('RF integration','Matching network / piezo','LC and load B',
 'Measure complex impedance with the actual cable and acoustic load.',
 'Do not assume one LC setting spans the entire 200 kHz–2 MHz band.',
 'Use the resonant model to size load B and protection networks.',
 'Validate terminal voltage/current and ring-down.',
 'Correlate electrical limits with calibrated acoustic output.');
I('Fault tolerance','Common-cause analysis','Complete shutdown path',
 'Analyze shared sensors, OR logic, rails and references.',
 'Two series switches or two latches alone do not prove independence.',
 'Test each patient-path switch failed short separately.',
 'Cover broken sensors, missing loads and stuck command outputs.',
 'Treat the first reflected wave separately from later power diversion.');
I('Verification','Timing and RF measurements','Defined acceptance thresholds',
 'Measure phenomenon-to-detection latency.',
 'Measure detection-to-command latency.',
 'Measure command-to-residual-RF latency.',
 'Measure acoustic decay separately.',
 'The sub-microsecond command-to-cutoff objective is unproven.',
 'Test ON loss, OFF leakage, distortion and thermal behavior over band.',
 'Test open/short loads, fault phases and supply/clock failures.');
I('Optional backup','Mechanical relay integration','Not a fast-trip element',
 'Select placement and default state before integration.',
 'Open only under a validated safe RF condition.',
 'Do not use a millisecond relay for the initial reflected-wave trip.');

H('Safety1 interlocks','Knob integrity and arming-position monitor',TBD,
 'Inputs: potentiometer track(s), local reference and return.',
 'Outputs: KNOB_VALID and ARM_POSITION_OK.',
 'Required position / acceptance window / hysteresis / applicable knob(s): TBD.',
 'Open wiring, invalid signal or invalid position must prevent RF enable.',
 'No RF measurement or output-power calibration in this block.',
 'Loss of permit requires qualified rearming; no automatic RF restart.');
H('Safety1 interlocks','Interlock voltage reference',TBD,
 'Reference for track-integrity and position checks only.',
 'Accuracy and drift: selected arming-position acceptance window.',
 'Reference failure response: inhibit-compatible.');

const archive=path.join(root,'docs','archive');await fs.mkdir(archive,{recursive:true});
for(const name of ['materiel.xlsx','integration.xlsx','materiel.csv']){
 const backup=name.replace(/\.(xlsx|csv)$/,'\.before-s1-simplification-2026-10-07.$1');
 try{await fs.copyFile(path.join(root,name),path.join(archive,backup),fs.constants.COPYFILE_EXCL);}catch(e){if(!['EEXIST','ENOENT'].includes(e.code))throw e;}
}
const oldCsv=path.join(root,'todo - Feuille 1.csv');
const oldXlsx=path.join(root,'todo.xlsx');
// Copy before editing; this also leaves a recoverable source if an open application locks a rename.
for(const [src,name] of [[oldCsv,'todo.before-material-split-2026-10-07.csv'],[oldXlsx,'todo.before-material-split-2026-10-07.xlsx']]){
 try{await fs.copyFile(src,path.join(archive,name),fs.constants.COPYFILE_EXCL);}catch(e){if(!['EEXIST','ENOENT'].includes(e.code))throw e;}
}
function sourceFor(ref){return Object.entries(sources).filter(([k])=>ref.includes(k)).map(([,v])=>v).join('\n');}
async function writeBook(name,sheetName,headers,data){
 const wb=Workbook.create(),s=wb.worksheets.add(sheetName);
 const rows=[headers],spans=[];
 for(const b of data){
  const start=rows.length+1;
  b.specs.forEach((t,i)=>rows.push(i===0?[b.block,b.item,b.ref,t]:['','','',t]));
  spans.push({start,end:rows.length,b});
 }
 s.getRange(`A1:D${rows.length}`).values=rows;
 s.showGridLines=false;
 const used=s.getRange(`A1:D${rows.length}`);
 used.format.font={name:'Arial',size:10,color:'#203346'};
 used.format.wrapText=true;used.format.verticalAlignment='center';used.format.rowHeight=25;
 for(const [c,w] of [['A',180],['B',260],['C',280],['D',670]])s.getRange(`${c}1:${c}${rows.length}`).format.columnWidthPx=w;
 s.getRange('A1:D1').format={fill:'#203346',font:{name:'Arial',size:10,bold:true,color:'#FFFFFF'},rowHeight:36,wrapText:true,verticalAlignment:'center'};
 s.freezePanes.freezeRows(1);
 for(let i=0;i<spans.length;i++){
  const {start,end,b}=spans[i];
  for(const c of ['A','B','C'])if(end>start)s.mergeCells(`${c}${start}:${c}${end}`);
  s.getRange(`A${start}:C${end}`).format.fill=i%2===0?'#F0F4F7':'#FFFFFF';
  s.getRange(`B${start}`).format.font={name:'Arial',size:10,bold:true,color:'#203346'};
  s.getRange(`A${start}:D${start}`).format.borders={top:{style:'thin',color:'#AEBCC9'}};
  s.getRange(`D${start}:D${end}`).format.borders={left:{style:'thin',color:'#D8E0E6'}};
  const url=sourceFor(b.ref);
  if(url)wb.notes.add({id:`${sheetName}:C${start}`,target:{cell:{sheetName,sheetId:s.sheetId,address:`C${start}`}},authorId:'',createdAt:'',body:{plainText:url}});
 }
 wb.notes.add({id:`${sheetName}:A1`,target:{cell:{sheetName,sheetId:s.sheetId,address:'A1'}},authorId:'',createdAt:'',body:{plainText:'Sources: approved functional drawings, project decisions, archived original TODO. TBD means not yet dimensioned. Candidate component properties do not establish system qualification.'}});
 wb.recalculate();
 const actual=s.getRange(`A1:D${rows.length}`).values.map(r=>r.map(v=>v??''));
 if(JSON.stringify(actual)!==JSON.stringify(rows))throw Error('Unexpected value change after merge: '+name);
 const renderEnd=spans.find(x=>x.end>=28)?.end??rows.length;
 const image=await wb.render({sheetName,range:`A1:D${Math.min(renderEnd,rows.length)}`,scale:1,format:'png'});
 await fs.writeFile(path.join(root,'docs','schematics',`${name}-preview.png`),new Uint8Array(await image.arrayBuffer()));
 const changed=spans.find(x=>x.b.item==='Knob integrity and arming-position monitor'||x.b.item==='Safety1 interlock');
 if(changed){
  const preview=await wb.render({sheetName,range:`A${changed.start}:D${changed.end}`,scale:1,format:'png'});
  await fs.writeFile(path.join(root,'docs','schematics',`${name}-changed-preview.png`),new Uint8Array(await preview.arrayBuffer()));
 }
 const output=await SpreadsheetFile.exportXlsx(wb);
 let file=name+'.xlsx';
 try{await output.save(path.join(root,file));}catch(e){
  if(!['EBUSY','EPERM'].includes(e.code))throw e;
  file=name+'-updated.xlsx';await output.save(path.join(root,file));
 }
 return {name,file,rows,blocks:data.length,requirements:rows.length-1,merges:spans.filter(x=>x.end>x.start).length*3};
}
const h=await writeBook('materiel','Hardware',['Functional block','Component','Suggested reference','Hardware constraint'],hardware);
const r=await writeBook('integration','Integration',['Area','Component / subsystem','Signals / scope','Connection / routing / integration requirement'],integration);
const escapeCSV=x=>/[",\r\n]/.test(x)?'"'+x.replaceAll('"','""')+'"':x;
await fs.writeFile(path.join(root,'materiel.csv'),'\uFEFF'+h.rows.map(row=>row.map(v=>escapeCSV(String(v))).join(',')).join('\r\n')+'\r\n');
const archiveErrors=[];
for(const [src,name] of [[oldCsv,'todo.superseded-by-materiel.csv'],[oldXlsx,'todo.superseded-by-materiel.xlsx']]){
 try{await fs.rename(src,path.join(archive,name));}catch(e){if(e.code!=='ENOENT')archiveErrors.push({file:src,error:e.code});}
}
const summary={hardware:{file:h.file,blocks:h.blocks,constraints:h.requirements,merges:h.merges},integration:{file:r.file,blocks:r.blocks,requirements:r.requirements,merges:r.merges},csv:'materiel.csv',archiveErrors};
await fs.writeFile(path.join(root,'docs','schematics','material-split-check.json'),JSON.stringify(summary,null,2));
console.log(JSON.stringify(summary));
