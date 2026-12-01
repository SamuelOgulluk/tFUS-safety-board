"""Check saved tFUS filter values, nominal RC calculations and wiring changes.

This is not an ADL5511 simulation or a pulse-energy accuracy qualification.
Run after exporting the two XML netlists with KiCad.
"""
from pathlib import Path
import argparse
import math
import xml.etree.ElementTree as ET

EXPECTED = {
    'C22': ('100nF', '22nF'), 'C23': ('100nF', '22nF'),
    'C24': ('33nF', '8.2nF'), 'C27': ('33nF', '8.2nF'),
    'C25': ('22nF', '4.7nF'), 'C26': ('22nF', '4.7nF'),
    'C3': ('1nF', '100pF'), 'C4': ('1nF', '100pF'),
    'C66': ('100nF', '1nF'), 'C67': ('100nF', '1nF'),
}
FEEDBACK = {('U29', p) for p in ['2', '6', '9', '13']}


def load(path):
    root = ET.parse(path)
    components = {c.get('ref'): c for c in root.findall('.//components/comp')}
    nets = [frozenset((n.get('ref'), n.get('pin')) for n in net.findall('node'))
            for net in root.findall('.//nets/net')]
    return components, nets


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--before', default='tmp/tfus_filters_before.xml')
    parser.add_argument('--after', default='tmp/tfus_filters_after.xml')
    args = parser.parse_args()
    before, old_nets = load(args.before)
    after, new_nets = load(args.after)
    assert before.keys() == after.keys(), 'Component set changed'
    for ref, old in before.items():
        new = after[ref]
        assert old.findtext('footprint') == new.findtext('footprint'), ref
        old_value, new_value = old.findtext('value'), new.findtext('value')
        if ref in EXPECTED:
            assert (old_value, new_value) == EXPECTED[ref], (ref, old_value, new_value)
        else:
            assert old_value == new_value, ref
    def stripped(nets):
        return {n - FEEDBACK for n in nets if n - FEEDBACK}
    assert stripped(old_nets) == stripped(new_nets), 'Unexpected connectivity change'
    for output, minus, resistor in [('1','2','R40'), ('7','6','R41'),
                                    ('8','9','R46'), ('14','13','R47')]:
        assert any({('U29', output), ('U29', minus), (resistor, '1')} <= n
                   for n in new_nets), (output, minus)
    expected_unchanged = {'C18':'100nF','C20':'100nF','C19':'1nF','C21':'1nF',
                          'R1':'10k','R2':'10k','R8':'20k','R9':'20k',
                          'R40':'1k','R41':'1k', **{'C'+str(i):'100nF' for i in range(68,74)}}
    for ref, value in expected_unchanged.items():
        assert after[ref].findtext('value') == value, ref
    filters = [
        ('FLT1 reference', 10000, 1e-9 + 5e-12),
        ('FLT2 envelope', 400, 4.7e-9 + .4e-12),
        ('FLT3 envelope', 250, 8.2e-9 + .8e-12),
        ('FLT4 RMS', 400, 22e-9 + 20e-12),
        ('Analog1/2', 1/(1/10100 + 1/20000), 100e-12),
        ('MCP3208 CH0/1', 1000, 1e-9),
    ]
    for name, resistance, capacitance in filters:
        tau = resistance * capacitance
        print(f'{name}: tau={tau*1e6:.4f} us; fc={1/(2*math.pi*tau)/1000:.4f} kHz')
    # Passive two-pole envelope rejection, NOT an RMS accuracy prediction.
    t2, t3 = filters[1][1]*filters[1][2], filters[2][1]*filters[2][2]
    h = 1/math.sqrt((1+(2*math.pi*400000*t2)**2)*(1+(2*math.pi*400000*t3)**2))
    print(f'FLT2/3 passive rejection at 400 kHz: {20*math.log10(h):.2f} dB')
    print('PASS: ten capacitor values; unchanged packages and other values; '
          'only four intended U29 feedback pin connections added.')
    print('Limits: internal resistor tolerances, DC bias, nonlinear dynamics, '
          'ADC aliasing/acquisition and real pulse energy are not validated.')


if __name__ == '__main__':
    main()
