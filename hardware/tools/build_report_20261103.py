"""Merge scenario results into results.json and write documentation/simulation_20261103.md (French). Numbers are read from the JSON records."""
import json, glob, math
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
CH = ROOT / 'hardware/simulation/ltspice/chain_20261103'
recs = []
for f in sorted(glob.glob(str(CH / 'results/*.json'))):
    if f.endswith('tlv_adaptation.json') or f.endswith('results.json'):
        continue
    d = json.load(open(f, encoding='utf8'))
    if isinstance(d, list):
        recs += d
order = ['PWR', 'THR', 'LAT', 'OVL', 'RNG', 'EST', 'SW2', 'RAIL', 'REFOV', 'WDG', 'CFG', 'CMP', 'STR', 'LTC', 'DET', 'MISC']
recs.sort(key=lambda r: (order.index(r['group']) if r['group'] in order else 99, r['id']))
by = {r['id']: r for r in recs}
cnt = {}
for r in recs:
    cnt[r['status']] = cnt.get(r['status'], 0) + 1
tlv = json.load(open(CH / 'results/tlv_adaptation.json')) if (CH / 'results/tlv_adaptation.json').exists() else {}
(CH / 'results.json').write_text(json.dumps(dict(generated='2026-11-03', netlist='output/audit_20261103/net4.xml', counts=cnt, total=len(recs), tlv_adaptation_check=tlv, scenarios=recs), indent=1, ensure_ascii=False, default=str), encoding='utf8')


def us(x, nd=3):
    return 'n/a' if x is None else f'{x:.{nd}g}'


def key(r):
    m = r['measured']
    g = r['group']
    try:
        if g == 'THR':
            return f"trip {m['trip_W']:.4g} W / nominal {m['nominal_W']} W = {m['dB_vs_nominal']:+.2f} dB (no-trip {m['no_trip_W']:.4g} W)"
        if g == 'LAT' and r['id'].startswith('LAT-lat_p') and 'from_burst_start_ns' in m:
            fb = m['from_burst_start_ns']; ch = m['chain_from_cmp_cross_ns']
            return f"GATE bas {us(fb['GATE_low'])} ns apres debut de salve ({us(ch['GATE_low'])} ns apres franchissement comparateur), SSR entree off {us(fb['SSR_input_off'])} ns"
        if g == 'LAT' and 'tds' in r['id']:
            return f"chaine {us(m['chain_from_cmp_cross_ns'])} ns, GATE bas {us(m['GATE_low_ns'])} ns (delais x3)"
        if g == 'LAT' and 'below' in r['id']:
            return f"ARMED={m['armed_post']} V, trip={m['tripped']}"
        if g == 'LAT' and r['id'].startswith('GAIN'):
            return f"gain {m['measured_gain_to_RF_CMP']} (nominal {m['nominal_gain']}), RF_CMP/crete adaptee {m['measured_vs_matched']}"
        if g == 'OVL':
            return f"trip={m['tripped']}, tampon crete {m['buffer_peak_V']} V, GATE bas {us(m['GATE_low_ns'])} ns"
        if g == 'PWR':
            return json.dumps({k: v for k, v in m.items() if k not in ('end',)}, ensure_ascii=False)[:150]
        if g == 'LTC':
            return f"{m['RF_EVENTS_rising_edges']} fronts RF_EVENTS, RF_PRESENT {m['RF_PRESENT_high_fraction_during_burst']} (fraction), retombe {m['RF_PRESENT_fall_after_burst_us']} us apres la salve"
        if g == 'STR':
            if 'pulse_ns' in m:
                return f"impulsion {m['pulse_ns']:g} ns -> OV_TRIP_STR crete {m['OV_TRIP_STR_peak_V']} V, >1,16 V pendant {m['STR_above_1p16V_ns']} ns, ARMED final {m['ARMED_end']} V"
            return f"OV1_TRIP crete {m['OV1_TRIP_peak_V']} V, ARMED final {m['ARMED_end']} V"
        if g == 'REFOV':
            return f"VBIAS {m['VBIAS_RF_V']} V, ampl. haute/basse {m['upper_amplitude_V']}/{m['lower_amplitude_V']} V => {m['equivalent_trip_power_W_sensitive_range']['upper']}/{m['equivalent_trip_power_W_sensitive_range']['lower']} W, ARMED {m['ARMED_at_end']} V"
        if g == 'RAIL':
            lat = m['latency_us']
            if lat['ARMED_low'] is None:
                return f"rail {m['rail_min_V']}..{m['rail_max_V']} V : pas de declenchement (ARMED final {m['end']['ARMED']} V, GATE {m['end']['GATE']} V)"
            return f"declenche a {m['rail_at_ARMED_fall_V']} V ({lat['ARMED_low']/1e3:.4g} ms apres debut), GATE bas +{(lat['GATE_low']-lat['ARMED_low']):.3g} us"
        if g == 'WDG':
            lt = m['latency_ms_from_last_good_edge']
            return f"ARMED bas {us(lt['ARMED_low'])} ms apres le dernier bon front" if lt['ARMED_low'] is not None else f"pas de declenchement, ARMED final {m['end']['ARMED']} V"
        if g == 'EST':
            if 'latency_ms' in m:
                return f"ARMED bas {m['latency_ms']['ARMED_low']} ms, GATE bas {m['latency_ms']['GATE_low']} ms, SHUTDOWN_N bas {m['latency_ms']['SHUTDOWN_N_low']} ms; re-armement SW2 final ARMED={m.get('after_SW2_rearm',{}).get('ARMED')}"
            if 'latency_us' in m:
                return f"ARMED bas {m['latency_us']['ARMED_low']} us, GATE bas {m['latency_us']['GATE_low']} us, PWR5_OK revient {m.get('PWR5_OK_back_ms')} ms"
            if 'SHUTDOWN_N_fall_us' in m:
                return f"SHUTDOWN_N tombe en {m['SHUTDOWN_N_fall_us']} us, ARMED reste {m['ARMED_during_open_V']} V"
            return json.dumps(m, ensure_ascii=False)[:150]
        if 'latency_us' in m:
            lt = m['latency_us']
            return f"ARMED bas {lt['ARMED_low']} us, GATE bas {lt['GATE_low']} us, ARMED final {m.get('end',{}).get('ARMED')} V"
        if 'tripped' in m:
            return f"trip={m['tripped']} (GATE bas {m.get('GATE_low_from_burst_ns')} ns apres debut de salve)"
        return json.dumps({k: v for k, v in m.items() if k not in ('pre_event', 'end')}, ensure_ascii=False)[:160]
    except Exception as e:
        return 'voir results.json (' + str(e) + ')'


