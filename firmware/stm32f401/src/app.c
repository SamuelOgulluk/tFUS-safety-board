#include "app.h"
#include "fw_memory.h"
_Static_assert(sizeof(float)==4,"IEEE-754 binary32 required");
_Static_assert(sizeof(fw_config)==48,"Protocol v1 configuration size");
static void send_msg(fw_app *a,uint8_t type,const uint8_t *p,uint16_t n){
 uint8_t frame[WIRE_MAX_FRAME];size_t len=wire_encode(frame,sizeof(frame),type,++a->tx_sequence,a->session,p,n);
 if(!len||!a->send(a->user,frame,(unsigned)len))fw_fault(a->core,F_UART);
}
static void reply(fw_app *a,uint8_t cmd,bool ok){uint8_t p[20];wire_put32(p,cmd);wire_put32(p+4,ok?0u:1u);wire_put32(p+8,a->core->config_digest);wire_put32(p+12,a->core->state);wire_put32(p+16,a->core->faults);send_msg(a,ok?MSG_ACK:MSG_ERROR,p,sizeof(p));}
/* Contacteur ferme depuis au moins FW_PA_SETTLE_US (arithmetique modulo 2^32 : insensible au debordement de l'horloge). */
static bool pa_ready(const fw_app *a,uint32_t t){return a->pa_req&&(uint32_t)(t-a->pa_on_us)>=FW_PA_SETTLE_US;}
void app_status(fw_app *a){
 uint8_t p[96]={0};fw_core *s=a->core;uint32_t t=a->now(a->user);
 wire_put32(p,1);wire_put32(p+4,s->state);wire_put32(p+8,s->faults);wire_put32(p+12,s->cal->id);
 wire_put32(p+16,s->cal->flags);wire_put32(p+20,s->profile_valid?1u:0u);wire_put32(p+24,t);
 wire_put32(p+28,s->inputs|(a->pa_req?I_PA_REQ:0u)|(pa_ready(a,t)?I_PA_READY:0u));wire_put32(p+32,s->output.ranges);wire_put32(p+36,s->config_digest);
 memcpy(p+40,s->measured_w,8);memcpy(p+48,s->last_mean_w,8);memcpy(p+56,s->output.peak_w,8);
 for(unsigned i=0;i<8;i++){p[64+2*i]=(uint8_t)s->monitor[i];p[65+2*i]=(uint8_t)(s->monitor[i]>>8);}
 wire_put32(p+80,t-s->last_adc_us);wire_put32(p+84,t-s->last_monitor_us);
 wire_put32(p+88,s->history_ticks);wire_put32(p+92,s->configured?1u:0u);send_msg(a,MSG_STATUS,p,sizeof(p));
}
/* Rails MCU (type 0x84, 28 octets) : u32 masque rails_bad, u32 alimentation Nucleo en mV, quatre u32 tensions en mV (12 V, 6,5 V, 5 V, 3,3 V), u32 age en us. */
void app_rails(fw_app *a){
 fw_core *s=a->core;if(!s->rails_seen)return;
 uint8_t p[28],frame[WIRE_MAX_FRAME];uint32_t t=a->now(a->user);
 wire_put32(p,s->rails_bad);wire_put32(p+4,(uint32_t)(s->rails_vdda*1000.0f+0.5f));
 for(unsigned j=0;j<4;j++)wire_put32(p+8+4*j,(uint32_t)(s->rails_v[j]*1000.0f+0.5f));
 wire_put32(p+24,t-s->last_rails_us);
 size_t len=wire_encode(frame,sizeof(frame),MSG_RAILS,++a->tx_sequence,a->session,p,sizeof(p));
 if(len)(void)a->send(a->user,frame,(unsigned)len);
}
/* Seuil de detection RF (type 0x85, 12 octets) : u32 V_DET_HI en mV, i32 V_DET_HI - 1,25 V en mV (demi-fenetre de detection), u32 age en us. */
void app_detect(fw_app *a){
 fw_core *s=a->core;if(!s->vdet_seen)return;
 uint8_t p[12],frame[WIRE_MAX_FRAME];uint32_t t=a->now(a->user);
 float h=s->vdet_half_v*1000.0f;
 wire_put32(p,(uint32_t)(s->vdet_hi_v*1000.0f+0.5f));wire_put32(p+4,(uint32_t)(int32_t)(h>=0.0f?h+0.5f:h-0.5f));wire_put32(p+8,t-s->last_vdet_us);
 size_t len=wire_encode(frame,sizeof(frame),MSG_DETECT,++a->tx_sequence,a->session,p,sizeof(p));
 if(len)(void)a->send(a->user,frame,(unsigned)len);
}
/* Conditions de CLEAR_N (type 0x86, 12 octets) : u32 masque (bit a 1 = OK ; bits 0 a 7 = entrees de U74A : PWR5_OK, HW_SUPPLY_OK, WD_OK, GAIN_J1_OK, GAIN_J2_OK, TRX_CUT_OK, OV_OK, CONFIG_OK ; bit 8 CLEAR_N ; bit 9 ARMED), u32 nombre de changements, u32 age en us. */
void app_conditions(fw_app *a){
 fw_core *s=a->core;if(!s->cond_seen)return;
 uint8_t p[12],frame[WIRE_MAX_FRAME];uint32_t t=a->now(a->user);
 wire_put32(p,s->cond_ok);wire_put32(p+4,s->cond_changes);wire_put32(p+8,t-s->last_cond_us);
 size_t len=wire_encode(frame,sizeof(frame),MSG_CONDITIONS,++a->tx_sequence,a->session,p,sizeof(p));
 if(len)(void)a->send(a->user,frame,(unsigned)len);
}
/* TR trigger report (type 0x83, 20 bytes). Spontaneous and best effort: a full TX ring drops the report, it never faults the safety core. */
void app_tr(fw_app *a,uint32_t index,uint32_t stamp_us,uint32_t interval_us,uint32_t rejected,uint32_t dropped){
 uint8_t p[20],frame[WIRE_MAX_FRAME];wire_put32(p,index);wire_put32(p+4,stamp_us);wire_put32(p+8,interval_us);wire_put32(p+12,rejected);wire_put32(p+16,dropped);
 size_t len=wire_encode(frame,sizeof(frame),MSG_TR,++a->tx_sequence,a->session,p,sizeof(p));
 if(len)(void)a->send(a->user,frame,(unsigned)len);
}
void app_init(fw_app *a,fw_core *s,bool (*send)(void *,const uint8_t *,unsigned),uint32_t (*now)(void *),void (*duration)(void *,uint32_t),bool (*clear)(void *),void *u){
 memset(a,0,sizeof(*a));a->core=s;a->send=send;a->now=now;a->duration=duration;a->clear_kill=clear;a->user=u;
}
static void pa_set(fw_app *a,bool on){if(on&&!a->pa_req)a->pa_on_us=a->now(a->user);a->pa_req=on;if(a->pa_power)a->pa_power(a->user,on);}
void app_set_pa_power(fw_app *a,void (*f)(void *,bool)){a->pa_power=f;a->pa_req=false;if(f)f(a->user,false);}
/* Demande retiree des qu'un arret d'urgence ou une perte du PC est verrouille : le RF est deja coupe (gate, SHUTDOWN), le contacteur s'ouvre ensuite. */
void app_pa_poll(fw_app *a){if(a->pa_req&&(a->core->faults&(F_STOP|F_HOST_LOST|F_RF_STUCK)))pa_set(a,false);}
static void reject(fw_app *a,uint8_t cmd){if(a->core->configured)fw_fault(a->core,F_PROTOCOL);reply(a,cmd,false);}
void app_command(void *user,uint8_t cmd,uint32_t seq,uint32_t sid,const uint8_t *p,uint16_t n){
 fw_app *a=user;fw_core *s=a->core;uint32_t now=a->now(a->user);
 if(cmd==CMD_STOP){fw_stop(s);reply(a,cmd,true);return;} /* Valid CRC STOP is always honored, including stale sessions. */
 if(cmd==CMD_ESTOP){fw_fault(s,F_STOP);pa_set(a,false);reply(a,cmd,true);return;} /* Emergency stop: same acceptance as STOP, latched until CLEAR. */
 if(cmd==CMD_STATUS){if(n){reply(a,cmd,false);return;}app_status(a);return;}
 if(cmd==CMD_SESSION){
  if(n||!sid||s->configured||s->state==FW_FIRING||s->output.out){reply(a,cmd,false);return;}
  a->session=sid;a->last_sequence=seq;a->sequence_valid=true;s->heartbeat_seen=false;reply(a,cmd,true);return;
 }
 if(!a->session||sid!=a->session||!a->sequence_valid||!wire_new_sequence(a->last_sequence,seq)){reply(a,cmd,false);return;}
 a->last_sequence=seq;
 switch(cmd){
 case CMD_HEARTBEAT:if(n){reject(a,cmd);break;}fw_heartbeat(s,now);reply(a,cmd,true);break;
 case CMD_CONFIG:{if(n!=sizeof(fw_config)){reject(a,cmd);break;}fw_config cfg;memcpy(&cfg,p,sizeof(cfg));uint32_t digest=wire_crc32(p,n);reply(a,cmd,fw_configure(s,&cfg,digest,now));break;}
 case CMD_START:if(n!=4){reject(a,cmd);break;}
  /* Sequence Tomco : secteur d'abord, deblocage ensuite. Refuse (sans defaut) tant que le contacteur n'est pas ferme depuis FW_PA_SETTLE_US ; sans sortie PA_PWR_REQ, pas d'attente. */
  if(a->pa_power&&!pa_ready(a,now)){reply(a,cmd,false);break;}
  a->duration(a->user,s->cfg.duration_us);reply(a,cmd,fw_start(s,wire_u32(p),now));break;
 case CMD_CLEAR:if(n){reject(a,cmd);break;}reply(a,cmd,a->clear_kill(a->user)&&fw_clear(s,now));break;
 case CMD_PA_POWER:
  /* 0 = ouvrir le contacteur (toujours accepte) ; 1 = le fermer (refuse en defaut, pendant un tir, ou sans sortie PC10). */
  if(n!=1||p[0]>1u){reject(a,cmd);break;}
  if(p[0]==0u){if(s->state==FW_FIRING||s->output.out)fw_stop(s);pa_set(a,false);reply(a,cmd,true);break;}   /* arret RF d'abord (permissions retirees), puis ouverture du contacteur */
  if(!a->pa_power||s->faults||s->state==FW_FAULT||s->state==FW_FIRING||s->output.out){reply(a,cmd,false);break;}
  pa_set(a,true);reply(a,cmd,true);break;
 default:reject(a,cmd);break;
 }
}
