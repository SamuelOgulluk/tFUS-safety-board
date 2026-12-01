from pathlib import Path
import sys,json,math,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'output/adl5511_517k_50us/plot_dependencies'))
import numpy as np
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0,'hardware/tools');from spice_raw import read
P=Path('hardware/simulation/ltspice/adl5511_517k_50us');O=Path('output/adl5511_517k_50us');O.mkdir(exist_ok=True)
a=json.loads((P/'analysis.json').read_text());rows={r['name']:r for r in a['rows']};runs=json.loads((P/'run_results.json').read_text());assert len(runs)==12 and all(r['completed'] for r in runs)
d=read(P/'pulse_50us.raw');t=d['time'];us=(t-100e-6)*1e6;eq_adc=(d['v(adc_ch0)']-a['adc_baseline_V'])/a['adc_calibration_gain_V_per_Vrms'];target=rows['pulse_50us']['input_true_burst_Vrms']
def cumulative(y):return np.r_[0,np.cumsum((y[1:]+y[:-1])*.5*np.diff(t))]
energy_ref=cumulative(d['v(rfin)']**2);energy_model=cumulative(eq_adc**2);e=target**2*50e-6
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.alpha':.2,'figure.facecolor':'white'})
fig,ax=plt.subplots(3,1,figsize=(10,10),sharex=True,layout='constrained');fig.suptitle('517 kHz · tir de 50 µs — simulation LTspice à modèle réduit',fontsize=15)
ax[0].plot(us,d['v(rfin)'],color='#687b88',lw=.8,label='RF réelle au nœud RFIN simulé');ax[0].set_ylabel('Tension RF (V)');ax[0].legend(loc='upper right');ax[0].set_ylim(-.55,.55)
ax[1].plot(us,d['v(rms_eq)'],label='RMS idéale + filtre FLT4',color='#1b75a5');ax[1].plot(us,eq_adc,label='Entrée ADC ramenée en RMS RF, après calibration CW',color='#c05a30',lw=1.5);ax[1].hlines(target,0,50,color='black',linestyle='--',label='RMS RF exacte du tir simulé');ax[1].set_ylabel('RMS équivalente (V)');ax[1].legend(loc='upper right',fontsize=8);ax[1].set_ylim(0,.4)
ax[2].plot(us,100*energy_ref/e,color='black',label='Intégrale de RF²');ax[2].plot(us,100*energy_model/e,color='#c05a30',label='Intégrale de la mesure RMS calibrée²');ax[2].set_ylabel('Énergie relative (%)');ax[2].set_xlabel('Temps depuis le début du tir (µs)');ax[2].legend(loc='lower right',fontsize=9);ax[2].set_ylim(0,110)
for z in ax:z.axvspan(0,50,color='#a7c2d0',alpha=.15);z.axvline(50,color='#697c8d',linestyle=':',lw=1);z.set_xlim(-10,180)
fig.supxlabel('Modèle comportemental non fabricant : résultat de cohérence, pas précision garantie de l’ADL5511.',fontsize=9)
fig.savefig(O/'tir_50us.png',dpi=180);fig.savefig(O/'tir_50us.svg');plt.close(fig)
# Native schematic wrapper: opens in LTspice and includes the inspected test deck.
inc=(P/'pulse_50us.net').read_text().replace('\n.end\n','\n');(P/'pulse_50us.inc').write_text(inc,encoding='ascii')
(P/'essai_517k_50us.asc').write_text('Version 4\nSHEET 1 1400 700\nTEXT 48 40 Left 3 ;517 kHz - 50 us: filtre RMS idealise, PAS modele fabricant ADL5511\nTEXT 48 100 Left 2 ;Run: RF input, ideal RMS and analog ADC input.\nTEXT 48 140 Left 2 ;Circuit complet de cet essai dans pulse_50us.inc (meme dossier).\nTEXT 48 200 Left 2 !.include pulse_50us.inc\n',encoding='ascii')
plot='''[Transient Analysis]
{
   Npanes: 3
   {
      traces: 1 {524290,0,"V(rfin)"}
      X: ('u',0,0.00009,0.00002,0.00028)
      Y[0]: (' ',0,-0.5,0.1,0.5)
      Y[1]: ('_',0,1e+308,0,-1e+308)
      Volts: (' ',0,0,1,-0.5,0.1,0.5)
      Log: 0 0 0
      GridStyle: 1
   }
   {
      traces: 1 {524290,0,"V(rms_eq)"}
      X: ('u',0,0.00009,0.00002,0.00028)
      Y[0]: (' ',0,0,0.05,0.4)
      Y[1]: ('_',0,1e+308,0,-1e+308)
      Volts: (' ',0,0,1,0,0.05,0.4)
      Log: 0 0 0
      GridStyle: 1
   }
   {
      traces: 1 {524290,0,"V(adc_ch0)"}
      X: ('u',0,0.00009,0.00002,0.00028)
      Y[0]: (' ',0,0,0.05,0.5)
      Y[1]: ('_',0,1e+308,0,-1e+308)
      Volts: (' ',0,0,1,0,0.05,0.5)
      Log: 0 0 0
      GridStyle: 1
   }
}
'''
(P/'essai_517k_50us.plt').write_text(plot,encoding='ascii');(P/'pulse_50us.plt').write_text(plot,encoding='ascii')
nom=rows['pulse_50us'];fine=rows['pulse_50us_fine_step'];conv=abs(nom['adc_last_5us_error_pct']-fine['adc_last_5us_error_pct']);assert conv<.01
manifest={'LTspice_runs_completed':12,'all_reached_stop_time':True,'manufacturer_ADL_model':False,'numerical_convergence_delta_percentage_points':conv,'gain_offset_at_517k_not_validated':True,'ADC_timing_quantization_not_simulated':True,'phase_and_cap_sweeps_not_exhaustive_corners':True,'native_schematic_unmodified':True,'native_source_hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('hardware/board_safety').glob('*.kicad_sch') if p.stem!='support_nucleo'},'deck_hashes':{c['name']:hashlib.sha256((P/(c['name']+'.net')).read_bytes()).hexdigest() for c in json.loads((P/'cases.json').read_text())},'measurements':a}
(O/'resultats.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
phases=[rows['pulse_50us'+suffix]['adc_last_5us_error_pct'] for suffix in ['', '_phase90','_phase180','_phase270']]
report=f'''# LTspice : cohérence des filtres à 517 kHz, tirs minimaux de 50 µs

## Conclusion limitée au modèle

Les 12 essais ont terminé dans LTspice. Avec le modèle idéal décrit ci-dessous, les valeurs actuelles permettent une lecture approchant le régime établi dans les 5 dernières microsecondes d’un tir de 50 µs. Ce résultat ne constitue pas une précision garantie du composant réel.

Sur le tir nominal, la moyenne de la mesure analogique à l’entrée de l’ADC, ramenée en volts RMS RF par une calibration continue simulée, vaut {nom['adc_mean_last_5us_Vrms']:.6f} V, contre {nom['input_true_burst_Vrms']:.6f} V RMS pour le signal réel au nœud RFIN du modèle, soit {nom['adc_last_5us_error_pct']:.3f} %. Cette erreur est celle du modèle, pas celle de l’ADL5511 réel.

Une intégration de la mesure RMS calibrée au carré limitée strictement aux 50 µs ne récupère que {nom['energy_adc_window_ratio']*100:.2f} % de l’énergie du tir simulé. En prolongeant jusqu’à 250 µs après le tir, elle récupère {nom['energy_adc_plus_tail_ratio']*100:.2f} %. Cette récupération presque complète vient essentiellement de la conservation d’aire du filtre idéal ; elle ne valide pas l’énergie mesurée par le circuit réel.

Les quatre phases testées donnent une erreur de fin de tir allant de {min(phases):.3f} à {max(phases):.3f} %. Le balayage commun ±5 % des capacités donne environ −0,335 à −0,468 %. Ce ne sont pas des bornes de précision : les erreurs de gain, offset, température, non-linéarité et filtres internes restent hors modèle. Le passage du pas maximal 10 ns à 5 ns change l’erreur de fin de tir de {conv:.5f} point de pourcentage.

## Circuit et hypothèses

Les valeurs sont vérifiées contre l’export du schéma actif : R6=75 Ω, C18=100 nF, R1=10 kΩ, R8=20 kΩ, C3=100 pF, R40=100 Ω, C66=1 nF, branche RF rapide 8,87 kΩ/2,2 kΩ et C40=100 nF. L’alimentation et les tampons sont supposés idéaux et déjà établis.

Le générateur possède 50 Ω de résistance source et représente 0,30 V RMS incident équivalent chargé par 50 Ω, correspondant nominalement à 30 V RMS sur la ligne avant un couplage de 40 dB. Les 75 Ω en parallèle avec le détecteur modélisé par 250 Ω et la branche rapide produisent environ 0,321 V RMS au détecteur. Cette différence est un effet de charge dans le modèle, pas une erreur RMS.

Le filtre RMS est représenté par carré du signal RF, 400 Ω et 22 nF + 20 pF, puis racine carrée. Le gain illustratif 1,9 et l’offset illustratif 23 mV ne sont pas des paramètres étalonnés à 517 kHz. Le gain de lecture est corrigé par comparaison à une simulation continue de 1 ms, sur les 50 dernières périodes entières ; le zéro est soustrait avant la mise au carré des lectures. L’ADC n’est pas numérisé : seuls son signal analogique d’entrée et les RC qui le précèdent sont modélisés.

FLT1 (10 kΩ, 1 nF + 5 pF), FLT2 (400 Ω, 4,7 nF + 0,4 pF) et FLT3 (250 Ω, 8,2 nF + 0,8 pF) sont représentés comme branches de diagnostic séparées, avec buffers de détection idéaux. Ils ne sont pas artificiellement mis en cascade dans la voie RMS. Leur interaction complète avec l’algorithme interne du composant n’est donc pas validée. La page fabricant consultée propose des S-paramètres mais aucun macromodèle transitoire ADL5511 exploitable n’a été identifié.

Les essais incluent 10, 50, 100, 200 et 1000 µs ; quatre phases pour 50 µs ; deux variations communes des capacités ; un pas deux fois plus fin et un train 50 µs ON / 50 µs OFF. Pour le train, on compare l’énergie sur une période entière : compter une « queue » isolée inclurait les tirs suivants et serait erroné.

## Conséquences pour le futur firmware

Une lecture d’amplitude pendant le tir devrait être synchronisée vers sa fin ; le modèle ne vérifie pas que le balayage de huit canaux de l’ADC atteint cette fenêtre de 5 µs. Pour les moyennes de puissance, éviter de tronquer arbitrairement les lectures à l’arrêt RF : traiter aussi la décroissance ou caractériser une correction. La calibration et la caractérisation des tirs sur le composant réel restent indispensables. Aucune modification de condensateur, de schéma, de PCB ou de firmware n’est faite.

## Reproduire

Ouvrir hardware/simulation/ltspice/adl5511_517k_50us/essai_517k_50us.asc dans LTspice puis Run. Trois panneaux sont prévus : RF à RFIN, RMS idéale filtrée et tension analogique à l’entrée ADC. Le fichier pulse_50us.inc contient tout le montage de l’essai et doit rester dans le même dossier. Les 12 fichiers .net sont aussi exécutables individuellement. Les scripts hardware/tools/build_adl_517k_50us.py, run_adl_517k_50us.py et analyze_adl_517k_50us.py permettent de reproduire les calculs ; le schéma natif est conservé.

Sources : [ADL5511, description et équations des filtres](https://www.analog.com/media/en/technical-documentation/data-sheets/adl5511.pdf), [ressources fabricant](https://www.analog.com/en/products/adl5511.html). Les anciennes simulations de carte complète restent historiques et ne sont pas réutilisées pour conclure ici.
'''
(O/'RAPPORT.md').write_text(report,encoding='utf8');(P/'README.md').write_text(report,encoding='utf8')
print(json.dumps({'nominal_50us':nom,'convergence_pp':conv,'figure':str(O/'tir_50us.png')},indent=2))
