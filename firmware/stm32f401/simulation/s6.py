"""Verifie, sur le binaire emule, que les nouvelles protections se declenchent."""
from scen import *

# 1. garde de pile ecrasee
r = Run(); s = r.s
r.go(60)
s.uc.mem_write(s.sym['_ebss'], struct.pack('<I', 0))
r.go(30)
print('garde de pile ecrasee      ->', r.faultlog[-1][1:])

# 2. demarrage apres un reset du watchdog
r = Run(); s = r.s
s.regs[0x40023874] = 1 << 29          # RCC->CSR : IWDGRSTF
r.go(60)
print('demarrage apres reset IWDG ->', r.faultlog[-1][1:])

# 3. donnees critiques alterees apres une configuration
r = Run(bench=True); s = r.s
r.go(40); r.cmd('SESSION'); r.wait_ack('SESSION'); r.go(10, hb_ms=50); r.poke_ready(); r.go(30, hb_ms=50)
r.cmd('CONFIG', CONFIG_PAYLOAD); r.wait_ack('CONFIG'); r.go(160, hb_ms=50)
o = s.offsets(); b = s.sym['core']
off = b + o['cfg'] + 8             # cfg.duration_us
s.uc.mem_write(off, struct.pack('<I', 123456))
r.go(30, hb_ms=50)
print('donnees critiques alterees ->', r.faultlog[-1][1:])
