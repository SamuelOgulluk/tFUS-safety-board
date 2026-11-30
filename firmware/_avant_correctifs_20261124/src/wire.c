#include "wire.h"
#include "fw_memory.h"
uint32_t wire_u32(const uint8_t *p){return(uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);}
void wire_put32(uint8_t *p,uint32_t x){for(unsigned i=0;i<4;i++)p[i]=(uint8_t)(x>>(8*i));}
uint32_t wire_crc32(const uint8_t *p,size_t n){uint32_t c=0xffffffffu;for(size_t i=0;i<n;i++){c^=p[i];for(unsigned j=0;j<8;j++)c=(c>>1)^((0u-(c&1u))&0xedb88320u);}return~c;}
bool wire_new_sequence(uint32_t old,uint32_t next){uint32_t d=next-old;return d!=0u&&d<0x80000000u;}
void wire_init(wire_parser *p,wire_callback cb,void *u){memset(p,0,sizeof(*p));p->callback=cb;p->user=u;}
size_t wire_encode(uint8_t *p,size_t cap,uint8_t type,uint32_t seq,uint32_t session,const uint8_t *data,uint16_t n){
 if(n>WIRE_MAX_PAYLOAD||cap<(size_t)n+18u)return 0;p[0]=0xa5;p[1]=0x5a;p[2]=1;p[3]=type;p[4]=(uint8_t)n;p[5]=(uint8_t)(n>>8);wire_put32(p+6,seq);wire_put32(p+10,session);if(n)memcpy(p+14,data,n);wire_put32(p+14+n,wire_crc32(p+2,n+12u));return n+18u;
}
void wire_feed(wire_parser *p,uint8_t b,uint32_t now){
 if(p->used&&(now-p->last_byte_us)>50000u){p->used=0;p->expected=0;p->errors++;}
 p->last_byte_us=now;
 if(p->used==0){if(b==0xa5)p->data[p->used++]=b;return;}
 if(p->used==1){if(b==0x5a)p->data[p->used++]=b;else if(b!=0xa5)p->used=0;return;}
 if(p->used>=WIRE_MAX_FRAME){p->used=0;p->errors++;return;}
 p->data[p->used++]=b;
 if(p->used==6){uint16_t n=(uint16_t)(p->data[4]|((uint16_t)p->data[5]<<8));if(n>WIRE_MAX_PAYLOAD||p->data[2]!=1){p->used=0;p->errors++;return;}p->expected=(uint16_t)(18u+n);}
 if(p->expected&&p->used==p->expected){
  uint16_t n=(uint16_t)(p->expected-18u);bool good=wire_crc32(p->data+2,n+12u)==wire_u32(p->data+14+n);
  p->used=0;p->expected=0;
  if(good)p->callback(p->user,p->data[3],wire_u32(p->data+6),wire_u32(p->data+10),p->data+14,n);else p->errors++;
 }
}