md = []
A = md.append
A('# Verification LTspice de la chaine de securite - carte courante - 3 novembre 2026\n')
A('Netlist : `output/audit_20261103/net4.xml` (308 composants). Outils : `hardware/tools/build_full_card_spice_20261103.py` (traduction netlist -> LTspice), `hardware/tools/sim_chain_20261103.py` (generation des decks, mesures), `hardware/tools/run_chain_scenarios_20261103.py` et `hardware/tools/run_chain_scenarios2_20261103.py` (scenarios), `hardware/tools/check_tlv_adaptation_20261103.py`, `hardware/tools/build_report_20261103.py` (ce rapport). Decks, modeles et resultats : `hardware/simulation/ltspice/chain_20261103/` (`results.json` = tous les scenarios). Aucun fichier KiCad ni outil existant n\'a ete modifie. Les chiffres ci-dessous viennent tous d\'executions LTspice (LTspice 26.1.1, un deck par scenario).\n')
A(f'**Bilan : {len(recs)} scenarios, {cnt.get("PASS",0)} PASS, {cnt.get("FAIL",0)} FAIL, {cnt.get("INFO",0)} INFO (observations sans critere binaire), {cnt.get("NOT RUN",0)} non executes.**\n')
open(CH / 'report_body_tables.md', 'w', encoding='utf8').write('')
# --- tables placed after narrative sections (filled below)
tables = []
tables.append('| ID | Scenario | Critere | Mesure cle | Verdict |\n|---|---|---|---|---|')
for r in recs:
    tables.append(f"| {r['id']} | {r['title']} | {r['criterion']} | {key(r)} | **{r['status']}** |".replace('\n', ' '))
fails = [r for r in recs if r['status'] in ('FAIL', 'NOT RUN')]
infos = [r for r in recs if r['status'] == 'INFO']
text_file = Path(__file__).with_name('report_text_20261103.py')
ns = dict(recs=recs, by=by, cnt=cnt, key=key, us=us, tlv=tlv, fails=fails, infos=infos, tables=tables, md=md, A=A)
exec(compile(text_file.read_text(encoding='utf8'), str(text_file), 'exec'), ns)
(ROOT / 'documentation/simulation_20261103.md').write_text('\n'.join(md) + '\n', encoding='utf8')
print('report written', cnt)
