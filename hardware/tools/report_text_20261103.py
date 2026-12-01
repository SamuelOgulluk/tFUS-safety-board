# executed by build_report_20261103.py (namespace: recs, by, cnt, key, us, tlv, fails, infos, tables, md, A)
def rng_(vals):
    vals = [v for v in vals if v is not None]
    return (min(vals), max(vals)) if vals else (None, None)

lat = [r for r in recs if r['group'] == 'LAT' and r['id'].startswith('LAT-lat_p') and 'from_burst_start_ns' in r['measured']]
chain = [r['measured']['chain_from_cmp_cross_ns']['GATE_low'] for r in lat]
chain_ssr = [r['measured']['chain_from_cmp_cross_ns']['SSR_input_off'] for r in lat]
chain_arm = [r['measured']['chain_from_cmp_cross_ns']['ARMED_low'] for r in lat]
gate = [r['measured']['from_burst_start_ns']['GATE_low'] for r in lat]
cmpx = [r['measured']['from_burst_start_ns']['cmp_cross'] for r in lat]
thr = [r for r in recs if r['group'] == 'THR' and 'dB_vs_nominal' in r['measured']]
dbs = [r['measured']['dB_vs_nominal'] for r in thr]
tds = [r for r in recs if r['id'].startswith('LAT-lat_tds3')]

A('\n## 1. Resume\n')
A(f'* Chaine de declenchement RF (OPA810 -> TLV3502 -> LVC32 -> etirement D3/C165/R164 -> HC14/HC30/HC14 -> CLR du verrou U58 et HC21 -> AHCT08) : sur {len(lat)} salves de 5 a 50 us a 200 kHz, 517 kHz et 2 MHz, J1 et J2, les deux gammes, a 2x la limite programmee, la carte declenche a chaque fois. '
  f'Entre le franchissement du seuil a l\'entree du comparateur et GATE < 0,8 V il s\'ecoule {us(rng_(chain)[0])} a {us(rng_(chain)[1])} ns ; SSR entree < 3,5 V : {us(rng_(chain_ssr)[0])} a {us(rng_(chain_ssr)[1])} ns ; ARMED bas : {us(rng_(chain_arm)[0])} a {us(rng_(chain_arm)[1])} ns. Depuis le debut de la salve (abrupte, phase 0) : GATE bas entre {us(rng_(gate)[0])} et {us(rng_(gate)[1])} ns (le franchissement du seuil arrive de {us(rng_(cmpx)[0])} a {us(rng_(cmpx)[1])} ns apres le debut selon la frequence et la gamme). '
  + ('Avec tous les delais numeriques multiplies par 3 : chaine ' + ' / '.join(f"{us(t['measured']['chain_from_cmp_cross_ns'])} ns" for t in tds) + ' (GATE bas ' + ' / '.join(f"{us(t['measured']['GATE_low_ns'])} ns" for t in tds) + ' depuis le debut de salve). ' if tds else '')
  + 'Ces delais sont ceux de macros fonctionnelles (voir section 7), pas des delais constructeur ; le delai de coupure du Tomco (500 ns typ. fiche) et le transducteur ne sont pas inclus.')
