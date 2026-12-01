"""Pin-compatible correction. Preserve a recoverable snapshot before changing hardware."""
from pathlib import Path
import copy, json, hashlib, shutil, re
import kicad_edit as k

ROOT=Path(__file__).resolve().parents[2]
BOARD=ROOT/'hardware/board_safety'
OUT=ROOT/'output/hardware_fix_20261113'
BACK=OUT/'before'
CHANGES={'U95':'74LVC1G86','U96':'74LVC1G86','R176':'10k','R180':'10k','R188':'10k'}

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    if BACK.exists():
        raise SystemExit('Snapshot already exists; refusing to overwrite the original evidence.')
    BACK.mkdir()
    files=list(BOARD.glob('*.kicad_sch'))+list(BOARD.glob('*.kicad_sym'))+[BOARD/'board_safety.kicad_pcb']
    for p in files:shutil.copy2(p,BACK/p.name)
    manifest={'changes':CHANGES,'before_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
              'sources':['https://www.ti.com/lit/ds/symlink/sn74lvc1g86.pdf','https://www.ti.com/lit/ds/symlink/sn74lvc1g32.pdf'],
              'reason':'XOR(feedback_N, expected_ON) checks equality in both states; stronger passive gate discharge.',
              'not_covered':['dummy gate feedback absent','drain-source short detection','unqualified physical current budget','RF restart delay not yet implemented']}
    p=BOARD/'coupure_transducteur.kicad_sch';root=k.parse(p.read_text(encoding='utf8'))
    libs=k.get(root,'lib_symbols');new=k.loadlib('74xGxx:74LVC1G86')
    old=next(s for s in k.kids(libs,'symbol') if s[1]=='74xGxx:74LVC1G32')
    def pins(s):return {str(k.get(p,'number')[1]):k.get(p,'at') for sub in k.kids(s,'symbol') for p in k.kids(sub,'pin')}
    assert pins(old)==pins(new),'Symbol pin positions must be identical; no wire moves allowed'
    if not any(s[1]==new[1] for s in k.kids(libs,'symbol')):libs.append(new)
    found=set()
    for s in k.kids(root,'symbol'):
        ref=str(k.prop(s,'Reference')[2])
        if ref not in CHANGES:continue
        expected='74LVC1G32' if ref.startswith('U') else '100k'
        assert str(k.prop(s,'Value')[2])==expected,(ref,'unexpected baseline')
        k.prop(s,'Value')[2]=k.Q(CHANGES[ref]);found.add(ref)
        if ref.startswith('U'):
            k.get(s,'lib_id')[1]=k.Q('74xGxx:74LVC1G86')
            k.prop(s,'Role')[2]=k.Q('Controle '+('serie' if ref=='U95' else 'derivation')+' (XOR)')
            for field,value in [('Datasheet',manifest['sources'][0]),('Description','Single XOR gate; verifies gate feedback against command in both states')]:
                try:k.prop(s,field)[2]=k.Q(value)
                except StopIteration:pass
    assert found==set(CHANGES)
    p.write_text(k.out(root)+'\n',encoding='utf8')
    # Replace values inside existing footprint blocks only. No PCB geometry is serialized.
    pcb=BOARD/'board_safety.kicad_pcb';text=pcb.read_text(encoding='utf8')
    starts=[m.start() for m in re.finditer(r'(?m)^\t\(footprint ',text)]+[len(text)]
    edits=[]
    for a,b in zip(starts,starts[1:]):
        block=text[a:b]
        for ref,value in CHANGES.items():
            if not re.search(r'\(property "Reference" "'+ref+r'"',block):continue
            baseline='74LVC1G32' if ref.startswith('U') else '100k'
            updated,n=re.subn(r'(\(property "Value" )"'+baseline+r'"',lambda m:m[1]+'"'+value+'"',block,count=1)
            assert n==1,(ref,'PCB value missing')
            if ref.startswith('U'):
                updated=re.sub(r'(\(property "Datasheet" )"[^"]*"',lambda m:m[1]+'"'+manifest['sources'][0]+'"',updated,count=1)
                updated=updated.replace(' (OU)"',' (XOR)"')
            edits.append((a,b,updated));break
    assert len(edits)==len(CHANGES)
    for a,b,block in reversed(edits):text=text[:a]+block+text[b:]
    pcb.write_text(text,encoding='utf8',newline='\n')
    manifest['after_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    (OUT/'change_manifest.json').write_text(json.dumps(manifest,indent=2))
    print('Applied',CHANGES,'with snapshot',BACK)

if __name__=='__main__':main()
