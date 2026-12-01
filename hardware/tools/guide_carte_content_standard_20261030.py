from guide_carte_content_20261030 import GROUPS as OLD
import copy
GROUPS=copy.deepcopy(OLD)
for g in GROUPS:
 if g['code']=='P02':
  g['formula']='Vsortie ≈ 1,24 × (1 + 30,9k / 10,2k) = 4,99647 V nominal'
  g['details'][0]='U7 TPS7A2601 abaisse le +12V. C12/C13 assurent le découplage. R138 = 30,9 kΩ et R139 = 10,2 kΩ, valeurs E96 à 0,1 %, forment son retour de régulation. Leur rapport maintient la sortie nominale près de 5 V.'
 if g['code']=='S02':
  g['details'][0]='U63 TPS3702 et son pont R146 = 499 Ω / R147 = 1 kΩ définissent une limite basse nominale proche de 4,848 V. C134 découple le circuit. La résistance non normalisée de 493 Ω est remplacée par 499 Ω en conservant 0,1 %.'
  g['formula']='Seuil nominal = 3,234 × (1 + 499/1000) = 4,84777 V'
 if g['code']=='S03':g['formula']='Fenêtre nominale +5V ≈ 4,848 à 5,170 V'
 if g['code']=='S06':
  g['details'][0]='U65 TPS3700 reçoit les deux ponts qui surveillent le +12V. R152 vaut maintenant 348 kΩ, valeur E96 à 0,1 %, au lieu de 352 kΩ. C136 est son découplage local.'
  g['formula']='Limites nominales ≈ 9,88 et 14,32 V'
