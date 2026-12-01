p='hardware/simulation/ltspice/carte_integrale_20261130/models/functional_20261103.lib'
t=open(p,encoding='ascii').read()
old=""".subckt SIM_AMP IP IM VP VN OUT params: AO=100k RO=50
BST out0 VN V=limit(AO*V(IP,IM),0,max(V(VP,VN)-.005,0))
ROUT out0 OUT {RO}"""
new=""".subckt SIM_AMP IP IM VP VN OUT params: AO=1k RO=50 FP=70k
* gain 60 dB with a dominant pole at 70 kHz (gain-bandwidth 70 MHz of the OPA810): no infinite-bandwidth algebraic loop
BST s0 VN V=limit(AO*V(IP,IM),0,max(V(VP,VN)-.005,0))
RPOLE s0 s1 1k
CPOLE s1 VN {1/(2*pi*FP*1k)}
ROUT s1 OUT {RO}"""
assert old in t
open(p,'w',encoding='ascii').write(t.replace(old,new))
print('patched')
