"""Supply envelope from actual limiter resistors plus explicit per-load evidence.
Missing maximum currents prevent approval; typical/guessed loads cannot pass.
"""
from pathlib import Path
import argparse,json,xml.etree.ElementTree as E
ROOT=Path(__file__).resolve().parents[1]
def evaluate(loads,margin=.2):
    totals={'5V':0.,'3V3':0.};unknown=[]
    for item in loads:
        rail=item['rail'];maximum=item.get('maximum_a')
        if rail not in totals:raise ValueError('Unknown rail '+rail)
        if maximum is None:unknown.append(item['references']);continue
        if isinstance(maximum,bool) or not isinstance(maximum,(int,float)) or not 0<=maximum<10:raise ValueError('Invalid maximum current')
        if not item.get('evidence'):raise ValueError('Maximum current needs evidence')
        totals[rail]+=maximum
    # Max tolerance of current limit, not a distribution. Reserve additional 20% design margin.
    limits={'6V5':(.4516878049*.896),'5V':(.4004241379*.896),'3V3':(.1259395172*.896)}
    totals['6V5']=totals['5V']+totals['3V3']+.010 # explicit 10mA reserve for regulator quiescent/auxiliary consumption
    passes={rail:totals[rail]<=lim*(1-margin) for rail,lim in limits.items()}
    return {'status':'INCOMPLETE' if unknown else 'PASS_ENVELOPE' if all(passes.values()) else 'OVER_BUDGET',
        'unknown_maximums':unknown,'maximum_currents_a':totals,'minimum_limiter_currents_a':limits,
        'usable_currents_with_margin_a':{r:v*(1-margin) for r,v in limits.items()},'margin':margin,
        'passes':{r:None for r in limits} if unknown else passes,'ldo_dissipation_w':{'5V':1.5*totals['5V'],'3V3':3.2*totals['3V3']},
        'thermal_status':'NOT_VALIDATED; copper, ambient, thetaJA and inrush measurements required',
        'note':'10mA upstream allowance is an assumption to replace with evidence; source 0.5A limit must also hold'}
def template():
    groups=[('U8 U9','5V','ADL5511'),('U12 U32','5V','OPA810'),('U13 U14 U33','5V','TLV3502'),
      ('U87 U90 U100','5V','RECOM input: include no-load current, load dependence and start-up'),
      ('J14 Nucleo E5V','5V','Nucleo + attached loads; USB/E5V jumper configuration'),
      ('U4 U27 U66 and 5V auxiliaries','5V','relay input, gates, references and resistor networks'),
      ('U17 U28 U29','3V3','DAC ADC opamps'),('U43 U44 U45 U63 U64 U65','3V3','supervisors and watchdog'),
      ('U86 U89 U99 logic VDD','3V3','three driver logic sides'),
      ('remaining logic/references/resistor networks','3V3','all remaining supply currents, static and switching')]
    return [{'references':r,'rail':v,'description':d,'maximum_a':None,'evidence':None,'inrush_peak_a':None,'inrush_duration_ms':None} for r,v,d in groups]
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--loads',type=Path);a.add_argument('--output',type=Path,default=ROOT/'output/corrections_20261113');args=a.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    loads=json.loads(args.loads.read_text()) if args.loads else template()
    if not args.loads:(args.output/'power_loads_to_measure.json').write_text(json.dumps(loads,indent=2))
    result=evaluate(loads);(args.output/'power_budget.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
