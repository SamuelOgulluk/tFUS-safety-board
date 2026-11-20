# RF safety alternatives — market review

Research date: 7 October 2026. Public manufacturer documentation and listed distributor prices; no manufacturer correspondence or binding quotations obtained.

## Decision summary

Commercial protection controllers, RF switches, power monitors and integrated ultrasound generators exist. No product in this review has demonstrated the complete proposed Safety1/Safety2 function at 200 kHz–2 MHz and the provisional 120 W CW amplifier worst case.

The strongest options are: reuse purchased protection blocks while retaining a custom independent output stage; commission the output switch from a specialist; consider a commercial 1–2 MHz GaN switch if the operating band can change; or replace the drive chain with an integrated ultrasound generator. A safety relay plus power cutoff is a reduced-function architecture, not an equivalent replacement.

Budget: both safety boards below USD 1,000, excluding purchased coupler, power loads, enclosure and connectors. No total commercial alternative is quoted or demonstrated within that budget. Individual component prices do not include implementation, calibration or validation.

## A. Modular protection around the existing amplifier

### PCS Electronics — Amplifier Protection Board with DigiAmp

- Purchased board with adjustable reflected-power, output-power and supply-current thresholds; temperature monitoring and fan control.
- Protection acts by reducing amplifier bias. It requires external directional sensing and access to compatible amplifier control connections.
- Listed standard board: EUR 89.99 excluding VAT; full combination EUR 119.99. Prices are web listings, not quotations.
- Does not establish independent output isolation, RF dump transfer, sliding-window power limits, anti-CW timing or multi-track knob diagnostics.
- Low-frequency detector compatibility and fault-to-shutdown maximum delay are not established by the product page.
- Suitable for evaluation as an amplifier-protection/control block. Not a plug-and-play external Safety2 for a sealed amplifier with unavailable bias control.

Source: https://www.pcs-electronics.com/shop/ham-radio-products/rf-amplifier-pallets-ham-radio/amplifier-protection-board-with-digiamp/

### W6PQL — Ultimate Amplifier Control Board

- Purchasable controller/kit with published circuit description: load-fault latch, thermal protection, sequencing and driver hold-off.
- Requires an external VSWR detector. The controller handles detected DC signals; this does not qualify a particular RF coupler at our frequencies.
- Ordinary sequencing has millisecond-scale delays. The documented KILL connection can bypass the sequencer delay when connected to a separate FET supply switch; no guaranteed complete fault response is specified here.
- The FET supply switch cuts amplifier DC power, not the RF output line. Stored amplifier energy can delay RF extinction.
- Useful reusable circuitry; output isolation, dump/damping, burst/average ceilings and patient-specific validation remain necessary.
- Current purchase price not verified in this review.

Sources: https://www.w6pql.com/amplifier_control_board.htm and https://www.w6pql.com/parts_i_can_provide.htm

### Mini-Circuits — ZASWA-2-50DRA+ upstream RF switch

- Connectorized absorptive SPDT with TTL control; published DC–5 GHz range and 20 ns typical control-to-RF switching.
- Candidate for Safety1 only. RF must be DC-blocked; low-frequency range depends on external coupling capacitors.
- Low-frequency dynamic range decreases; the listed 31 dBm absolute power rating applies at 500–5000 MHz, not automatically at 200 kHz.
- Listed USD 184.88 for one; zero stock shown when checked. Adds no fault detection, timers or independent patient protection by itself.
- Could remove upstream switch PCB development, subject to actual AWG level, distortion, coupling-capacitor and power-loss tests.

Sources: https://www.minicircuits.com/pdfs/ZASWA-2-50DRA%2B.pdf and https://www.minicircuits.com/WebStore/dashboard.html?model=ZASWA-2-50DRA%2B

## B. Buy the high-power RF switching stage

### TagoreTech — TS86246P / TS86246P-EVB

- Commercial SPDT IC with reference schematic and evaluation board; operating range begins at 1 MHz. Cannot be accepted at 200–999 kHz without new qualification.
- Datasheet: 72 us typical / 93 us maximum switching under stated conditions, ending at 10/90% RF, not guaranteed final isolation.
- At 2 MHz, typical CW compression figure is 52 dBm (~158 W); the 200 W headline is not a universal fault-switching guarantee.
- Reflected-power absolute rating at VSWR 8:1 is left TBD; a 160 V RF peak limit is stated at 30 MHz. Hot-switching at 120 W with open/short loads is not established.
- Startup without control selects RF1. Power-loss routing and transition behavior need qualification.
- Listed IC prices: USD 81.53 DigiKey / USD 56.42 Richardson RFPD. Neither is an assembled safety module price; EVB cost not verified.
- Promising simplification only if 1–2 MHz is sufficient and the manufacturer confirms fault suitability.

