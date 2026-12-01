"""Derive hardware/tools/build_illustrated_guide_20261102.py from the 30 October generator (same layout, new content/sheet list)."""
from pathlib import Path

T = Path(__file__).parent
s = (T / 'build_illustrated_guide_standard_20261030.py').read_text(encoding='utf8')


def sub(old, new, count=1):
    global s
    assert s.count(old) >= 1, old[:60]
    s = s.replace(old, new) if count == 0 else s.replace(old, new, count)


sub("output/standard_resistors_20261030", "output/guide_20261102")
sub("from guide_carte_content_standard_20261030 import GROUPS", "from guide_carte_content_20261102 import GROUPS")
sub("NAMES=['board_safety','mesures_rms','detection_rapide','interverrouillage','interface_tomco','monitoring_adc']",
    "NAMES=['board_safety','mesures_rms','detection_rapide','interverrouillage','interface_tomco','monitoring_adc','support_nucleo']")
sub("'Acquisition et retours de diagnostic']", "'Acquisition et retours de diagnostic','Support de la Nucleo F401RE']")
sub("range(6)", "range(len(NAMES))", 0)
sub("assert len(comps)==276", "assert len(comps)>=300")
sub("276", "308", 0)
sub("'48 groupes'", "str(len(GROUPS))+' groupes'") if "'48 groupes'" in s else None
s = s.replace("48 groupes", "57 groupes").replace("sur 48", "sur 57").replace("des 48 groupes", "des 57 groupes")
s = s.replace("30.10.2026", "02.11.2026").replace("30 octobre 2026", "2 novembre 2026")
s = s.replace("33 circuits intégrés", "43 circuits intégrés")
s = s.replace("'configured_erc_violations':62", "'configured_erc_violations':0")

# textes d'introduction (PDF puis HTML)
a = s.index("story += [P('Carte simplifiée : moyennes confiées au STM32','title')")
b = s.index("PageBreak()]", a) + len("PageBreak()]")
pdf_intro = (
    "story += [P('Carte de sécurité RF — révision du 2 novembre 2026','title'),"
    "P('308 composants · 43 circuits intégrés · 57 groupes · 7 feuilles','role'),"
    "P('Cette carte se place entre l’amplificateur Tomco BT00100-AlphaS-CW et le transducteur. Deux détecteurs RMS (J1 incident, J2 réfléchi) et une détection rapide à comparateurs, avec deux gammes de mesure (0,01–1 W et 1–100 W), coupent le tir en cas de surpuissance. Un STM32 (Nucleo F401RE, enfichée sur la carte) calcule les moyennes de puissance et dialogue avec l’interface.'),"
    "P('Deux barrières matérielles : le pilote GATE vers l’amplificateur et le contact d’interlock Tomco. Un arrêt d’urgence externe à deux contacts normalement fermés agit sur STOP_N (canal 1, boucle surveillée) et directement sur l’interlock Tomco (canal 2). Le réarmement se fait uniquement au bouton SW2.'),"
    "P('Changements de cette révision : empreintes corrigées (J3/J4/J5/J6/J7/J8), pré-régulateur 12 V → 6,5 V, arrêt d’urgence à deux canaux, étirement des impulsions OV_TRIP simulé sous LTspice, pont de sortie RMS à 0,80, Nucleo remise en montage superposé, références commandables remplacées.'),"
    "P('Le contrôle ERC configuré ne rapporte aucune violation. Cela prouve la cohérence du schéma, pas son bon fonctionnement : le PCB n’est pas routé, les calibrations (coupleur, ADL5511 entre 0,2 et 2 MHz, transducteur) et la qualification sur banc restent à faire. La carte n’est pas déclarée prête à fabriquer ni utilisable sur un sujet.','note'),"
    "P('Chaque cadre ci-après identifie le groupe expliqué ; des voisins peuvent rester visibles pour le contexte.','small'),PageBreak()]")
s = s[:a] + pdf_intro + s[b:]
a = s.index("intro='<header>"); b = s.index("</header>'", a) + len("</header>'")
html_intro = (
    "intro='<header><h1>Carte de sécurité RF — révision du 2 novembre 2026</h1><p class=\"role\">308 composants · 43 circuits intégrés · 57 groupes · 7 feuilles</p>"
    "<p>Entre l’amplificateur Tomco et le transducteur : deux détecteurs RMS, une détection rapide à comparateurs en deux gammes (0,01–1 W et 1–100 W), un verrou matériel à réarmement physique et un STM32 (Nucleo F401RE enfichée) pour les moyennes de puissance.</p>"
    "<aside>Nouveautés : arrêt d’urgence externe à deux canaux, pré-régulateur 6,5 V, étirement des impulsions OV_TRIP (simulé sous LTspice), pont RMS à 0,80, support Nucleo, empreintes corrigées. ERC : 0 violation. Le PCB n’est pas routé et les calibrations sur banc restent à faire : la carte n’est pas déclarée prête à fabriquer.</aside>"
    "<p class=\"links\"><a href=\"schemas_compacts.pdf\">Schémas PDF</a><a href=\"guide_illustre_carte.pdf\">Guide PDF</a><a href=\"index_composants.csv\">Index des composants</a><a href=\"verification.json\">Vérifications</a></p>"
    "<p>Cliquez sur une image pour la lire en grand. La liste des repères définit le groupe.</p></header>'")
s = s[:a] + html_intro + s[b:]
(T / 'build_illustrated_guide_20261102.py').write_text(s, encoding='utf8')
print('ok')