A(f'* Seuil reel de declenchement mesure par dichotomie (2 %) : de {min(dbs):+.2f} dB a {max(dbs):+.2f} dB par rapport au seuil nominal de conception (J1 et J2, gammes sensible 0,5 W et haute 50 W, 200 kHz / 517 kHz / 2 MHz). Cela correspond a un declenchement a environ 0,88 x la puissance nominale a 200 et 517 kHz : l\'ecart vient du facteur de charge de la carte (R6 75 ohm // ADL5511 250 ohm = 57 ohm au lieu de 50 ohm, +6,5 % en tension), deja signale dans `documentation/gammes_rf_001_100W_20261030.md` (la carte declenche donc un peu avant la limite : cote securite).')
A(f'* Mise sous tension, armement, reglages : GATE reste bas tant que SW2 n\'est pas presse ; re-armement uniquement par SW2 ; pas de re-armement automatique apres defaut (RF, STOP_N, arret d\'urgence voie 1, watchdog, tension) ; SW2 maintenu pendant un defaut n\'arme pas.')
A(f'* **{cnt.get("FAIL",0)} echecs** (section 4), tous mesures : (1) ligne de selection de gamme (ACT) bloquee non detectee par le controle XOR, avec perte de la limite basse ; (2) OPA810 mort (sortie figee au biais) = aucun declenchement RF ; (3) aucune surveillance de surtension sur 6,5 V, 3,3 V et la reference 2,5 V ; (4) creux de 5 V de 10 us plus court que le filtre des superviseurs non detecte. Aucune de ces defaillances n\'est une erreur de cablage du schema ; ce sont des trous de couverture a decider.')
A('* Limite : l\'ADL5511 n\'a pas de modele SPICE et n\'est caracterise qu\'au-dessus de 100 MHz ; son comportement 0,2-2 MHz est une hypothese. Il n\'intervient pas dans la chaine materielle de declenchement (voie rapide separee), seulement dans la mesure RMS vers le STM32.\n')

A('## 2. Methode et modeles\n')
A('Le deck de chaque scenario contient les 308 references de `net4.xml` (aucune sous-partie de la carte n\'est retiree). Mise sous tension reelle depuis 0 V (`uic`), rails 12 V -> TSR 6,5 V -> TPS7A2601 5 V et UA78M33 3,3 V, REF3025, REF3030, delais CT des TPS3808 (5,7 ms/nF d\'apres la fiche : PWR5_OK monte a 193 ms, HW_SUPPLY_OK a ~60 ms), watchdog TPS3430 (fenetre 1,85-11 ms, tRST 10 ms, d\'apres la fiche), DAC80504 programme par un vrai flux SPI 24 bits, STM32 = sources ideales isolees par un interrupteur (Hi-Z avant le demarrage). Sequence nominale : 12 V a 5 ms, MCU 50 ms, WD 4 ms, SPI 205 ms, CONFIG_VALID 235 ms (apres PWR5_OK), SW2 260-330 ms, Out 310 ms, evenement a 360 ms avec la carte armee, Out et demande GATE hauts (GATE = 4,95 V).')
A('Modeles : OPA810 = modele TI ; comparateurs = coeur TLV3501 TI (le TLV3502 n\'a pas de modele ici) dans une enveloppe d\'alimentation ; LTC6993-2 = modele ADI/LTspice ; tous les autres circuits = macros fonctionnelles (`hardware/simulation/ltspice/chain_20261103/models/functional_20261103.lib`). Pastille de seuils : DAC reglages calcules par `dac_codes()` (VHI = 1,2826 + 0,4566 VDAC, VLO = 0,0758 + 0,4566 VDAC, biais 1,25 V, gains 0,8006 et 8,064), gamme sensible 0,5 W et haute 50 W.')
A('Deux adaptations de modele pour la vitesse/convergence, documentees : (a) la copie `models/TLV3501_LT.lib` remplace les trois lignes de transmission sans perte du coeur TLV3501 (elles imposaient des pas de 2 ns, 400 000 points/ms) ; la ligne de 4,5 ns devient un RC de 6,5 ns ; (b) 50 mV de pre-polarisation (1 kohm) sur les rails logiques et 1 ohm dans l\'alimentation du LTC6993 evitent des defauts de convergence a froid du modele constructeur.')
if tlv:
    A('Controle de l\'adaptation du comparateur (meme coeur, depart 1,0 V, 3,3 V, seuil 1,25 V) : ' + '; '.join(f"{k.replace('cmp_tlv_','')} : montee {v['rise_delay_ns']} ns / descente {v['fall_delay_ns']} ns" for k, v in tlv.items()) + ' (`results/tlv_adaptation.json`).')
A('')
A('## 3. Tableau recapitulatif\n')
for t in tables:
    A(t)
A('')

