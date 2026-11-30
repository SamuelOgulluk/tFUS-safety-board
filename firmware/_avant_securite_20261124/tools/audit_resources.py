from pathlib import Path
import json,struct,hashlib
R=Path('firmware/stm32f401');reports=[]
for variant in ['production','bench','production_uart1']:
 B=R/'build'/variant;p=B/'circuit_safety.elf';b=p.read_bytes();assert b[:4]==b'\x7fELF' and b[4]==1 and b[5]==1
 entry=struct.unpack_from('<I',b,24)[0];shoff=struct.unpack_from('<I',b,32)[0];shents,shnum,shstr=struct.unpack_from('<HHH',b,46)
 secs=[struct.unpack_from('<10I',b,shoff+i*shents) for i in range(shnum)];ss=secs[shstr];names=b[ss[4]:ss[4]+ss[5]]
 def name(n):return names[n:names.index(0,n)].decode()
 sections=[dict(name=name(s[0]),type=s[1],flags=s[2],addr=s[3],offset=s[4],size=s[5]) for s in secs]
 ram=sum(s['size'] for s in sections if s['flags']&2 and 0x20000000<=s['addr']<0x20018000)
 binary=(B/'circuit_safety.bin').read_bytes();sp,reset=struct.unpack('<II',binary[:8]);assert sp==0x20018000 and reset==entry and entry&1 and ram+8192<=98304
 syms={}
 for s in secs:
  if s[1]!=2:continue
  strings=secs[s[6]];table=b[strings[4]:strings[4]+strings[5]]
  for off in range(s[4],s[4]+s[5],s[9]):
   n,v,size,info,other,idx=struct.unpack_from('<IIIBBH',b,off)
   if n:syms[table[n:table.index(0,n)].decode()]=v
 for index,handler in [(2,'NMI_Handler'),(3,'HardFault_Handler'),(4,'MemManage_Handler'),(5,'BusFault_Handler'),(6,'UsageFault_Handler')]:
  vec=struct.unpack_from('<I',binary,index*4)[0];assert vec==syms[handler] and vec!=syms.get('Default_Handler')
 for irq,handler in [(8,'EXTI2_IRQHandler'),(9,'EXTI3_IRQHandler'),(18,'ADC_IRQHandler'),(30,'TIM4_IRQHandler'),(50,'TIM5_IRQHandler'),(56,'DMA2_Stream0_IRQHandler'),(37,'USART1_IRQHandler'),(38,'USART2_IRQHandler')]:
  vec=struct.unpack_from('<I',binary,(16+irq)*4)[0];assert vec==syms[handler] and vec!=syms.get('Default_Handler'),(variant,irq,handler)
 report=dict(variant=variant,flash_bytes=len(binary),ram_static_bytes=ram,ram_remaining_after_8kb_stack=98304-ram-8192,entry=hex(entry),initial_stack=hex(sp),all_required_vectors_connected=True,sha256=hashlib.sha256(binary).hexdigest(),sections=sections)
 (B/'resource_audit.json').write_text(json.dumps(report,indent=2));reports.append({k:v for k,v in report.items() if k!='sections'})
print(json.dumps(reports,indent=2));(R/'build/resource_summary.json').write_text(json.dumps(reports,indent=2))