Sources: https://www.tagoretech.com/Product_Doc/TS86246P.pdf ; https://tagoretech.com/ts86246p/ ; https://www.digikey.com/en/products/detail/tagoretech/TS86246P/26092190 ; https://shop.richardsonrfpd.com/Products/Product/TS86246P

Engineering check: 120 W into matched 50 ohms is about 109.5 V peak. At a voltage antinode with full reflection, incident and reflected waves can produce approximately 219 V peak before additional switching transients. This is an ideal transmission-line estimate, not a validated local voltage prediction. It explains why a matched-load wattage rating alone is insufficient.

### Dow-Key 402 high-power coaxial switches / Radiall coaxial relays

- Established commercial RF switching families with DC-capable options; exact model and connector must be selected.
- Dow-Key 402-2201 public specification gives 15 ms maximum switching. RF power and hot-switching suitability at our load conditions require model-specific confirmation.
- Radiall Quartz catalog gives contact making up to 5 ms including bounce, and breaking up to 3 ms under stated conditions. These are relay timings, not a full protection-chain guarantee.
- SPDT routing can connect an amplifier to a purchased dump load, with separate sensing and hardware control.
- Carrying power is not the same as interrupting power. A relay cannot be assumed suitable for a runaway amplifier merely because it is rated for high CW power.
- Possible slower isolation/backup option if the permitted fault energy supports it. Not equivalent to a fast electronic switch. Prices require quotations.

Sources: https://www.dowkey.com/products-and-solutions/switches/high-power-coaxial-switches/spdt-high-power-coaxial-switches/spdt-high-power-coaxial-402-series/402-2201-rohs-spdt-high-power-coaxial-switch.html and https://www.radiall.com/media/document_library/Full_Switches_Catalog_2024.pdf

### Jones Microwave — Planar Plasma Switch, custom supplier option

- Manufacturer advertises a customizable DC-capable switch platform, switching below 1 us, and power handling/hot-switching above 50 W.
- No public selected model proves simultaneous 200 kHz–2 MHz, 120 W CW, full mismatch and safe power-loss behavior.
- Candidate for outsourcing RF-stage design and manufacturing; not a verified stocked replacement.
- Requires specification, feasibility confirmation, quotation, delivery commitment and acceptance testing. Cost below USD 1,000 is not demonstrated.

Source: https://www.jonesmicrowave.com/planar-switch

### Kintronic — Enclosed RF Switch, custom supplier option

- Manufacturer explicitly offers custom switches at 100 kHz–2 MHz and 1 kW–1 MW, nominal 50 ohms.
- Confirms that commercial low-frequency, high-power switching exists.
- Public page gives no switching-time, hot-switching or fail-state guarantee; scale may be unsuitable for a compact 120 W interface.
- Secondary sourcing lead; quotation and detailed specification required.

Source: https://www.kintronic.com/shop/enclosed-rf-switch/

## C. Reduced-function hardware stop

### Pilz PNOZsigma safety relay plus amplifier power isolation

- Purchased emergency-stop logic with monitored inputs/reset can replace part of bespoke E-stop logic.
- Does not measure RF power or reflected power, cap acoustic exposure, or transfer RF to a dump load.
- Supply cutoff must include contactor/DC switch timing and residual stored energy. An industrial safety relay's rating does not establish medical system safety.
- A fast RF input inhibit plus a slower supply cutoff can be evaluated as a reduced-function architecture. It does not cover persistent output independently until the amplifier's energy decays.
- No assembly total or permitted fault energy has been established.

Source: https://www.pilz.com/en-INT/eshop/product/751184

An ordinary mains circuit breaker is not an RF power-limit detector: RF overexposure or mismatch need not exceed its trip current. It can be an electrical supply protection component, but cannot replace these detection functions on that basis.

## D. Replace the drive chain with integrated ultrasound equipment

### Sonic Concepts — TPO 100/200 Series

- Integrated ultrasound drive system, rather than an add-on external safety card.
- Manufacturer sheet advertises 100 kHz–10 MHz operation, up to 400 W/channel, internal temperature monitoring, open/short protection, start/stop and external trigger.
- Forward/reflected power monitoring and leakage-current shutdown are listed as optional features.
- Feasible procurement alternative if generator/amplifier replacement is allowed. Exact power-versus-frequency capability, independent fault containment and response time need manufacturer confirmation.
- No public price or equivalent dual-stage manual ceilings established. Does not automatically reproduce our topology.