A('## 4. Echecs (FAIL) avec preuves\n')
def fail_block(sid, titre, analyse):
    r = by.get(sid)
    if r is None:
        return
    m = {k: v for k, v in r['measured'].items() if k not in ('pre_event',)}
    import json
    A(f'### {sid} - {titre}\n')
    A(f'* Deck : `{r["deck"]}`')
    A(f'* Stimulus : {r["stimulus"]}')
    A(f'* Attendu : {r["expected"]} ; critere : {r["criterion"]}')
    A(f'* Mesure : `{json.dumps(m, ensure_ascii=False, default=str)[:900]}`')
    A(f'* Analyse : {analyse}\n')

fail_block('RNG-05', 'Selection de gamme J1 (ACT) bloquee a 0 : non detectee',
           'Le controle GAIN_J1_OK = XOR(REQ, ~ACT) utilise la sortie complementaire de U78, pas le reseau ACT qui commande la broche SEL de U77 (TMUX1136). Un court-circuit ou une coupure du reseau ACT ne change pas GAIN_J1_N : GAIN_J1_OK reste haut (minimum mesure 3,3 V). La carte reste armee alors que le TMUX bascule en gamme x1. Voir RNG-08 pour la consequence sur la limite.')
fail_block('RNG-06', 'Selection de gamme J2 (ACT) bloquee a 0 : non detectee', 'Meme mecanisme sur U78B / U79B / U77B.')
for sid in ('RNG-08', 'RNG-09'):
    if sid in by:
        fail_block(sid, 'Consequence : limite sensible 0,5 W remplacee de fait par une limite ~100x plus haute',
                   'Avec ACT force a 0 le gain tombe a 0,80 au lieu de 8,06 ; une salve a 2x la limite programmee (1 W) donne une crete bien en dessous de la fenetre de seuils (voir comparator_input_peak_V) et le declenchement n\'a pas lieu. A corriger : relire le niveau reel du reseau SEL (comparateur sur la broche U77 ou verification par injection RF avant armement) ; le texte de la fiche gammes le disait deja (« les bits ACT ne mesurent pas le gain analogique reel »).')
fail_block('CMP-07', 'Tampon OPA810 U12 mort (sortie figee au biais) : plus aucun declenchement RF',
           'Un seul OPA810 par voie alimente les deux comparateurs de fenetre. Une panne de ce circuit (ou RF_BUF force au biais) supprime la detection de surtension de J1 sans qu\'aucun controle materiel ne la voie ; le test a 2x la limite ne declenche pas. Les seuils DAC peuvent etre relus par le MCP3208 mais pas la chaine analogique. Equivalent attendu pour J2 (U32), non simule separement.')
fail_block('RAIL-V6V5_OV_slow', 'Surtension du rail 6,5 V non surveillee', 'Aucun superviseur ne regarde la sortie du TSR. Le 12 V est surveille (9,9-14,3 V) mais pas le 6,5 V ; une derive haute du convertisseur n\'est arretee que si elle fait sortir le 5 V de sa fenetre (le LDO 5 V la masque tant que la tension d\'entree est superieure).')
fail_block('RAIL-V3V3_OV_slow', 'Surtension du rail 3,3 V non surveillee', 'U44 ne surveille que la sous-tension du 3,3 V. A 4,5 V toute la logique reste alimentee, ARMED suit le rail (4,47 V) et la carte reste armee, GATE haut. Les comparateurs TLV3502 (max 5,5 V) et les superviseurs sont alors proches de leurs limites.')
fail_block('RAIL-REF_OV_slow', 'Surtension de la reference 2,5 V non surveillee', 'U45 ne surveille que la sous-tension. A 3,0 V (+20 %) la carte reste armee ; voir REFOV-250/275/300 pour le deplacement des seuils effectifs (le biais et les ponts de seuil suivent la reference, pas la sortie du DAC).')
fail_block('RAIL-V5_UV_dip10us', 'Creux de 5 V a 3 V pendant 10 us non detecte', 'Plus court que les ~19-20 us de filtrage de TPS3702/TPS3808 : aucun declenchement ; l\'entree SSR passe sous 3,5 V pendant le creux (voir mesure) mais l\'etat verrouille et GATE ne changent pas. A valider sur banc : un 5 V qui s\'effondre brievement perturbe OPA810, TMUX et AHCT08 sans etre vu par la chaine de supervision.')
A('')
others = [r for r in fails if r['id'] not in ('RNG-05', 'RNG-06', 'RNG-08', 'RNG-09', 'CMP-07', 'RAIL-V6V5_OV_slow', 'RAIL-V3V3_OV_slow', 'RAIL-REF_OV_slow', 'RAIL-V5_UV_dip10us')]
if others:
    A('### Autres echecs ou scenarios non executes\n')
    for r in others:
        A(f'* **{r["id"]} ({r["status"]})** - {r["title"]} - `{r["deck"]}` - {key(r)}')
    A('')

