"""Keep labels readable on the added J2 sheet without changing its nets."""
import kicad_edit as k
p=k.BASE/'protection_j2.kicad_sch'
r=k.parse(p.read_text(encoding='utf8'));s=k.Sch(r,'','protection_j2.kicad_sch')
u=s.syms['U36']
for pin in [5,6,7,8]:
    pos=s.pp(u,pin)
    for w in list(k.kids(r,'wire')):
        ends=[tuple(map(float,a[1:])) for a in k.kids(k.get(w,'pts'),'xy')]
        if pos not in ends:continue
        end=ends[1-ends.index(pos)]
        r.remove(w)
        for label in list(k.kids(r,'global_label')):
            if tuple(map(float,k.get(label,'at')[1:3]))==end:r.remove(label)
for pin,name,d in [(5,'DAC2_CS_N','left'),(6,'SPI2_SCK','left'),(7,'SPI2_MOSI','left'),(8,'GND','down')]:s.net(u,pin,name,d)
for symbol in k.kids(r,'symbol'):
    ref=str(k.prop(symbol,'Reference')[2]);a=k.get(symbol,'at');x,y=map(float,a[1:3])
    if ref.startswith(('R','C')) and float(a[3])==0:
        for key,dy in [('Reference',-1.27),('Value',1.27)]:
            prop=k.prop(symbol,key);k.get(prop,'at')[1:]=[k.num(x+3.81),k.num(y+dy),'0']
            effects=k.get(prop,'effects')
            effects[:]=[e for e in effects if not k.tag(e,'justify')];effects.append(['justify','left'])
    if ref.startswith('TP'):
        for key,dy in [('Reference',-6.35),('Value',-3.81)]:k.get(k.prop(symbol,key),'at')[2]=k.num(y+dy)
for t in k.kids(r,'text'):
    if str(t[1]).startswith(('J16 ->','1: PB2','3: PC4','4: PC5','5: PB1')):
        a=k.get(t,'at');a[2]=k.num(float(a[2])-7.62)
s.save()
