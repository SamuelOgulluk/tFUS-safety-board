#include "safety_core.h"
#include "wire.h"
#include "devices.h"
#include "app.h"
#include "integrity.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
static fw_core s;
static fw_calibration cal;
static bool out,cfg,dac_ok=true;
static unsigned writes,checks;
static uint32_t tick;
static uint8_t ranges;
#define CHECK(x) do {checks++;if(!(x)){fprintf(stderr,"FAILED %s:%d: %s\n",__FILE__,__LINE__,#x);return 1;}}while(0)
static void output(void *u,bool o,bool c){(void)u;out=o;cfg=c;}
static void range(void *u,uint8_t r){(void)u;ranges=r;}
/* Programmation du DAC simulee : trois etapes « en cours », puis succes ou echec selon dac_ok. */
static unsigned dac_steps_left;
static void dac_start(void *u,const uint16_t c[4]){(void)u;(void)c;writes++;dac_steps_left=3;}
static fw_dac_status dac_step(void *u){(void)u;if(dac_steps_left){dac_steps_left--;return FW_DAC_BUSY;}return dac_ok?FW_DAC_DONE:FW_DAC_FAILED;}
static uint32_t bits(void){return(ranges&1?I_RANGE1:0)|(ranges&2?I_RANGE2:0);}
static void monitor(void){uint16_t v[8]={0,0,0,0,0,0,3413,2253};for(unsigned j=0;j<4;j++)v[j+2]=(uint16_t)(s.output.threshold_v[j]*4096.0f/3.0f+0.5f);fw_monitor(&s,v,tick);}
static void init(bool bench,uint32_t base){cal=fw_profile;dac_ok=true;out=cfg=false;writes=0;ranges=0;tick=base;fw_io io={output,range,dac_start,dac_step,0};fw_init(&s,&cal,&io,bench,tick);monitor();}
static void quiet(unsigned ms){for(unsigned i=0;i<ms;i++){tick+=1000;s.last_adc_us=tick;fw_inputs(&s,bits());fw_tick_ms(&s,tick,0,0);if(i%8==0)monitor();fw_dac_service(&s,tick);fw_poll(&s,tick);}}
static void warm(void){quiet(10010);}
static fw_config configuration(void){fw_config c={cal.id,cal.frequency_hz,1000000,100,10,10,10,1,1.9f,190,.72f,250};return c;}
static bool prepare(fw_config *c){fw_heartbeat(&s,tick);if(!fw_configure(&s,c,0x12345678,tick))return false;quiet(40);fw_inputs(&s,bits()|I_ARMED);s.last_adc_us=tick;fw_poll(&s,tick);return s.state==FW_READY;}
static void run_ms(unsigned n,uint32_t on_us,uint32_t edges){for(unsigned i=0;i<n;i++){tick+=1000;s.last_adc_us=tick;fw_heartbeat(&s,tick);fw_inputs(&s,bits()|I_ARMED|(on_us?I_GATE_OUT:0));fw_tick_ms(&s,tick,on_us,edges);if(i%8==0)monitor();fw_poll(&s,tick);if(s.state==FW_FAULT)break;}}
static int core_tests(void){
 init(false,0);warm();fw_config c=configuration();fw_heartbeat(&s,tick);CHECK(!fw_configure(&s,&c,1,tick));CHECK(!out&&!cfg&&writes==0);CHECK(!s.profile_valid);
 init(true,0);c=configuration();fw_heartbeat(&s,tick);CHECK(!fw_configure(&s,&c,1,tick));CHECK(!out&&!cfg);warm();CHECK(s.state==FW_SAFE);CHECK(prepare(&c));CHECK(cfg&&!out);CHECK(fw_start(&s,0x12345678,tick));CHECK(out);fw_stop(&s);CHECK(!out&&!cfg&&!s.configured);
 init(true,0);warm();c=configuration();fw_heartbeat(&s,tick);c.frequency_hz++;CHECK(!fw_configure(&s,&c,1,tick));CHECK(writes==0);c=configuration();c.forward_peak_w=NAN;CHECK(!fw_configure(&s,&c,1,tick));c=configuration();c.mi_max=INFINITY;CHECK(!fw_configure(&s,&c,1,tick));c=configuration();c.profile_id++;CHECK(!fw_configure(&s,&c,1,tick));c=configuration();c.mi_max=2;CHECK(!fw_configure(&s,&c,1,tick));
 init(true,0);warm();c=configuration();c.forward_peak_w=.1f;c.reflected_peak_w=10;CHECK(prepare(&c));CHECK(s.output.ranges==1);CHECK(s.output.threshold_v[0]>1.25f&&s.output.threshold_v[1]<1.25f);CHECK(!fw_start(&s,0,tick));CHECK(!out);fw_inputs(&s,bits());fw_poll(&s,tick);CHECK(!fw_start(&s,0x12345678,tick));
 init(true,0);warm();c=configuration();CHECK(prepare(&c));fw_inputs(&s,bits()^I_RANGE1);CHECK(s.faults&F_RANGE);CHECK(!out&&!cfg);
 init(true,0);warm();c=configuration();dac_ok=false;fw_heartbeat(&s,tick);CHECK(fw_configure(&s,&c,1,tick));CHECK(s.dac_busy);quiet(10);CHECK(s.faults&F_DAC);CHECK(!s.dac_busy);CHECK(!out&&!cfg);
 init(true,0);warm();c=configuration();CHECK(prepare(&c));uint16_t bad[8]={0,0,0,0,0,0,3413,2253};tick+=1000;fw_monitor(&s,bad,tick);CHECK(s.faults&F_DAC);CHECK(!cfg);
 init(true,0);warm();c=configuration();CHECK(prepare(&c));uint16_t rail[8]={0,0,0,0,0,0,2000,2253};fw_monitor(&s,rail,tick);CHECK(s.faults&F_RAIL);
 init(true,0);warm();c=configuration();CHECK(prepare(&c));CHECK(fw_start(&s,0x12345678,tick));fw_inputs(&s,bits()|I_ARMED|I_OV);CHECK(s.faults&F_HW_TRIP);CHECK(!out&&!cfg);
 init(true,0);warm();c=configuration();CHECK(prepare(&c));CHECK(fw_start(&s,0x12345678,tick));fw_inputs(&s,bits());CHECK(s.faults&F_ARM_LOST);CHECK(!out);
 init(true,0);warm();c=configuration();CHECK(prepare(&c));CHECK(fw_start(&s,0x12345678,tick));tick+=251000;s.last_adc_us=tick;s.last_monitor_us=tick;fw_poll(&s,tick);CHECK(s.faults&F_HOST_LOST);CHECK(!out);
 init(true,0);warm();c=configuration();CHECK(prepare(&c));tick+=1501;fw_poll(&s,tick);CHECK(s.faults&F_ADC_STALE);
 init(true,0);warm();c=configuration();CHECK(prepare(&c));CHECK(fw_start(&s,0x12345678,tick));fw_sample(&s,4095,10);CHECK(s.faults&F_ADC_OVERRUN);CHECK(!out);
 init(true,0);warm();c=configuration();CHECK(prepare(&c));CHECK(fw_start(&s,0x12345678,tick));fw_sample(&s,2500,2500);CHECK(s.faults&F_RMS_PEAK);
 init(true,0);warm();c=configuration();c.duration_us=50;CHECK(prepare(&c));CHECK(fw_start(&s,0x12345678,tick));tick+=50;s.last_adc_us=tick;fw_poll(&s,tick);CHECK(s.state==FW_SAFE&&!out&&!cfg);
 init(true,0);warm();c=configuration();CHECK(prepare(&c));CHECK(fw_start(&s,0x12345678,tick));run_ms(200,1000,0);CHECK(s.faults&F_MEAN_LONG);CHECK(!out);uint64_t history=s.long_uj;fw_inputs(&s,0);CHECK(fw_clear(&s,tick));CHECK(s.long_uj==history);fw_heartbeat(&s,tick);CHECK(!fw_configure(&s,&c,1,tick));
 init(true,0);cal.ispta_limit=100;fw_integrity_seal_calibration(&s);warm();c=configuration();c.ispta_max=100;c.long_average_w=100;c.short_window_ms=1000;c.short_average_w=1;CHECK(prepare(&c));CHECK(fw_start(&s,0x12345678,tick));run_ms(200,1000,0);CHECK(s.faults&F_MEAN_SHORT);
 /* Onde continue a la puissance crete (10 W). Le calcul majore le temps de GATE par time_guard (1,1) : la moyenne comptee vaut 11 W, pas 10 W. La limite ISPTA est donc fixee a 12 W : l'onde continue passe, avec cette marge. */
 init(true,0);cal.ispta_limit=120;fw_integrity_seal_calibration(&s);warm();c=configuration();c.ispta_max=120;c.long_average_w=100;c.short_average_w=100;c.duration_us=20000000;CHECK(prepare(&c));CHECK(fw_start(&s,0x12345678,tick));run_ms(11000,1000,0);if(s.state!=FW_FIRING)fprintf(stderr,"CW fault=%u means=%g,%g t=%u\n",s.faults,s.last_mean_w[0],s.last_mean_w[1],tick);CHECK(s.state==FW_FIRING);CHECK(s.last_mean_w[1]>=10.0f);CHECK(s.last_mean_w[1]<=11.01f);
 init(true,0);warm();fw_sample(&s,500,20);fw_tick_ms(&s,tick+1000,0,0);CHECK(s.long_uj>0);fw_stop(&s);history=s.long_uj;fw_sample(&s,500,20);fw_tick_ms(&s,tick+2000,0,0);CHECK(s.long_uj>history); /* include decay after stopping */
 init(true,0);warm();fw_inputs(&s,I_GATE_OUT);CHECK(s.faults&F_GATE);
 /* RF_PRESENT sans gate (ampli qui ignore la gate) : defaut apres 2 ms, pas avant ; une RF de 0,5 ms (queue de gate) ne declenche rien */
 init(true,0);warm();
 tick+=500;s.last_adc_us=tick;fw_inputs(&s,bits()|I_RF_PRESENT);fw_poll(&s,tick);CHECK(!(s.faults&F_RF_STUCK));
 tick+=500;s.last_adc_us=tick;fw_inputs(&s,bits());fw_poll(&s,tick);
 tick+=1000;s.last_adc_us=tick;fw_inputs(&s,bits()|I_RF_PRESENT);fw_poll(&s,tick);CHECK(!(s.faults&F_RF_STUCK)); /* t=0 : debut de suivi */
 tick+=1000;s.last_adc_us=tick;fw_inputs(&s,bits()|I_RF_PRESENT);fw_poll(&s,tick);CHECK(!(s.faults&F_RF_STUCK)); /* t=1 ms < 2 ms */
 tick+=999;s.last_adc_us=tick;fw_inputs(&s,bits()|I_RF_PRESENT);fw_poll(&s,tick);CHECK(!(s.faults&F_RF_STUCK));  /* t=1,999 ms < 2 ms */
 tick+=1;s.last_adc_us=tick;fw_inputs(&s,bits()|I_RF_PRESENT);fw_poll(&s,tick);CHECK((s.faults&F_RF_STUCK)&&s.state==FW_FAULT); /* t=2 ms : defaut */

 init(true,0);warm();c=configuration();s.long_uj=100000000u;c.forward_peak_w=1;c.long_average_w=2;fw_heartbeat(&s,tick);CHECK(!fw_configure(&s,&c,1,tick)); /* prior exposure remains binding after reducing the peak */
 init(true,0xffff0000u);warm();c=configuration();CHECK(prepare(&c));CHECK(fw_start(&s,0x12345678,tick));CHECK(out);fw_stop(&s);
 /* detector self-check: stuck-high, stuck-low and blind fast path */
 init(true,0);warm();c=configuration();CHECK(prepare(&c));run_ms(5,0,0);for(unsigned i=0;i<8;i++){fw_sample(&s,2000,2000);tick+=1000;s.last_adc_us=tick;fw_heartbeat(&s,tick);fw_inputs(&s,bits()|I_ARMED);fw_tick_ms(&s,tick,0,0);}CHECK(s.faults&F_DETECTOR);CHECK(!out);
 init(true,0);warm();c=configuration();CHECK(prepare(&c));run_ms(5,0,0);for(unsigned i=0;i<8;i++){fw_sample(&s,1,1);tick+=1000;s.last_adc_us=tick;fw_heartbeat(&s,tick);fw_inputs(&s,bits()|I_ARMED);fw_tick_ms(&s,tick,0,0);}CHECK(s.faults&F_DETECTOR);
 init(true,0);warm();c=configuration();CHECK(prepare(&c));run_ms(5,0,0);for(unsigned i=0;i<8;i++){uint16_t idle=(uint16_t)(s.cal->rms_b_mv[0]*4095.0f/s.cal->mcu_vdda_upper_mv+.5f),idle2=(uint16_t)(s.cal->rms_b_mv[1]*4095.0f/s.cal->mcu_vdda_upper_mv+.5f);fw_sample(&s,idle,idle2);tick+=1000;s.last_adc_us=tick;fw_heartbeat(&s,tick);fw_inputs(&s,bits()|I_ARMED);fw_tick_ms(&s,tick,0,0);}CHECK(!(s.faults&F_DETECTOR));
 return 0;
}
static unsigned called;static uint8_t last_type;static uint32_t last_seq,last_sid;static uint16_t last_n;
static void decoded(void *u,uint8_t type,uint32_t seq,uint32_t sid,const uint8_t *p,uint16_t n){(void)u;(void)p;called++;last_type=type;last_seq=seq;last_sid=sid;last_n=n;}
static int wire_tests(void){
 CHECK(wire_crc32((const uint8_t *)"123456789",9)==0xcbf43926u);CHECK(wire_new_sequence(0xffffffffu,0));CHECK(!wire_new_sequence(5,5));CHECK(!wire_new_sequence(5,4));CHECK(!wire_new_sequence(0,0x80000000u));
 wire_parser p;wire_init(&p,decoded,0);uint8_t frame[WIRE_MAX_FRAME],data[128]={0};size_t len=wire_encode(frame,sizeof(frame),3,42,123,data,128);CHECK(len==146);
 for(unsigned i=0;i<len;i++)wire_feed(&p,frame[i],i);CHECK(called==1&&last_type==3&&last_seq==42&&last_sid==123&&last_n==128);
 frame[20]^=1;for(unsigned i=0;i<len;i++)wire_feed(&p,frame[i],1000+i);CHECK(called==1&&p.errors==1);frame[20]^=1;
 wire_feed(&p,0xa5,2000);wire_feed(&p,0x5a,2001);for(unsigned i=0;i<len;i++)wire_feed(&p,frame[i],100000+i);CHECK(called==2);
 uint32_t rng=42;for(unsigned i=0;i<100000;i++){rng=rng*1664525u+1013904223u;wire_feed(&p,(uint8_t)(rng>>24),200000+i);CHECK(p.used<=WIRE_MAX_FRAME);}
 wire_feed(&p,0,500000);for(unsigned i=0;i<len;i++)wire_feed(&p,frame[i],500001+i);CHECK(called>=3);
 CHECK(!wire_encode(frame,10,1,1,1,data,0));CHECK(!wire_encode(frame,sizeof(frame),1,1,1,data,129));return 0;
}
typedef struct{unsigned mode,div,dev,frames;bool active,ldac;int fail_frame;uint16_t regs[16],pending;uint8_t last_tx[3];} mockbus;
static mockbus m;
static bool prep(void *u,unsigned mode,unsigned div){mockbus *b=u;b->mode=mode;b->div=div;return!b->active;}
static bool transfer(void *u,const uint8_t *t,uint8_t *r,size_t n){mockbus *b=u;if(!b->active||n!=3)return false;b->frames++;memcpy(b->last_tx,t,3);r[0]=0;r[1]=(uint8_t)(b->pending>>8);r[2]=(uint8_t)b->pending;if(b->fail_frame==(int)b->frames)return false;
 if(b->dev==0){if(t[0]&0x80)b->pending=b->regs[t[0]&15];else if(t[0])b->regs[t[0]&15]=(uint16_t)((uint16_t)t[1]<<8)|t[2];}
 else{r[1]=0xfa;r[2]=0xbc;}return true;}