A('## 5. Observations et anomalies (scenarios PASS ou INFO)\n')
A('* **Les verrous de gamme sont effaces par PWR5_OK bas** (HC74 /CLR = PWR5_OK). Apres un arret d\'urgence voie 1 ou un STOP_N, le firmware doit re-emettre un front montant de CONFIG_VALID apres le retour de PWR5_OK (~190 ms apres le relachement) : sinon GAIN_J1_OK/J2_OK restent bas et SW2 ne peut plus armer (observe lors de la mise au point d\'EST-01, qui re-arme apres un nouveau CONFIG_VALID). Meme chose si CONFIG_VALID monte avant PWR5_OK (premiers ~190 ms apres la mise sous tension) : les gammes ne sont pas memorisees et l\'armement est refuse. Comportement sur (securitaire) mais a inscrire dans la procedure firmware.')
A('* **Appuyer sur SW2 quand la carte est deja armee et Out=1 la desarme** : le front HW_ACK charge D = non(HW_BUSY) = 0. Le test SW2-01 maintient SW2 depuis avant l\'armement, donc il ne l\'exerce pas ; cet effet resulte directement du schema (U47/U53/U58) et est conservatif.')
A('* **Fenetre de presence RF** : RF_PRESENT (LTC6993-2, 10 us) est continu pour des salves au-dela de la fenetre ±29 mV (environ 1,2 mW en gamme sensible, 0,12 W en gamme haute) a 200 kHz, 517 kHz et 2 MHz, retombe 8,3 a 9,7 us apres la derniere crete, et reste muet 2x en dessous. RF_PRESENT ne depend que de J1 (U14 sur RF_CMP). Dans le modele constructeur, le LTC6993 ignore les declenchements pendant ~5,5 ms apres la mise sous tension et, tant que le biais RF n\'est pas stabilise (constante de temps de VBIAS_RF ~30 ms dans la simulation : 100 ms pour atteindre 1,25 V), RF_EVENTS est haut sans front : RF_PRESENT reste bas pendant cette periode. Sans consequence apres 190 ms ; a observer sur banc.')
A('* **Arret d\'urgence voie 2** : la coupure de la ligne TOMCO_SHUTDOWN_N suit l\'ouverture du contact en moins d\'une microseconde (contact ideal, topologie J13/J19/U4) sans aucune aide electronique ; elle se refait toute seule a la refermeture alors que la carte reste armee (aucun verrou sur cette voie).  Les contacts statiques U4/U5 sont modelises avec 3,5 V de seuil et 1 ms de delai (hypotheses) : SHUTDOWN_N tombe 1 ms apres ARMED dans les scenarios de declenchement.')
A('* **Arret d\'urgence voie 1** : boucle ouverte -> STOP_N bas apres ~0,81 ms (constante R163 10 kohm x C163 100 nF), ARMED/GATE bas dans la meme microseconde, PWR5_OK bas, retour de PWR5_OK ~190 ms apres la refermeture, aucun re-armement tant que SW2 n\'est pas presse.')
A('* **Derives lentes** : declenchement a 9,74 V (12 V bas), 14,32 V (12 V haut), 4,734 V et 5,17 V (5 V), 2,972 V (3,3 V), 2,377 V (reference) ; le 6,5 V declenche a 5,1 V par l\'intermediaire du 5 V. Ce sont les seuils des macros (valeurs nominales de fiche, sans tolerance).')
A('* **Chute de tension 3,3 V** a 0 V pendant 100 us : ARMED passe bas en moins d\'une microseconde parce que les macros logiques coupent leur sortie sous 1,6 V ; le verrou reel pourrait conserver son etat plus longtemps (non qualifie).')
A('* Un glitch de 15 ns / 1,6 V sur ARMED a la mise sous tension (instant ou les macros s\'activent a 1,6 V) est un artefact de modele, rapporte dans PWR-01 ; il fait apparaitre brievement 3,2 V sur l\'entree du SSR (< seuil 3,5 V).')
A('* Detecteurs ADL5511 figes bas/haut (DET-01/02) : aucune reaction materielle ; la protection de puissance moyenne est entierement logicielle (`documentation/architecture_stm32_average_20261030.md`).')
A('* Fenetre watchdog : defaut detecte 11,0 ms apres le dernier bon front (fautes de blocage), 1,2 ms apres un front trop rapide (periode 1,2 ms) ; periodes valides 2,4 ms et 9,3 ms sans declenchement ; 14 ms declenche. La zone 1,48-2,22 ms est incertaine dans la fiche (WDG-07 : information).')
A('')

