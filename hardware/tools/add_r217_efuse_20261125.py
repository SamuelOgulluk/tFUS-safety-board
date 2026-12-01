"""R167 -> 2.05 k (limit of the 6.5 V eFuse U83 under 0.5 A) + DNP parallel footprint R217 (6.19 k restores the former limit).
Adds only new items to the schematic (symbol, ground symbol, wire, junction) and one new footprint to the PCB, unrouted.
Run from the project root."""
import re, uuid

SCH = 'hardware/board_safety/board_safety.kicad_sch'
PCB = 'hardware/board_safety/board_safety.kicad_pcb'
DX = 7.62            # schematic offset of R217 from R167 (3 grid steps)
NEWREF = 'R217'
PWRREF = '#PWR980020'


def nu():
    return str(uuid.uuid4())


# ------------------------------------------------------------------ schematic
t = open(SCH, encoding='utf8').read()
assert '"R217"' not in t and PWRREF not in t
i = t.index('(property "Reference" "R167"')
a = t.rfind('\n\t(symbol\n', 0, i) + 1
b = t.index('\n\t(symbol\n', i) + 1 if '\n\t(symbol\n' in t[i:] else None
blk = t[a:b]
assert blk.count('(lib_id "Device:R")') == 1 and '(at 346.71 76.2 0)' in blk and '"1.54k"' in blk
# 1) R167 value (the only change to an existing item)
t = t[:a] + blk.replace('(property "Value" "1.54k"', '(property "Value" "2.05k"') + t[b:]
# 2) new symbol R217 = copy of R167 shifted
nb = blk
nb = nb.replace('346.71', '%.2f' % (346.71 + DX)).replace('349.25', '%.2f' % (349.25 + DX))
nb = nb.replace('"R167"', '"%s"' % NEWREF).replace('(property "Value" "1.54k"', '(property "Value" "6.19k"')
nb = nb.replace('(dnp no)', '(dnp yes)').replace('(property "Tolerance" "0.1%"', '(property "Tolerance" "1%"')
nb = re.sub(r'\(uuid "[0-9a-f-]{36}"\)', lambda m: '(uuid "%s")' % nu(), nb)
sym_uuid = re.search(r'\(dnp yes\)\s*\(uuid "([0-9a-f-]{36})"\)', nb).group(1)
# 3) new ground symbol under R217 pin 2 (copy of the one under R167)
g_i = t.index('(at 346.71 80.01 0)')
g_a = t.rfind('\n\t(symbol\n', 0, g_i) + 1
g_b = t.index('\n\t)\n', g_i) + 4
gblk = t[g_a:g_b]
assert '(lib_id "power:GND")' in gblk
ng = gblk.replace('346.71', '%.2f' % (346.71 + DX))
ng = re.sub(r'"#PWR\d+"', '"%s"' % PWRREF, ng)
ng = re.sub(r'\(uuid "[0-9a-f-]{36}"\)', lambda m: '(uuid "%s")' % nu(), ng)
# 4) wire + junction (new items; the existing wires are not touched)
wire = '\t(wire\n\t\t(pts\n\t\t\t(xy %.2f 72.39) (xy 346.71 72.39)\n\t\t)\n\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(uuid "%s")\n\t)\n' % (346.71 + DX, nu())
junc = '\t(junction\n\t\t(at 346.71 72.39)\n\t\t(diameter 0)\n\t\t(color 0 0 0 0)\n\t\t(uuid "%s")\n\t)\n' % nu()
k = t.index('\t(sheet_instances')
t = t[:k] + nb + ng + wire + junc + t[k:]
open(SCH, 'w', encoding='utf8').write(t)

# ------------------------------------------------------------------ PCB
p = open(PCB, encoding='utf8').read()
assert '(property "Reference" "%s"' % NEWREF not in p
i = p.index('(property "Reference" "R167"')
a = p.rfind('\n\t(footprint ', 0, i) + 1
nxt = p.find('\n\t(footprint ', i)
b = nxt + 1 if nxt > 0 else None
fp = p[a:b] if b else p[a:]
if not b:
    raise SystemExit('R167 is the last footprint: cannot find the end of its block')
assert '(at 140.475 105.595 90)' in fp
f2 = fp.replace('(at 140.475 105.595 90)', '(at 142.975 105.595 90)', 1)
f2 = f2.replace('(property "Reference" "R167"', '(property "Reference" "%s"' % NEWREF).replace('(property "Value" "1.54k"', '(property "Value" "6.19k"')
f2 = f2.replace('(property "Tolerance" "0.1%"', '(property "Tolerance" "1%"')
f2 = re.sub(r'\(path "/[0-9a-f-]{36}"\)', '(path "/%s")' % sym_uuid, f2)
f2 = f2.replace('(attr smd)', '(attr smd dnp)')
f2 = re.sub(r'\(uuid "[0-9a-f-]{36}"\)', lambda m: '(uuid "%s")' % nu(), f2)
p = p[:b] + f2 + p[b:]
open(PCB, 'w', encoding='utf8').write(p)
print('R167 -> 2.05k ; added', NEWREF, 'schematic uuid', sym_uuid)
