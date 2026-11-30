#include "safety_core.h"
#include "wire.h"
#include "app.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static fw_core core;static fw_app app;static wire_parser parser;static uint32_t now_us;static uint8_t range_bits;static bool armed;
static void drive(void *u,bool out,bool config){(void)u;(void)out;if(!config)armed=false;}
static void ranges(void *u,uint8_t bits){(void)u;range_bits=bits;}
static void dac_start(void *u,const uint16_t x[4]){(void)u;(void)x;}
static fw_dac_status dac_step(void *u){(void)u;return FW_DAC_DONE;}
static bool send_frame(void *u,const uint8_t *p,unsigned n){(void)u;fputs("F ",stdout);for(unsigned i=0;i<n;i++)printf("%02x",p[i]);putchar('\n');return true;}
static uint32_t now(void *u){(void)u;return now_us;}
static void duration(void *u,uint32_t d){(void)u;(void)d;}
static bool clear_kill(void *u){(void)u;return true;}
static void step(unsigned ms){for(unsigned i=0;i<ms;i++){now_us+=1000;core.last_adc_us=now_us;
 uint32_t inputs=(range_bits&1?I_RANGE1:0)|(range_bits&2?I_RANGE2:0)|(armed?I_ARMED:0);fw_inputs(&core,inputs);
 fw_tick_ms(&core,now_us,0,0);if(i%4==0){uint16_t r[8]={0,0,0,0,0,0,3413,2253};for(unsigned j=0;j<4;j++)r[2+j]=(uint16_t)(core.output.threshold_v[j]*4096.0f/3+.5f);fw_monitor(&core,r,now_us);}fw_dac_service(&core,now_us);fw_poll(&core,now_us);}}
int main(void){fw_io io={drive,ranges,dac_start,dac_step,0};fw_init(&core,&fw_profile,&io,true,0);app_init(&app,&core,send_frame,now,duration,clear_kill,0);wire_init(&parser,app_command,&app);step(10010);
 char line[1024];while(fgets(line,sizeof(line),stdin)){
 if(line[0]=='X'){char *p=line+2;uint32_t old=parser.errors;while(p[0]&&p[0]!='\n'&&p[1]){char pair[3]={p[0],p[1],0};wire_feed(&parser,(uint8_t)strtoul(pair,0,16),now_us);p+=2;}if(parser.errors!=old&&core.configured)fw_fault(&core,F_PROTOCOL);}
 else if(line[0]=='T')step((unsigned)strtoul(line+2,0,10));
 else if(line[0]=='A'){armed=true;step(1);}
 else if(line[0]=='S')app_status(&app);
 else if(line[0]=='R'){unsigned i,t,v,r,d;if(sscanf(line+2,"%u %u %u %u %u",&i,&t,&v,&r,&d)==5)app_tr(&app,i,t,v,r,d);}
 puts("END");fflush(stdout);
 }return 0;}