A('## 6. Seuils et latences mesures\n')
A('### 6.1 Seuil reel de declenchement (dichotomie sur la puissance de ligne, salves de 10 us)\n')
A('| Port | Gamme | f | Nominal (W) | Declenche (W) | Pas de declenchement (W) | Ecart (dB) |\n|---|---|---|---|---|---|---|')
for r in thr:
    m = r['measured']
    A(f"| J{m['port']} | {m['range']} | {m['f_Hz']/1e3:g} kHz | {m['nominal_W']} | {m['trip_W']:.4g} | {m['no_trip_W']:.4g} | {m['dB_vs_nominal']:+.2f} |")
A('\nLe « sans declenchement » est la derniere puissance non declenchante de la dichotomie (rapport 1,02 avec la puissance declenchante) : c\'est le cas « juste sous la limite » ; le cas « 0,7 x limite nominale » est dans LAT-lat_below_*.\n')
A('### 6.2 Latences de declenchement (salve a 2x la limite, phase 0, entrees J1 puis J2)\n')
A('| Scenario | Debut -> franchissement comparateur (ns) | -> OV_TRIP (ns) | -> ARMED bas (ns) | -> SSR entree off (ns) | -> GATE bas (ns) | Chaine comparateur -> GATE (ns) |\n|---|---|---|---|---|---|---|')
for r in lat:
    m = r['measured']; fb = m['from_burst_start_ns']; ch = m['chain_from_cmp_cross_ns']
    A(f"| {r['id'][4:]} | {us(fb['cmp_cross'])} | {us(fb['OV_TRIP'])} | {us(fb['ARMED_low'])} | {us(fb['SSR_input_off'])} | {us(fb['GATE_low'])} | {us(ch['GATE_low'])} |")
A('')

A('## 7. Limites des modeles (a lire avant de conclure)\n')
A('* **ADL5511** : aucun modele SPICE ; macro comportementale (racine du carre filtre, pente 2 V/V, decalage 23 mV). Seule la fiche constructeur (>100 MHz) existe ; le comportement de 0,2 a 2 MHz est une hypothese. Cette macro n\'est pas dans le chemin de declenchement.')
A('* **Macros fonctionnelles** (HC/LVC/AHCT, TPS3808/3702/3700/3430, 74HC74, SSR Finder, TSR, regulateurs, DAC80504, MCP3208 reduit a ses capacites d\'entree) : retards nominaux choisis (4 ns LVC, 12-15 ns HC, 5 ns AHCT), seuils normalises ; **ce ne sont pas des temps constructeur** et ils ne couvrent ni metastabilite, ni largeur d\'impulsion minimale, ni comportement en alimentation partielle (sortie coupee sous 1,6 V). Le coeur TLV3501 remplace le TLV3502 (meme classe de retard 4,5 ns, hysteresis 6 mV) sans effet de verrouillage des entrees.')
A('* **Amplificateur Tomco et transducteur** : delai d\'extinction (500 ns typ. d\'apres la fiche, impedance d\'entree GATE inconnue -> modele 100 kohm // 50 pF) et energie residuelle du transducteur ne sont pas inclus : la latence mesuree s\'arrete a la broche GATE de la carte et a l\'entree du SSR.')
A('* **Coupleur** modelise par une source de Thevenin 50 ohm ; pas de directivite, pas de desadaptation du transducteur.')
A('* **Pas de tolerances ni de temperature** : tous les composants sont nominaux (R, C, offsets, derive de la reference). Les marges de seuil reels sont donc plus larges que celles mesurees ici (le TLV3502 seul annonce ±6,5 mV d\'offset).')
A('* **Convergence** : demarrage en `uic`, pas maximal 200 us hors salves RF, pas force par un fichier PWL de 64 points/periode pendant les salves ; la precision en temps des fronts est de quelques ns.')
A('')