Source: https://sonicconcepts.com/wp-content/uploads/2024/05/TPO-100-200_05-2024.pdf

### Brainbox / Sonic Concepts — NeuroFUS PRO

- Complete TUS research system, not an inline module for the present amplifier.
- Manufacturer states electrical output-power monitoring and automatic shutdown to prevent sonication in air.
- Product package, transducer frequencies and interfaces differ from the generic current pipeline. Would change project scope.
- No public quote or full independent fault-coverage/timing evidence assessed here.

Source: https://brainbox-neuro.com/brainbox-neuro.com/products/neurofus

## Screened examples that are not equivalent replacements

- Bird 3128A: a monitor/interlock, not RF dump switching; lower limit 450 kHz with appropriate sensing elements, so no full 200 kHz band coverage. Bird now lists legacy Wattcher manuals under discontinued products; availability must be reconfirmed. Do not present as a confirmed currently supported solution.
- Sonic Concepts RFWattmeter: relevant 100 kHz–10 MHz, 20–200 W measurement equipment with average/peak-envelope readings. No independent fast shutdown established by its published description.
- Pasternack PE71S8003: 200 W cold-switching but only 20 W hot-switching; starts at 30 MHz. Excluded despite the 200 W headline.
- CorNic HPRFS-201: DC-capable, 100 W to 4 GHz and up to 15 ms switching excluding command latency. Below 120 W and not a fast autonomous protection module.
- HUBER+SUHNER HF limiter 84111408: 100 kHz–32 MHz, but maximum average power 25 W and limiting threshold 10–12.6 W. Not a 120 W CW output switch or adjustable exposure controller.
- OpenLIFU electrical: real published PCB/schematic files; surveillance, transmitter shutdown and HV rail discharge are useful references. No complete external Safety1/Safety2 replacement identified in the inspected console/transmitter schematics.

Sources: https://birdrf.com/Discontinued-Manuals ; https://birdrf.com/hubfs/learning-center/technical-docs/Bird_2024_Test-Measurement_Catalog-web.pdf ; https://sonicconcepts.com/electronics/ ; https://www.pasternack.com/images/ProductPDF/PE71S8003.pdf ; https://cornictech.com/all-products/hprfs/ ; https://www.hubersuhner.com/en/shop/product/components/surge-protective-devices/surge-protective-devices/84111408/high-power-rf-limiter-for-hf-limiting-threshold-41-dbm ; https://github.com/OpenwaterHealth/openlifu-electrical

## Questions required for a purchasing decision

For RF-stage vendors: full band; guaranteed amplifier worst-case power with margin; bidirectional voltage/current under all reflection phases; switching with RF already present; maximum time to specified isolation; peak transient energy; startup/brownout/power-loss route; dump-load availability and temperature; fault feedback; price and delivery. Ask whether their specifications apply simultaneously, not in separate tests.

For integrated ultrasound suppliers: exact standalone shutdown architecture and independence, documented fault response, electrical/acoustic calibration, admissible protocols and transducers, external E-stop, programmable versus fixed ceilings, and supported integration interfaces.

The maximum permitted exposure after a fault must determine the required total detection-to-acoustic-decay timing. A component's switching speed alone is not a system safety specification. As an electrical upper-bound illustration, 120 W continuing for 15 ms is 1.8 J; continuing for 93 us is 11.2 mJ. These calculations exclude detection, ringdown and other delays, and do not predict absorbed tissue energy or establish safe exposure.

## Slide-ready alternatives

- **Custom safety interface:** retain full proposed coverage; highest internal design and validation effort.
- **Hybrid commercial/custom interface:** purchase sensing/control and RF switches where qualified; retain missing exposure limits and fault logic.
- **Purchased or commissioned RF output switch:** outsource the difficult power stage; confirm full-band hot switching and fail-state behavior.
- **Simplified hardware stop:** RF input inhibit and monitored amplifier power cutoff; lower-function coverage, with residual-energy behavior to assess.
- **Integrated ultrasound drive system:** replace the generator/amplifier chain with TPO or NeuroFUS equipment; procurement cost and fault coverage to confirm.

Recommended discussion: approve investigation of the hybrid/full-band outsourced output-stage routes before committing to complete bespoke PCB manufacturing. The Tagore route is conditional on accepting a 1 MHz lower frequency limit. Preserve the current requirements until an explicit architecture decision and risk assessment justify changes.
