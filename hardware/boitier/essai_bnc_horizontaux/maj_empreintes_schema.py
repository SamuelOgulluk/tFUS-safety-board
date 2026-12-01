import re,glob,sys
OLD='Connector_Coaxial:BNC_Amphenol_031-5539_Vertical'; NEW='Connector_Coaxial:BNC_TEConnectivity_1478035_Horizontal'
refs=set(sys.argv[1:])
done=set()
for fn in glob.glob('*.kicad_sch'):
    s=open(fn,encoding='utf8',newline='').read(); changed=False
    for r in refs:
        m=re.search(r'\(property "Reference" "%s"'%r,s)
        if not m: continue
        # find enclosing symbol start
        i=s.rfind('(symbol',0,m.start())
        depth=0;j=i
        while True:
            c=s[j]
            if c=='(':depth+=1
            elif c==')':
                depth-=1
                if depth==0:break
            j+=1
        blk=s[i:j+1]
        if OLD not in blk: print(fn,r,'footprint deja change ou different'); continue
        s=s[:i]+blk.replace(OLD,NEW)+s[j+1:]; changed=True; done.add(r)
    if changed: open(fn,'w',encoding='utf8',newline='').write(s); print('maj',fn)
print('fait',sorted(done))
