"""Inventory every capacitor in a freshly exported KiCad XML netlist.

Nominal circuit calculations only: no detector, ADC or safety qualification.
Run: python hardware/tools/audit_tfus_filters.py tmp/audit_filters_current.xml
"""
import json
import math
from pathlib import Path
import sys
import xml.etree.ElementTree as ET


def audit(path):
    root = ET.parse(path).getroot()
    parts = {c.get('ref'): c for c in root.findall('./components/comp')}
    pins = {}
    for net in root.findall('./nets/net'):
        for n in net.findall('node'):
            pins[n.get('ref'), n.get('pin')] = net.get('name')
    groups = {
        'RMS output divider': [3, 4],
        'RF coupling RMS': [18, 20],
        'ADL FLT1': [19, 21],
        'ADL FLT2 envelope unused': [25, 26],
        'ADL FLT3 envelope unused': [24, 27],
        'ADL FLT4 RMS': [22, 23],
        'RF coupling fast': [40],
        'RF bias reference': [41, 42],
        'DAC thresholds coupled to ADC readback': [47, 48, 49, 50],
        'Supervisor SENSE': [51, 54],
        'Supervisor reset release timing': [52, 55],
        'RF presence monostable timing': [57],
        'ADC RMS': [66, 67],
        'ADC thresholds': [68, 69, 70, 71],
        'ADC rail readback': [72, 73],
        'DAC reference bypass': [46],
        'ADC reference bypass': [76],
        'Supply decoupling': [1, 2, 5, 6, 7, 8, 12, 13, 14, 15, 16, 17,
                              28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39,
                              43, 44, 45, 53, 56, 58, 59, 60, 61, 62, 63, 64,
                              65, 74, 75, 77, 78, 79, 80],
    }
    categories = {}
    for name, numbers in groups.items():
        for number in numbers:
            ref = f'C{number}'
            assert ref not in categories, ref
            categories[ref] = name
    capacitors = {r for r in parts if r.startswith('C') and r[1:].isdigit()}
    assert capacitors == categories.keys(), ('Unclassified/missing capacitors', capacitors ^ categories.keys())

    # Validate the coupled networks before using their topology in calculations.
    for series, local, branch, reservoir, dacpin in [
            ('R15', 'C47', 'R42', 'C68', '2'),
            ('R16', 'C48', 'R43', 'C69', '3'),
            ('R17', 'C49', 'R44', 'C70', '4'),
            ('R18', 'C50', 'R45', 'C71', '5')]:
        assert pins[series, '1'] == pins['U17', dacpin]
        assert pins[series, '2'] == pins[local, '1'] == pins[branch, '1']
        assert pins[branch, '2'] == pins[reservoir, '1']
        assert pins[local, '2'] == pins[reservoir, '2'] == 'GND'
        for ref, value in [(series, '100'), (local, '1nF'), (branch, '1k'), (reservoir, '100nF')]:
            assert parts[ref].findtext('value') == value, ref

    def rc(name, resistance, capacitance):
        tau = resistance * capacitance
        return dict(name=name, tau_us=tau*1e6, fc_Hz=1/(2*math.pi*tau))

    nominal = [
        rc('FLT1', 10000, 1.005e-9), rc('FLT2', 400, 4.7004e-9),
        rc('FLT3', 250, 8.2008e-9), rc('FLT4', 400, 22.02e-9),
        rc('Analog1/2 approximate', 1/(1/10100+1/20000), 100e-12),
        rc('MCP3208 CH0/1 ideal buffer', 1000, 1e-9),
        rc('MCP3208 CH6/7 ideal buffer', 1000, 100e-9),
        rc('C40 high-pass ideal bias/source', 4400, 100e-9),
        rc('VBIAS unloaded approximate', 5000, 1.1e-6),
        rc('U18 sense', 1/(1/109000+1/10000), 1e-9),
        rc('U19 sense', 1/(1/49900+1/10000), 1e-9),
    ]
    # Ladder: ideal DAC -> R1 -> (C1 to ground, R2 -> C2 to ground).
    # Denominator 1 + a*s + b*s*s = (1+t_fast*s)*(1+t_slow*s).
    r1, r2, c1, c2 = 100, 1000, 1e-9, 100e-9
    a = r1*c1+(r1+r2)*c2
    b = r1*r2*c1*c2
    slow = (a+math.sqrt(a*a-4*b))/2
    fast = b/slow
    report = {
        'source_netlist': str(path),
        'scope': 'Nominal analytical audit; no hardware validation',
        'capacitor_count': len(capacitors),
        'inventory': [dict(ref=r, value=parts[r].findtext('value'), category=categories[r],
                           nets=[pins.get((r, p)) for p in ['1', '2']])
                      for r in sorted(capacitors, key=lambda x:int(x[1:]))],
        'nominal_rc': nominal,
        'threshold_ladder': {
            'assumptions': 'Ideal DAC source, no ADC sampling current or parasitics',
            'slow_tau_us': slow*1e6, 'fast_tau_us': fast*1e6,
            'slow_fc_Hz': 1/(2*math.pi*slow),
            'readback_half_12bit_LSB_step_settling_us_approx': math.log(8192)*slow*1e6,
        },
        'full_scan_SPI_wire_time_us_at_656250_Hz': 16*24/656250*1e6,
        'important': 'RC poles are not bounds on RMS pulse-energy accuracy or RF shutdown time',
    }
    return report


if __name__ == '__main__':
    source = Path(sys.argv[1] if len(sys.argv)>1 else 'tmp/audit_filters_current.xml')
    result = audit(source)
    target = Path('documentation/audit_filtres_tfus_2026-10-22.json')
    target.write_text(json.dumps(result, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    print(f"Classified {result['capacitor_count']} capacitors; verified four loaded threshold ladders.")
    print(json.dumps(result['threshold_ladder'], indent=2))
    print(f'Report: {target}')
