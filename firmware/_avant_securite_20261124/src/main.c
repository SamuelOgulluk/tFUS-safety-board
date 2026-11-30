#include "board.h"
#include "app.h"
#include "wire.h"
#ifndef FW_ALLOW_BENCH
#define FW_ALLOW_BENCH 0
#endif
static fw_core core;
static fw_app app;
static wire_parser parser;
static bool send(void *u,const uint8_t *p,unsigned n){(void)u;return board_uart_write(p,n);}
static uint32_t now(void *u){(void)u;return board_now_us();}
static void duration(void *u,uint32_t x){(void)u;board_set_duration(x);}
static bool clear(void *u){(void)u;return board_clear_kill();}
static void pa_power(void *u,bool on){(void)u;board_pa_power(on);}
int main(void){
 if(!board_init()){board_emergency(F_INTERNAL);for(;;){}}
 fw_io io={board_outputs,board_ranges,board_program_dac,0};
 uint32_t t=board_now_us();fw_init(&core,&fw_profile,&io,FW_ALLOW_BENCH!=0,t);
 app_init(&app,&core,send,now,duration,clear,0);app_set_pa_power(&app,pa_power);wire_init(&parser,app_command,&app);
 uint32_t last_ms=t,last_wd=t,last_status=t,last_monitor=t,last_rails=t,last_cond_tx=t,last_cond_changes=0,old_errors=0;
 board_sampling_start();t=board_now_us();core.last_adc_us=t;last_ms=last_wd=last_status=last_monitor=last_rails=last_cond_tx=t;
 unsigned status_n=0;uint64_t last_gate=0;uint32_t last_edges=0;uint16_t monitor[8]={0};unsigned ch=0;
 for(;;){
  t=board_now_us();
  if(board_deadline_stopped())fw_stop(&core);
  uint32_t faults=board_take_faults();if(faults&~core.faults)fw_fault(&core,faults);
  fw_inputs(&core,board_inputs());fw_conditions(&core,board_conditions(),board_now_us());
  unsigned half;const uint16_t *raw;uint32_t stamp;
  if(board_adc_block(&half,&raw,&stamp)){
   /* DMA may interrupt after the loop timestamp: refresh before comparing its newer stamp. */
   t=board_now_us();
   if(t-stamp>600u)fw_fault(&core,F_TIMING);
   fw_sample_block(&core,raw,FW_ADC_PAIRS_PER_BLOCK);
   core.last_adc_us=stamp;board_adc_done(half);
  }
  t=board_now_us();
  if(t-last_ms>=1000u){
   if(t-last_ms>1500u)fw_fault(&core,F_TIMING);
   uint64_t total;uint32_t edges;board_gate_snapshot(&total,&edges);
   uint64_t delta=total-last_gate;if(delta>1500u)fw_fault(&core,F_TIMING);
   fw_tick_ms(&core,t,(uint32_t)delta,edges-last_edges);last_gate=total;last_edges=edges;last_ms+=1000u;
  }
  /* One ADC monitor channel at a time; never block for a complete eight-channel scan. */
  if(t-last_monitor>=1000u){
   last_monitor=t;
   if(mcp3208_read(board_bus(),ch,&monitor[ch])){if(++ch==8u){fw_monitor(&core,monitor,board_now_us());ch=0;}}
   else fw_fault(&core,F_DAC);
  }
  /* Rails mesures par le MCU, independamment des regulateurs : une lecture par seconde, jamais pendant un tir. */
  if(t-last_rails>=1000000u&&core.state!=FW_FIRING&&!core.output.out){
   last_rails=t;uint16_t rr[4],vd,vr,vc;
   if(board_rails_read(rr,&vd,&vr,&vc)){uint32_t tn=board_now_us();fw_rails(&core,rr,vr,vc,tn);fw_vdet(&core,vd,tn);}
  }
  uint8_t byte;for(unsigned n=0;n<32u&&board_uart_pop(&byte);n++)wire_feed(&parser,byte,board_now_us());
  {uint32_t idx,ts,iv;for(unsigned n=0;n<4u&&board_uart_free()>=256u&&board_tr_pop(&idx,&ts,&iv);n++){uint32_t rj,dr;board_tr_counts(&rj,&dr);app_tr(&app,idx,ts,iv,rj,dr);}}
  if(parser.errors!=old_errors){old_errors=parser.errors;if(core.configured)fw_fault(&core,F_PROTOCOL);}
  t=board_now_us();fw_poll(&core,t);app_pa_poll(&app);
  if(!board_outputs_match(&core.output)){if(board_deadline_stopped())fw_stop(&core);else fw_fault(&core,F_INTERNAL);}
  if(t-last_wd>=4000u){
   /* WDI has falling edges every 4 ms. No timer/ISR can keep it alive after a stalled safety loop. */
   bool fresh=t-core.last_adc_us<1500u&&t-last_ms<1500u;
   if(fresh&&core.state!=FW_FAULT&&board_take_faults()==0)board_watchdog_service();
   else if(fresh)board_internal_watchdog_service();
   last_wd=t;
  }
  /* Changement d'une condition : message immediat, au plus un toutes les 50 ms (la liaison est lente) ; sinon avec chaque statut. */
  if(core.cond_changes!=last_cond_changes&&t-last_cond_tx>=50000u){app_conditions(&app);last_cond_tx=t;last_cond_changes=core.cond_changes;}
  if(t-last_status>=100000u){app_status(&app);app_conditions(&app);last_cond_tx=t;last_cond_changes=core.cond_changes;last_status=t;if(++status_n>=10u){status_n=0;app_rails(&app);app_detect(&app);}}
 }
}
