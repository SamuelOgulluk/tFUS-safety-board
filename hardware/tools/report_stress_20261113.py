from pathlib import Path
import json,csv,hashlib,sys
ROOT=Path(__file__).resolve().parents[2];P=ROOT/'hardware/simulation/ltspice/stress_20261113'
suites=['ht','ht_faults','rf_current','rf_pulses','power_smooth']
results={s:json.loads((P/(s+'_results.json')).read_text()) for s in suites}
assert all(r['completed'] and r['cases_measured']==r['cases_expected'] and not r['relaxed_tolerance_warnings'] for r in results.values())
count=sum(r['cases_expected'] for r in results.values());assert count==97
with (P/'mesures.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f);w.writerow(['suite','case_index_zero_based','conditions_json','measurement','value_SI'])
    for s,r in results.items():
        for row in r['rows']:
            for name,value in row['measures'].items():w.writerow([s,row['case_index'],json.dumps(row['case']),name,value])
original=json.loads((ROOT/'hardware/simulation/ltspice/carte_actuelle/manifest.json').read_text())
unchanged={name:hashlib.sha256((ROOT/'hardware/board_safety'/name).read_bytes()).hexdigest()==sha for name,sha in original['schematics'].items()}
manifest={'ltspice_version':'26.1.1','completed_cases':count,'monte_carlo_samples':400000,'hardware_source_unchanged':unchanged,'tests':{s:{'cases':r['cases_measured'],'relaxed_tolerance_warnings':r['relaxed_tolerance_warnings']} for s,r in results.items()},'files':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in P.iterdir() if p.suffix in ('.net','.lib','.log','.json') and p.name!='campaign_manifest.json'}}
(P/'campaign_manifest.json').write_text(json.dumps(manifest,indent=2))
report='''# Essais de robustesse RF Safety - 13 novembre 2026

## Verdict

**La carte n'est pas validee par cette campagne.** 97 scenarios LTspice termines sans avertissement de tolerance relachee dans les sous-modeles retenus, et 400 000 tirages analytiques, donnent des marges et plusieurs contre-exemples. Ils ne demontrent ni l'absence de declenchement intempestif, ni le respect universel des limites HT, ni un budget de puissance reel suffisant.

Les fichiers KiCad de depart sont inchanges (empreintes dans campaign_manifest.json). Aucun seuil materiel n'a ete releve pour masquer un defaut.

## Campagne executee et fichiers

| Fichier a ouvrir dans LTspice | Scenarios termines | Perimetre |
|---|---:|---|
| ht.net | 29 | 120 W ; 250 kHz, 517 kHz, 1 MHz, 2 MHz ; quatre phases ; delais RC +/-20 % combines ; capacite de charge 1/2/4 nF ; court-circuit/debranchement au connecteur ; bruit sur Blanking ; delai pilote 50/75/90 ns ; ampli ignorant GATE |
| ht_faults.net | 10 | Commandes de grille a 8/12/15/17 V ; perte de commande forcee a zero ; courts-circuits equivalents du chemin serie ou de derivation, ampli ignorant GATE |
| rf_current.net | 28 | Gammes 100 W, 10 W, 1 W, 0,1 W ; 80/90/98/105 % de puissance ; perturbations sur RF_CMP, reference et alimentation 5 V ; impulsions de 20 ns |
| rf_pulses.net | 16 | Impulsions 50/100/300 mV, quatre phases de porteuse ; pseudo-bruit reproductible white(100Meg*time+1311), quatre facteurs d'amplitude |
| power_smooth.net | 14 | Entree 8/10/12/14,5 V ; charges 5 V / 3,3 V variees ; rampes 20 us/1 ms/5 ms ; ondulation 12 V 100 kHz, 0,1/0,5/1 V crete |

Les cas sont numerotes a partir de ZERO dans *_cases.json et *_results.json, mais a partir de UN dans les tableaux .meas des fichiers .log. mesures.csv regroupe toutes les mesures SI.

## 1. Erreur dans l'explication de STOP_N

La netlist actuelle relie EN/UVLO des trois eFuses a leurs entrees brutes respectives, pas a STOP_N. STOP_N recoit les sorties FLT et commande notamment MR du superviseur U18. Le TPS259630 n'a pas de broche MR. **STOP_N ne coupe donc pas directement les trois rails.** L'arret RF depend de la chaine d'interverrouillage, a tester separement dans son ensemble.

La datasheet TI TPS2596, tableau 3, precise aussi que FLT n'est pas active pour une simple sous-tension ou limitation de courant. Une surtension OVLO ou surchauffe peut l'activer. Le vieux modele qui faisait FLT = NOT(power_good) etait donc incorrect sur ce point. Le sous-modele power_functional.lib corrige cette distinction, sans pretendre simuler le verrou thermique.

Source : https://www.ti.com/lit/ds/symlink/tps2596.pdf

## 2. Alimentations : marges et limites

Limites nominales calculees depuis les resistances ACTUELLES et I_lim = 903/R_ILM + 0,0112 A :

| Rail | Resistance | Limite nominale | Plage conservative +/-10,4 %, hors tolerance de resistance |
|---|---:|---:|---:|
| 6,5 V U83 | 2,05 kohm | 451,7 mA | 404,7 a 498,7 mA |
| 5 V U84 | 2,32 kohm | 400,4 mA | 358,8 a 442,1 mA |
| 3,3 V U85 | 7,87 kohm | 125,9 mA | 112,8 a 139,0 mA |

**Les maxima des deux rails aval ne peuvent pas etre additionnes sans depasser l'amont.** Les LDO prelevent essentiellement leurs courants de sortie sur le 6,5 V, auxquels s'ajoutent leurs courants propres.

Dans le sous-modele de puissance, avec charges resistives equivalentes demandant nominalement 150 mA sur 5 V et 50 mA sur 3,3 V : rails etablis vers 6,416 V, 4,966 V, 3,290 V. Ce ne sont PAS des consommations mesurees de la carte. Les DC/DC, le Nucleo et les circuits de mesure sont remplaces ici par les charges balayees.

Avec une charge equivalente de 150 mA sur 3,3 V : rail vers **2,771 V**. Avec demandes combinees 350 mA sur 5 V et 120 mA sur 3,3 V : rails vers **5,181 V / 4,764 V / 3,158 V**. La sous-tension 5 V est alors attendue et ne constitue pas un faux declenchement.

Au branchement rapide de 20 us, l'alimentation ideale du modele fournit un pic d'environ 16,2 A pour charger les capacites amont. Cette valeur depend fortement de l'impedance du cable, de la source et du PTC idealise ; ce n'est pas une prediction garantie du pic reel. Elle montre que les eFuses aval ne suffisent pas a qualifier le branchement a chaud du 12 V.

La regulation parfaite du convertisseur face a l'ondulation 100 kHz est une hypothese du modele : ces essais ne valident PAS sa rejection physique ni sa stabilite.

## 3. HT et grilles

Dans les 29 cas de commutation avec retards actuels, le maximum observe de VDS serie est **276,24 V**. Dans les 10 cas de defaut supplementaires, il atteint **299,44 V**. Aucun de ces echantillons ne franchit les 600 V nominaux du composant utilise. Les etudes anciennes donnant environ 428 V concernent d'autres sequences et restent des scenarios distincts ; le chiffre present ne les annule pas.

La borne du transducteur fictif atteint **270,13 V crete** dans la campagne principale, et 262,45 V dans le sous-ensemble frequences/phases sans defaut. **Aucune conclusion sur sa tenue reelle n'est possible sans sa tension admissible et son reseau mesure.**

VGS observe entre environ -0,54 V et 17,01 V sur les variantes testees. Les alimentations isolees sont ici des sources ideales de commande : leur regulation a faible charge, leurs transitoires et leur demarrage ne sont PAS valides.

Pas de chevauchement serie/derivation ni de fenetre circuit ouvert avec RF selon le critere VGS > 3,5 V dans les 29 cas principaux. Le critere est un indicateur de commande, pas une preuve du courant reel de chaque MOSFET. Les defauts de commande peuvent evidemment laisser les interrupteurs dans un etat different.

Les essais de perte de commande forcent aussi une reprise RF a 60 us alors que les commandes restent a zero : on observe alors une sortie d'ampli non chargee. Ce banc impose Blanking et contourne l'interverrouillage reel. Il ne prouve pas que la carte se rearme ainsi ; il identifie le scenario que l'interverrouillage doit interdire.

MOSFET generique sans validation de l'avalanche, parasites de PCB absents, retard Tomco impose, transducteur fictif : **aucune garantie HT universelle**. L'energie et la puissance impulsionnelles de R174 doivent etre confrontees a sa datasheet, pas a sa seule valeur continue 2 W.

## 4. Bruit et coupures sous la consigne

Dans les essais nominaux de detection rapide a 517 kHz :

| Limite du profil d'exemple | 80 % | 90 % | 98 % | 105 % |
|---|---|---|---|---|
| 100 W | Pas de trip | Pas de trip | Trip | Trip |
| 10 W | Pas de trip | Pas de trip | Trip | Trip |
| 1 W | Pas de trip | Pas de trip | Trip | Trip |
| 0,1 W | Pas de trip | **Trip** | Trip | Trip |

Trip signifie sortie d'au moins un comparateur > 2,5 V dans la fenetre 40-100 us. Le verrou, CLEAR_N et la coupure Tomco ne sont pas simules dans ce banc RF. Ce sont donc des evenements de detection, pas des temps d'arret complets.

A 90 W pour une limite de 100 W :

- Sinus 20 MHz de 10 mV sur RF_CMP : aucun trip observe ; 100 et 300 mV : trip.
- Une impulsion positive de **50 mV pendant 20 ns**, pres d'une crete positive RF, suffit a produire un trip. La meme impulsion a trois autres phases testees ne le produit pas. 100 et 300 mV ont la meme dependance de phase dans cette grille.
- Pseudo-bruit sur RF_CMP : pas de trip pour facteurs 0,01 et 0,03 ; trip pour facteurs 0,1 et 0,3. Les facteurs white ne sont PAS assimiles a une valeur RMS mesuree.
- Perturbations sinusoidales 1 MHz de 10/100/300 mV sur reference ou alimentation : aucun evenement dans ce banc aux conditions retenues. Le superviseur de tension et les autres circuits partageant ces rails ne sont pas inclus ; cela ne prouve PAS l'absence d'arret global.

Les 400 000 tirages analytiques (100 000 par gamme) utilisent resistances independantes uniformes +/-0,1 %, reference +/-0,2 %, erreur DAC +/-1,5 mV et offset comparateur suppose +/-5 mV. Ils donnent une puissance de trip mediane proche de 95,5 % des limites 100 W/1 W, mais **86,5 %** des limites 10 W/0,1 W. La marge fixe de 15 mV du profil d'exemple et les tolerances expliquent ces declenchements anticipes. Ce calcul n'est pas une certification statistique : distributions et independance sont des hypotheses, et la dynamique du modele fournisseur differe du calcul statique.

## 5. Limites et essais manquants

Le schema global complet a ete lance : son demarrage perd la convergence vers 1,05 ms. Le sous-modele de puissance initial perdait aussi la convergence au seuil EN idealise du LDO (~0,9 V). Dans power_smooth.net, l'activation est regularisee par une rampe supposee et les courants des LDO sont reportes vers leurs entrees. Les 14 cas convergent sans relachement de tolerance, mais cette modification ne qualifie pas le demarrage du composant reel.

Les simulations terminees ici sont donc des **sous-systemes**, pas 97 simulations valides de l'integralite des 414 composants.

Non valides : budget reel de consommation, courant d'appel des trois RECOM, thermique des LDO/MOSFET/PTC, tenue transducteur, couplages PCB, tolerances de tous les drivers, CMTI/UVLO reels, chutes de masse, ESD/EFT normatifs, DAC bloque ou SPI corrompu, conversions ADC, boucle firmware/watchdog en charge, sequencage complet de demarrage/rearmement, branchement USB Nucleo et retours d'alimentation, mesure RMS de tirs courts, calibration absolue du coupleur et des deux canaux.

Le banc RF simule J1. J2 n'a pas ete execute separement : une symetrie de schema ne remplace pas un etalonnage ni un essai de sa voie complete.

## Priorites concretes

1. Mesurer ou borner les consommations 5 V / 3,3 V et leurs appels de courant, avec marge par rapport aux limites minimales, avant de choisir toute modification de seuil.
2. Etalonner les deux voies et definir la marge entre puissance de travail et puissance de coupure ; ne pas viser une immunite au bruit sans marge de seuil definie.
3. Obtenir la tension maximale du transducteur et mesurer les retards GATE/RF et les grilles au banc, d'abord sur charge fictive.
4. Verifier dans le circuit complet que perte de 15 V, MOSFET defaillant, arret d'urgence et watchdog empechent toute reprise ; les stimuli imposes des sous-modeles ne le demontrent pas.
5. Corriger les descriptions de STOP_N/eFuse et rendre le modele global convergent avec des comportements de demarrage justifies avant de declarer un resultat de bout en bout.

## Reproduction et traces

Ouvrir les cinq fichiers .net du tableau, puis Run, dans LTspice 26.1.1. Conserver leur arborescence avec le projet : certains includes pointent vers les modeles existants. Les fichiers .log contiennent les .meas par pas ; les .raw conservent les courbes. campaign_manifest.json enregistre les empreintes et l'etat des sources.

Generation : hardware/tools/build_stress_20261113.py. Analyse : hardware/tools/analyse_stress_20261113.py. Rapport : hardware/tools/report_stress_20261113.py.

rf.net et ses anciens resultats ne font PAS partie des 97 essais retenus : un premier stimulus etait mal normalise entre source 50 ohms et entree 75 ohms. rf_current.net corrige cette normalisation. verification.net et power.net arretes pour non-convergence ne comptent pas comme succes.
'''
(P/'RAPPORT.md').write_text(report,encoding='utf-8')
# Native plot settings so the raw files open with useful traces.
for s in suites:
    names=(['V(vd1)','V(vd2)','V(vt)'] if s.startswith('ht') else ['V(V6V5)','V(V5)','V(V3V3)'] if s.startswith('power') else ['V(rf_cmp)','V(v_ov_hi)','V(v_ov_lo)','V(outa)','V(outb)'])
    end=.05 if s.startswith('power') else 75e-6 if s.startswith('ht') else 100e-6
    hi=320 if s.startswith('ht') else 7
    traces=' '.join('{'+str(524290+i)+',0,"'+v+'"}' for i,v in enumerate(names))
    (P/(s+'.plt')).write_text('[Transient Analysis]\n{\n Npanes: 1\n {\n traces: '+str(len(names))+' '+traces+f"\n X: (' ',0,0,{end/10},{end})\n Y[0]: (' ',0,0,{hi/10},{hi})\n Y[1]: ('_',0,1e+308,0,-1e+308)\n Volts: (' ',0,0,1,0,{hi/10},{hi})\n Log: 0 0 0\n GridStyle: 1\n }}\n}}\n")
print('report saved;',count,'completed cases; source unchanged',all(unchanged.values()))