static void select_bus(void *u,unsigned d,bool active){mockbus *b=u;b->dev=d;b->active=active;}
static void ldac_bus(void *u,bool h){((mockbus *)u)->ldac=h;}
static void delay_bus(void *u,uint32_t t){(void)u;(void)t;}
static int device_tests(void){
 fw_bus b={prep,transfer,select_bus,ldac_bus,delay_bus,&m};uint16_t codes[4]={100,20000,30000,60000};memset(&m,0,sizeof(m));CHECK(dac80504_program(&b,codes));CHECK(m.mode==1&&m.div==8&&!m.active&&m.ldac);CHECK(m.regs[3]==0);CHECK(m.regs[4]==0x010F);CHECK(m.regs[2]==0xff0f);for(unsigned i=0;i<4;i++)CHECK(m.regs[8+i]==codes[i]);
 for(unsigned fail=1;fail<=21;fail++){memset(&m,0,sizeof(m));m.fail_frame=(int)fail;CHECK(!dac80504_program(&b,codes));CHECK(!m.active);}
 for(unsigned ch=0;ch<8;ch++){memset(&m,0,sizeof(m));uint16_t value=0;CHECK(mcp3208_read(&b,ch,&value));CHECK(value==0xabc);CHECK(m.mode==0&&m.div==64&&m.frames==2);CHECK(m.last_tx[0]==(6u|(ch>>2)));CHECK(m.last_tx[1]==((ch&3u)<<6));}
 uint16_t value;CHECK(!mcp3208_read(&b,8,&value));return 0;
}
static uint32_t appnow(void *u){(void)u;return tick;}static bool appsend(void *u,const uint8_t *p,unsigned n){(void)u;(void)p;(void)n;return true;}static void appdur(void *u,uint32_t n){(void)u;(void)n;}static bool appclear(void *u){(void)u;return true;}
static bool pa_on;static void pa_cb(void *u,bool on){(void)u;pa_on=on;}
static int app_tests(void){
 init(true,0);warm();fw_app a;app_init(&a,&s,appsend,appnow,appdur,appclear,0);app_command(&a,CMD_SESSION,1,10,0,0);CHECK(a.session==10);app_command(&a,CMD_HEARTBEAT,2,10,0,0);CHECK(s.heartbeat_seen);uint32_t old=s.last_host_us;tick+=1000;app_command(&a,CMD_HEARTBEAT,2,10,0,0);CHECK(s.last_host_us==old);app_command(&a,CMD_HEARTBEAT,3,20,0,0);CHECK(s.last_host_us==old);
 fw_config c=configuration();app_command(&a,CMD_CONFIG,3,10,(uint8_t *)&c,sizeof(c));CHECK(s.configured);quiet(40);fw_inputs(&s,bits()|I_ARMED);fw_poll(&s,tick);CHECK(s.state==FW_READY);uint8_t digest[4];wire_put32(digest,s.config_digest);app_command(&a,CMD_START,4,10,digest,4);CHECK(out);app_command(&a,CMD_SESSION,1,99,0,0);CHECK(a.session==10);app_command(&a,CMD_STOP,0,99,0,0);CHECK(!out&&!cfg);CHECK(s.state==FW_SAFE);
 app_command(&a,CMD_CONFIG,5,10,(uint8_t *)&c,sizeof(c)-1);CHECK(!s.configured&&!cfg&&!out);
 app_command(&a,CMD_HEARTBEAT,6,10,0,0);quiet(40);app_command(&a,CMD_CONFIG,7,10,(uint8_t *)&c,sizeof(c));CHECK(s.configured);quiet(40);fw_inputs(&s,bits()|I_ARMED);fw_poll(&s,tick);CHECK(s.state==FW_READY);wire_put32(digest,s.config_digest);app_command(&a,CMD_START,8,10,digest,4);CHECK(out&&s.state==FW_FIRING);
 app_command(&a,CMD_ESTOP,0,99,0,0);CHECK(!out&&!cfg&&!s.configured);CHECK(s.state==FW_FAULT&&s.faults==F_STOP);
 app_command(&a,CMD_HEARTBEAT,9,10,0,0);quiet(40);app_command(&a,CMD_CONFIG,10,10,(uint8_t *)&c,sizeof(c));CHECK(!s.configured&&!cfg&&s.state==FW_FAULT);
 fw_inputs(&s,bits());app_command(&a,CMD_CLEAR,11,10,0,0);CHECK(s.state==FW_SAFE&&s.faults==0&&!out&&!cfg);
 /* PA_POWER : demande PA_PWR_REQ vers le contacteur secteur de l'ampli */
 app_command(&a,CMD_PA_POWER,12,10,(const uint8_t *)"\x01",1);CHECK(!pa_on&&!a.pa_req); /* sans sortie enregistree : refuse */
 app_set_pa_power(&a,pa_cb);CHECK(!pa_on&&!a.pa_req);
 app_command(&a,CMD_PA_POWER,13,10,(const uint8_t *)"\x01",1);CHECK(pa_on&&a.pa_req);
 app_command(&a,CMD_PA_POWER,14,10,(const uint8_t *)"\x02",1);CHECK(pa_on); /* valeur invalide : sans effet */
 app_command(&a,CMD_PA_POWER,15,10,(const uint8_t *)"\x00",1);CHECK(!pa_on&&!a.pa_req); /* ouverture toujours acceptee */
 app_command(&a,CMD_PA_POWER,16,10,(const uint8_t *)"\x01",1);CHECK(pa_on);
 app_command(&a,CMD_ESTOP,0,99,0,0);CHECK(!pa_on&&!a.pa_req&&s.state==FW_FAULT); /* arret d'urgence : demande retiree */
 app_command(&a,CMD_PA_POWER,17,10,(const uint8_t *)"\x01",1);CHECK(!pa_on); /* refuse en defaut */
 fw_inputs(&s,bits());app_command(&a,CMD_CLEAR,18,10,0,0);CHECK(s.state==FW_SAFE);
 app_command(&a,CMD_PA_POWER,19,10,(const uint8_t *)"\x01",1);CHECK(pa_on);
 /* Delai de stabilisation (sequence Tomco : secteur, puis deblocage) : START refuse tant que PA_PWR_REQ n'est pas actif depuis FW_PA_SETTLE_US */
 uint32_t sq=20;
 app_command(&a,CMD_HEARTBEAT,sq++,10,0,0);quiet(40);app_command(&a,CMD_CONFIG,sq++,10,(uint8_t *)&c,sizeof(c));CHECK(s.configured);quiet(40);fw_inputs(&s,bits()|I_ARMED);fw_poll(&s,tick);CHECK(s.state==FW_READY);
 wire_put32(digest,s.config_digest);app_command(&a,CMD_START,sq++,10,digest,4);CHECK(!out&&s.state==FW_READY&&!s.faults); /* ferme depuis moins de 2 s : refuse, sans defaut */
 app_command(&a,CMD_STOP,sq++,10,0,0);CHECK(!out&&!s.configured);
 for(unsigned i=0;i<22;i++){app_command(&a,CMD_HEARTBEAT,sq++,10,0,0);quiet(100);} /* 2,2 s de contacteur ferme */
 CHECK(a.pa_req&&(uint32_t)(tick-a.pa_on_us)>=FW_PA_SETTLE_US);
 app_command(&a,CMD_HEARTBEAT,sq++,10,0,0);quiet(40);app_command(&a,CMD_CONFIG,sq++,10,(uint8_t *)&c,sizeof(c));CHECK(s.configured);quiet(40);fw_inputs(&s,bits()|I_ARMED);fw_poll(&s,tick);CHECK(s.state==FW_READY);
 wire_put32(digest,s.config_digest);app_command(&a,CMD_START,sq++,10,digest,4);CHECK(out); /* ferme depuis plus de 2 s : accepte */
 app_command(&a,CMD_STOP,sq++,10,0,0);CHECK(!out);
 app_command(&a,CMD_PA_POWER,sq++,10,(const uint8_t *)"\x00",1);CHECK(!pa_on);
 app_command(&a,CMD_PA_POWER,sq++,10,(const uint8_t *)"\x01",1);CHECK(pa_on&&(uint32_t)(tick-a.pa_on_us)<FW_PA_SETTLE_US); /* rouvert puis referme : l'attente repart de zero */
 app_pa_poll(&a);CHECK(pa_on);fw_fault(&s,F_HOST_LOST);app_pa_poll(&a);CHECK(!pa_on&&!a.pa_req); /* perte du PC : demande retiree */
 app_command(&a,CMD_ESTOP,0,0,(const uint8_t *)"x",1);CHECK(s.state==FW_FAULT&&(s.faults&F_STOP));return 0;
}
static int rails_tests(void){
 uint16_t ok[4]={2613,2521,3103,2048};
 init(true,0);warm();
 fw_rails(&s,ok,1500,1500,tick);CHECK(s.rails_seen&&s.rails_bad==0&&s.rails_strikes==0);
 CHECK(fabsf(s.rails_v[0]-12.0f)<0.1f&&fabsf(s.rails_v[1]-6.5f)<0.05f&&fabsf(s.rails_v[2]-5.0f)<0.05f&&fabsf(s.rails_v[3]-3.3f)<0.05f&&fabsf(s.rails_vdda-3.3f)<0.01f);
 /* seuil de detection RF (PC4) : 1658 coups a VDDA = 3,3 V -> V_DET_HI = 1,336 V, demi-fenetre 86 mV */
 fw_vdet(&s,1658,tick);CHECK(s.vdet_seen&&fabsf(s.vdet_hi_v-1.336f)<0.002f&&fabsf(s.vdet_half_v-0.086f)<0.002f&&s.last_vdet_us==tick);
 fw_vdet(&s,5000,tick+1);CHECK(s.last_vdet_us==tick); /* code invalide ignore */
 /* rail 5 V effondre : hors configuration, seulement signale */
 uint16_t low5[4]={2613,2521,2000,2048};
 fw_rails(&s,low5,1500,1500,tick);CHECK((s.rails_bad&FW_RAIL_5V)&&!(s.faults&F_RAIL));
 fw_rails(&s,low5,1500,1500,tick);CHECK(!(s.faults&F_RAIL)); /* non configure : aucune coupure */
 /* configure : deux lectures consecutives hors fenetre coupent, une seule non */
 init(true,0);warm();fw_config c=configuration();CHECK(prepare(&c));
 fw_rails(&s,low5,1500,1500,tick);CHECK(!(s.faults&F_RAIL));
 fw_rails(&s,ok,1500,1500,tick);CHECK(s.rails_strikes==0);
 fw_rails(&s,low5,1500,1500,tick);fw_rails(&s,low5,1500,1500,tick);CHECK(s.faults&F_RAIL&&!cfg);
 /* alimentation de la Nucleo hors plage (VREFINT) et ecart avec le MCP3208 */
 init(true,0);warm();
 fw_rails(&s,ok,1800,1500,tick);CHECK(s.rails_bad&FW_RAIL_VDDA);
 uint16_t x5[4]={2613,2521,2400,2048};fw_rails(&s,x5,1500,1500,tick);CHECK(s.rails_bad&FW_RAIL_X5V);
 uint16_t high12[4]={3300,2521,3103,2048};fw_rails(&s,high12,1500,1500,tick);CHECK(s.rails_bad&FW_RAIL_12V);
 /* codes invalides */
 init(true,0);fw_rails(&s,ok,0,1500,tick);CHECK(s.faults&F_INTERNAL);
 init(true,0);fw_vdet(&s,1658,tick);CHECK(!s.vdet_seen); /* sans VDDA mesure : pas de valeur */
 return 0;
}
static int cond_tests(void){
 /* tout OK : 6 recopies a 1, gammes demandees = constatees, pas de surtension, arme */
 init(true,0);warm();
 fw_inputs(&s,I_ARMED);fw_conditions(&s,FW_COND_PHYSICAL,tick);
 CHECK(s.cond_seen&&s.cond_ok==(FW_COND_PHYSICAL|FW_COND_GAIN_J1|FW_COND_GAIN_J2|FW_COND_OV|FW_COND_ARMED)&&(s.cond_ok&FW_COND_U74_MASK)==FW_COND_U74_MASK);
 uint32_t n=s.cond_changes;fw_conditions(&s,FW_COND_PHYSICAL,tick+1);CHECK(s.cond_changes==n);
 /* PWR5_OK et TRX_CUT_OK tombent : exactement ces deux bits manquent parmi les huit de U74A */
 fw_conditions(&s,FW_COND_PHYSICAL&~(FW_COND_PWR5|FW_COND_TRX),tick+2);
 CHECK(s.cond_changes==n+1&&(s.cond_ok&FW_COND_U74_MASK)==(FW_COND_U74_MASK&~(FW_COND_PWR5|FW_COND_TRX)));
 /* surtension (OV_TRIP_MON haut) et gamme J2 non suivie */
 s.output.ranges=2u;fw_inputs(&s,I_ARMED|I_OV);fw_conditions(&s,FW_COND_PHYSICAL,tick+3);
 CHECK(!(s.cond_ok&FW_COND_OV)&&!(s.cond_ok&FW_COND_GAIN_J2)&&(s.cond_ok&FW_COND_GAIN_J1));
 fw_inputs(&s,I_ARMED|I_RANGE2);fw_conditions(&s,FW_COND_PHYSICAL,tick+4);CHECK((s.cond_ok&FW_COND_GAIN_J2)&&(s.cond_ok&FW_COND_OV));
 /* CLEAR_N bas : visible, et ARMED perdu */
 fw_inputs(&s,0);fw_conditions(&s,FW_COND_PHYSICAL&~FW_COND_CLEAR_N,tick+5);CHECK(!(s.cond_ok&(FW_COND_CLEAR_N|FW_COND_ARMED)));
 return 0;
}
int monitor_tests(unsigned *);
int main(void){if(core_tests()||wire_tests()||device_tests()||app_tests()||rails_tests()||cond_tests()||monitor_tests(&checks))return 1;printf("PASS %u assertions; core, protocol fuzz, SPI failure injection, session integration\n",checks);return 0;}