A('## 8. Ce que le banc doit encore confirmer\n')
A('* Delais reels de bout en bout RF -> GATE du Tomco -> sortie RF (oscilloscope + coupleur), avec le delai de coupure du Tomco et l\'impedance reelle de son entree GATE.')
A('* Seuils reels en watts a 200 kHz, 517 kHz et 2 MHz (tolerances, offset TLV3502, droite de la reference), gain reel de chaque gamme (ACT ne le mesure pas), effet de la desadaptation du transducteur sur J1/J2.')
A('* Comportement de l\'ADL5511 de 0,2 a 2 MHz (linearite, impedance d\'entree, plancher) et du LTC6993-2 au demarrage.')
A('* Largeurs minimales : impulsion de 2 ns sur le LVC32 puis etirement D3/C165/R164 + seuils reels du HC14 (STR-* ne valide l\'etirement que pour un front propre sur OV_TRIP) ; creux d\'alimentation de 10-20 us.')
A('* Reponse reelle de U81/R163/C163 (boucle ouverte ~0,8 ms) et des contacts statiques U4/U5 (seuil de fermeture, delais, defaillance en court-circuit).')
A('* Entree des comparateurs TLV3502 en surcharge (OVL-*) : le modele n\'a pas de pince ; les valeurs de courant sont des estimations.')
A('')

A('## 9. Scenarios non executes ou reduits\n')
nr = [r for r in recs if r['status'] == 'NOT RUN']
if nr:
    for r in nr:
        A(f'* {r["id"]} : non execute ({r["measured"].get("error")})')
else:
    A('* Aucun scenario prevu n\'a ete abandonne : tous ont ete executes (zero « NOT RUN » dans `results.json`).')
A('* Pas de simulation de plusieurs defauts simultanes, sauf CMP-06 (double panne), ni de tolerances (Monte Carlo) ni de temperature.')
A('* La derive lente de chaque rail est limitee a 100 ms (plus lente que les constantes de temps du circuit mais bien plus rapide que la realite) ; creux et surtensions breves de 10 us a 1 ms.')
A('* Scenarios RF jusqu\'a 50 us seulement ; l\'enveloppe plus longue (ms) n\'ajoute rien a la chaine rapide (declenchement verrouille).')
A('* Les bascules de gamme pendant un tir (RNG-01..04) sont simulees par des changements de REQ, pas par des rebonds du TMUX1136.')
A('')

A('## 10. Reproduction\n')
A('```\npy hardware/tools/build_full_card_spice_20261103.py      # board.inc + functional_20261103.lib + TLV3501 adapte\npy hardware/tools/run_chain_scenarios_20261103.py pwr\npy hardware/tools/run_chain_scenarios2_20261103.py lat thr rng est wdg cfg det cmp str ltc sw2 misc rail extra\npy hardware/tools/check_tlv_adaptation_20261103.py\npy hardware/tools/build_report_20261103.py\n```\nLes decks `.net` des scenarios restent dans `hardware/simulation/ltspice/chain_20261103/decks/` (les `.raw` sont supprimes apres analyse, sauf cas isoles ; relancer le scenario les regenere).')
