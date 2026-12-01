"""Full-card fault injection: no forcing of the safety outputs under test."""
from pathlib import Path
import json,re
ROOT=Path(__file__).resolve().parents[2]
P=ROOT/'hardware/simulation/ltspice/carte_fonctionnelle'
O=ROOT/'hardware/simulation/ltspice/feedback_fix_20261113';O.mkdir(exist_ok=True)
cases=json.loads((P/'system_cases.json').read_text())+[
    'series_supply_lost_before_rf','shunt_supply_lost_before_rf','all_isolated_supplies_lost_before_rf',
    'series_supply_lost_during_rf','shunt_supply_lost_during_rf','dummy_supply_lost_before_rf']
deck=(P/'system_checked.net').read_text().replace('.step param k 0 8 1','.step param k 0 14 1')
deck=deck.replace('.include models/functional_20261103.lib','.include ../carte_fonctionnelle/models/functional_20261103.lib')
deck=deck.replace('.include parts.lib','.include fault_parts.lib')
deck=deck.replace('.tran 0 320m 0 50u uic','.tran 0 320m 0 50u uic\n.save V(DUM_VH) V(DUM_G) V(DUM_SRC)')
parts=(P/'parts.lib').read_text()
for ref,expr in [('U87','if(((k==9)|(k==11))&(time>240m),0,if((k==12)&(time>274m),0,1))'),
                 ('U90','if(((k==10)|(k==11))&(time>240m),0,if((k==13)&(time>274m),0,1))'),
                 ('U100','if(((k==11)|(k==14))&(time>240m),0,1)')]:
    parts=parts.replace('X'+ref+' P1 P2 P3 P4 SIM_ISODCDC','X'+ref+' P1 P2 P3 P4 INJECT_'+ref)
    parts+='''
* Injection acts only on the converter transfer. Output capacitors and gate feedback remain real circuit elements.
.subckt INJECT_REF IP IM OM OP
BO reg OM V=limit(3*V(IP,IM),0,17)*(EXPRESSION)
RO reg OP 2
BI IP IM I=max(-V(reg,OM)*I(BO),0)/max(.8*V(IP,IM),.1)+5m
RISO OM IM 1T
.ends
'''.replace('INJECT_REF','INJECT_'+ref).replace('EXPRESSION',expr)
(O/'fault_parts.lib').write_text(parts,encoding='ascii')
(O/'feedback_checked.net').write_text(deck,encoding='ascii')
diag=deck.replace('.step param k 0 14 1','.param k=14').replace('.end\n',
    '.meas tran dummy_vh_max MAX V(DUM_VH,DUM_SRC) FROM 250m TO 270m\n.meas tran dummy_vgs_max MAX V(DUM_G,DUM_SRC) FROM 250m TO 270m\n.end\n')
(O/'dummy_diagnostic.net').write_text(diag,encoding='ascii')
(O/'cases.json').write_text(json.dumps(cases,indent=2))
print('Prepared',len(cases),'complete-card cases')
