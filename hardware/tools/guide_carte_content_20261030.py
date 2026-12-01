from guide_carte_content import GROUPS as OLD
import copy
GROUPS=[]
for old in OLD:
 if old['code']=='P04' or (old['sheet']==1 and old['code'] not in ['M01A','M02A','M09','M10']):continue
 g=copy.deepcopy(old)
 if g['code']=='M01A':
  g['signals']='RF_J1 → U8 → VRMS_J1_RAW → pont Analog1 → acquisition / STM32'
  g['details'][1]='La sortie RMS représente une amplitude. Le futur STM32 devra appliquer la calibration, calculer une grandeur proportionnelle au carré de cette amplitude et en faire les moyennes temporelles. Aucun filtre matériel de puissance moyenne ne reste sur la carte.'
 if g['code']=='M10':
  g['role']='Adapter le niveau logique d’activation des deux détecteurs RMS.'
  g['details']=[t.replace('trois','deux') for t in g['details']]
 if g['code']=='S09':
  g['title']='Défaut RF et portes inutilisées'
  g['role']='Transmettre directement le défaut instantané RF vers la décision d’armement.'
  g['details']=['U53A inverse maintenant OV_TRIP directement pour former OV_OK. Les anciennes fautes de moyenne et de rail négatif ont disparu.','U47C/D sont les deux portes devenues inutilisées du même boîtier que U47A/B. Leurs entrées sont fixées à GND et leurs sorties sont non connectées ; elles n’ajoutent plus de conditions de sécurité.']
  g['signals']='OV_OK = NON OV_TRIP'
 if g['code']=='S12':
  g['role']='Exiger une configuration validée et le repos des commandes du DAC RF.'
  g['details']=['U75A réalise le ET de CONFIG_VALID, DAC_CS_N et DAC_LDAC_N. La quatrième entrée, anciennement dédiée au DAC de moyenne supprimé, est reliée au +3,3 V. R27 garde CONFIG_VALID bas par défaut.','Une écriture des seuils RF ou une dévalidation logicielle efface l’armement. Un nouvel appui physique au repos est nécessaire ensuite.']
  g['signals']='CONFIG_OK = CONFIG_VALID ET DAC_CS_N ET DAC_LDAC_N'
 if g['code']=='S13':
  g['role']='Effacer le verrou si l’une des six conditions matérielles et de configuration disparaît.'
  g['details']=['U74 reste une porte NAND à huit entrées. Les deux entrées libérées par les comparateurs de moyenne sont reliées au +3,3 V. U53F inverse sa sortie pour former CLEAR_N.','Les six conditions restantes sont PWR5_OK, HW_SUPPLY_OK, WD_OK, HW_CAL_OK, OV_OK et CONFIG_OK. CLEAR_N bas efface U58 sans attendre le STM32.']
  g['signals']='CLEAR_N = PWR5_OK ET HW_SUPPLY_OK ET WD_OK ET HW_CAL_OK ET OV_OK ET CONFIG_OK'
 if g['code']=='M09':g['note']='La mesure de puissance moyenne est désormais du ressort du futur firmware STM32, à partir des mesures RMS calibrées.'
 if g['code']=='F12':
  g['role']='Donner accès au retour de défaut RF J2.'
  g['details']=['J16/5 expose OV2_TRIP_MON. La broche J16/1, qui commandait les DAC de moyenne supprimés, est maintenant non connectée. J16/3 et J16/4 restent non connectées.','Ce connecteur est un accès auxiliaire ; il n’ajoute pas de protection.']
  g['signals']='J16/5 : OV2_TRIP_MON ; J16/1 : non connecté'
 GROUPS.append(g)
