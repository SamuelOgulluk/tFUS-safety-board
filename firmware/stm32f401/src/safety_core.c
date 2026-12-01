#include "safety_core.h"
#include <stddef.h>
#include "fw_memory.h"
#include "fw_math.h"
#include "integrity.h"
static float maxf(float a,float b) { return a>b?a:b; }
static bool pos(float x) { return isfinite(x)&&x>0.0f; }
static bool nonneg(float x) { return isfinite(x)&&x>=0.0f; }
static void drive(fw_core *s,bool out,bool config) {
 s->output.out=out;s->output.config_valid=config;
 s->io.set_outputs(s->io.user,out,config);
}
static uint32_t elapsed(uint32_t now,uint32_t then) { return now-then; }
bool fw_profile_usable(const fw_core *s) {
 const fw_calibration *c=s->cal;
 if (!c || !((c->flags&FW_CAL_QUALIFIED)||((c->flags&FW_CAL_BENCH)&&s->allow_bench))) return false;
 if(c->frequency_hz<200000u||c->frequency_hz>2000000u||!pos(c->maximum_power_w)||c->maximum_power_w>100.0f) return false;
 if(!pos(c->rms_power_guard)||c->rms_power_guard<1||!nonneg(c->rms_floor_w)||
    !pos(c->mcu_vdda_upper_mv)||c->mcu_vdda_upper_mv>3600||c->mcu_vdda_upper_mv<3300||
    !pos(c->adc_ref_mv)||c->adc_ref_mv<2900||c->adc_ref_mv>3100||
    !pos(c->pressure_squared_mpa2_per_w)||!pos(c->intensity_wcm2_per_w)||
    !pos(c->mi_limit)||!pos(c->isppa_limit)||!pos(c->ispta_limit)||
    !pos(c->threshold_slope)||!pos(c->dac_fs_v)||!pos(c->readback_tolerance_mv)||
    !pos(c->time_guard)||c->time_guard<1||c->time_guard>1.2f||
    c->response_guard_us<13000u||c->response_guard_us>100000u||c->capture_edge_guard_us>100u||
    !pos(c->bias_v)||!pos(c->hi_offset_v)||!nonneg(c->lo_offset_v)) return false;
 for(unsigned j=0;j<2;j++) {
  if(!pos(c->rms_a_mv_sqrtw[j])||!nonneg(c->rms_b_mv[j])||!nonneg(c->rms_error_mv[j])||
     !nonneg(c->fast_error_v[j]))return false;
  for(unsigned g=0;g<2;g++)if(!pos(c->fast_min_v_sqrtw[j][g]))return false;
 }
 return true;
}
void fw_init(fw_core *s,const fw_calibration *c,const fw_io *io,bool bench,uint32_t now) {
 memset(s,0,sizeof(*s));s->cal=c;s->io=*io;s->allow_bench=bench;s->state=FW_BOOT;
 s->history_uncertain=true;s->profile_valid=fw_profile_usable(s);
 fw_integrity_seal_calibration(s); /* CRC de la calibration (en flash), reverifie ensuite regulierement */
 if(s->profile_valid){s->k_mv=c->mcu_vdda_upper_mv/4095.0f;for(unsigned j=0;j<2;j++)s->inv_a[j]=1.0f/c->rms_a_mv_sqrtw[j];}s->now_us=now;s->boot_us=now;s->quiet_since_us=now;s->last_adc_us=now;
 s->last_host_us=now;s->short_window_ms=100;
 /* Unknown previous exposure: expire a full worst-case 10 seconds, never start with a fictitious empty history. */
 uint32_t initial=100000u;
 for(unsigned i=0;i<FW_HISTORY_MS;i++)s->bins_uj[i]=initial;
 s->long_uj=(uint64_t)initial*FW_HISTORY_MS;s->short_uj=(uint64_t)initial*s->short_window_ms;
 drive(s,false,false);s->io.set_ranges(s->io.user,0);
}
void fw_fault(fw_core *s,uint32_t f) {
 /* Ces defauts signifient que des mesures ont pu etre perdues ou que la memoire est suspecte : l'historique d'exposition devient incertain. */
 if(f&(F_ADC_OVERRUN|F_ADC_STALE|F_CAPTURE|F_TIMING|F_INTERNAL|F_STACK|F_INTEGRITY|F_FLOW|F_RESET))s->history_uncertain=true;
 s->dac_busy=false; /* toute programmation du DAC en cours est abandonnee */
 s->quiet_tracking=false;s->quiet_since_us=s->now_us;s->faults|=f;s->configured=false;s->state=FW_FAULT;drive(s,false,false);
}
void fw_stop(fw_core *s) {
 s->dac_busy=false;
 s->configured=false;drive(s,false,false);
 if(s->state!=FW_FAULT)s->state=FW_SAFE;
}
void fw_heartbeat(fw_core *s,uint32_t now) {s->last_host_us=now;s->heartbeat_seen=true;}
void fw_inputs(fw_core *s,uint32_t bits) {
 s->inputs=bits;
 if((bits&I_OV)&&(s->state==FW_FIRING||s->state==FW_READY))fw_fault(s,F_HW_TRIP);
 if((bits&I_GATE_OUT)&&s->state!=FW_FIRING)fw_fault(s,F_GATE);
 if(s->state==FW_FIRING&&!(bits&I_ARMED))fw_fault(s,F_ARM_LOST);
 if(s->configured && s->state>=FW_WAIT_ACK && s->state<=FW_FIRING) {
  uint8_t actual=(uint8_t)(((bits&I_RANGE1)?1:0)|((bits&I_RANGE2)?2:0));
  if(actual!=s->output.ranges)fw_fault(s,F_RANGE);
 }
}
static bool window_ok(const fw_core *s,float short_w,float long_w,float peak) {
 /* Reserve energy for complete loss of the software until the external watchdog and amplifier have stopped RF. */
 float guard=peak*(float)s->cal->response_guard_us;
 if(long_w*10000000.0f < (float)s->long_uj+(long_w<peak?guard:0.0f))return false;
 if(short_w*(float)s->short_window_ms*1000.0f < (float)s->short_uj+(short_w<peak?guard:0.0f))return false;
 return true;
}
static bool thresholds(const fw_calibration *c,unsigned j,float limit,fw_outputs *o) {
 for(unsigned try_g=0;try_g<2;try_g++) {
  unsigned g=1u-try_g; /* sensitive range first (best accuracy), normal range if the threshold does not fit the DAC */
  float a=c->fast_min_v_sqrtw[j][g]*sqrtf(limit)-c->fast_error_v[j];
  if(!pos(a))continue;
  float hi=c->bias_v+a,lo=c->bias_v-a;
  float vh=(hi-c->hi_offset_v)/c->threshold_slope;
  float vl=(lo-c->lo_offset_v)/c->threshold_slope;
  if(vh<0||vh>c->dac_fs_v||vl<0||vl>c->dac_fs_v)continue;
  /* Round toward earlier shutdown: positive threshold down, negative threshold up. */
  float nh=vh/c->dac_fs_v*65536.0f,nl=vl/c->dac_fs_v*65536.0f;
  if(nh>=65536||nl>65535)continue;
  uint16_t h=(uint16_t)nh,l=(uint16_t)nl;if((float)l<nl)l++;
  o->dac[j*2]=h;o->dac[j*2+1]=l;
  o->threshold_v[j*2]=c->hi_offset_v+c->threshold_slope*c->dac_fs_v*(float)h/65536.0f;
  o->threshold_v[j*2+1]=c->lo_offset_v+c->threshold_slope*c->dac_fs_v*(float)l/65536.0f;
  if(g)o->ranges|=(uint8_t)(1u<<j);
  return true;
 }
 return false;
}
bool fw_configure(fw_core *s,const fw_config *cfg,uint32_t digest,uint32_t now) {
 /* A configuration command always removes both permits before parsing its values. */
 fw_stop(s);
 if(s->state==FW_FAULT||!fw_profile_usable(s)||!s->monitor_ok||!s->heartbeat_seen)return false;
 const fw_calibration *c=s->cal;
 if(cfg->profile_id!=c->id||cfg->frequency_hz!=c->frequency_hz||cfg->duration_us<50u||
    cfg->duration_us>1800000000u||cfg->short_window_ms<1u||cfg->short_window_ms>1000u||
    cfg->host_timeout_ms<50u||cfg->host_timeout_ms>250u||!pos(cfg->forward_peak_w)||
    !pos(cfg->reflected_peak_w)||!pos(cfg->short_average_w)||!pos(cfg->long_average_w)||
    !pos(cfg->mi_max)||!pos(cfg->isppa_max)||!pos(cfg->ispta_max)||
    cfg->forward_peak_w>c->maximum_power_w||cfg->reflected_peak_w>c->maximum_power_w||
    cfg->mi_max>c->mi_limit||cfg->isppa_max>c->isppa_limit||cfg->ispta_max>c->ispta_limit)return false;
 if((s->inputs&(I_RF_PRESENT|I_GATE_IN|I_GATE_OUT|I_OV))||
    elapsed(now,s->quiet_since_us)<(s->history_uncertain?10000000u:20000u)||!s->quiet_tracking||s->history_ticks<FW_HISTORY_MS)return false;
 fw_outputs out={0};
 float mi_w=cfg->mi_max*cfg->mi_max*((float)cfg->frequency_hz/1000000.0f)/c->pressure_squared_mpa2_per_w;
 float pulse_w=cfg->isppa_max/c->intensity_wcm2_per_w;
 out.peak_w[0]=fminf(cfg->forward_peak_w,fminf(mi_w,pulse_w));out.peak_w[1]=cfg->reflected_peak_w;
 out.short_limit_w=cfg->short_average_w;
 out.long_limit_w=fminf(cfg->long_average_w,cfg->ispta_max/c->intensity_wcm2_per_w);
 if(!pos(out.peak_w[0])||!pos(out.long_limit_w)||!thresholds(c,0,out.peak_w[0],&out)||
    !thresholds(c,1,out.peak_w[1],&out))return false;
 s->short_window_ms=cfg->short_window_ms;s->short_uj=0;
 for(unsigned i=0;i<s->short_window_ms;i++) {
  unsigned ix=(s->history_index+FW_HISTORY_MS-1u-i)%FW_HISTORY_MS;s->short_uj+=s->bins_uj[ix];
 }
 if(!window_ok(s,out.short_limit_w,out.long_limit_w,out.peak_w[0]))return false;
 s->cfg=*cfg;s->config_digest=digest;s->output=out;s->configured=true;
 s->io.set_ranges(s->io.user,out.ranges);
 fw_integrity_seal(s); /* limites et seuils scelles par un CRC, reverifie regulierement et avant chaque tir */
 s->readback_good_frames=0;s->phase_us=now;s->checked_generation=s->monitor_generation;s->state=FW_PREPARING;
 /* La programmation du DAC est lancee ici mais terminee par fw_dac_service(), une petite etape a la fois : voir devices.h. */
 s->dac_busy=true;
 s->dac_started_us=now;
 s->io.dac_start(s->io.user,out.dac);
 return true;
}

/* Duree maximale accordee a la programmation complete du DAC (une quinzaine d'etapes, normalement moins de 2 ms). */
#define FW_DAC_PROGRAMMING_TIMEOUT_US 20000u

/*
 * Fait avancer d'une etape la programmation du DAC lancee par fw_configure().
 *
 * Terminee avec succes : les seuils sont sur les sorties, on redemarre le delai
 * de stabilisation (la verification independante par le MCP3208 se fait ensuite,
 * dans fw_monitor). En echec ou en depassement de delai : defaut F_DAC.
 */
void fw_dac_service(fw_core *s,uint32_t now) {
 if(!s->dac_busy)return;
 if(elapsed(now,s->dac_started_us)>FW_DAC_PROGRAMMING_TIMEOUT_US){fw_fault(s,F_DAC);return;}
 fw_dac_status status=s->io.dac_step(s->io.user);
 if(status==FW_DAC_BUSY)return;
 if(status==FW_DAC_FAILED){fw_fault(s,F_DAC);return;}
 s->dac_busy=false;
 s->phase_us=now;
 s->readback_good_frames=0;
 s->checked_generation=s->monitor_generation;
}
void fw_sample(fw_core *s,uint16_t a,uint16_t b) {
 uint16_t raw[2]={a,b};
 for(unsigned j=0;j<2;j++) {
  if(raw[j]>=4090u){fw_fault(s,F_ADC_OVERRUN);return;}
  if(!s->profile_valid)continue;
  float mv=(float)raw[j]*s->k_mv;
  float v=maxf(mv-s->cal->rms_b_mv[j]+s->cal->rms_error_mv[j],0.0f)*s->inv_a[j];
  float p=maxf(v*v*s->cal->rms_power_guard,s->cal->rms_floor_w);
  if(!isfinite(p)||p>10000.0f){fw_fault(s,F_INTERNAL);return;}
  s->measured_w[j]=p;s->raw_mv[j]=mv;s->sampled=true;
  if(j==0)s->bin_measured_j+=p*0.000005f;else s->bin_measured_ref_j+=p*0.000005f;
  if(s->state==FW_FIRING&&p>s->output.peak_w[j])fw_fault(s,F_RMS_PEAK);
 }
}

/* Meme logique que fw_sample() appliquee a un bloc de paires ; constantes sorties de la boucle (moins de chargements, moins de temps par echantillon). */
void fw_sample_block(fw_core *s,const uint16_t *raw,unsigned pairs) {
 if(!s->profile_valid){for(unsigned i=0;i<2u*pairs;i++)if(raw[i]>=4090u){fw_fault(s,F_ADC_OVERRUN);return;}return;}
 const fw_calibration *c=s->cal;
 const float k=s->k_mv,guard=c->rms_power_guard,floor_w=c->rms_floor_w;
 const float off[2]={c->rms_error_mv[0]-c->rms_b_mv[0],c->rms_error_mv[1]-c->rms_b_mv[1]},ia[2]={s->inv_a[0],s->inv_a[1]};
 const bool firing=s->state==FW_FIRING;
 const float peak[2]={s->output.peak_w[0],s->output.peak_w[1]};
 float acc0=s->bin_measured_j,acc1=s->bin_measured_ref_j,mw0=s->measured_w[0],mw1=s->measured_w[1],rm0=s->raw_mv[0],rm1=s->raw_mv[1];
 for(unsigned i=0;i<pairs;i++) {
  for(unsigned j=0;j<2;j++) {
   uint16_t r=raw[2*i+j];
   if(r>=4090u){s->bin_measured_j=acc0;s->bin_measured_ref_j=acc1;s->measured_w[0]=mw0;s->measured_w[1]=mw1;s->raw_mv[0]=rm0;s->raw_mv[1]=rm1;s->sampled=true;fw_fault(s,F_ADC_OVERRUN);return;}
   float mv=(float)r*k;
   float v=maxf(mv+off[j],0.0f)*ia[j];
   float p=maxf(v*v*guard,floor_w);
   if(!isfinite(p)||p>10000.0f){s->bin_measured_j=acc0;s->bin_measured_ref_j=acc1;s->measured_w[0]=mw0;s->measured_w[1]=mw1;s->raw_mv[0]=rm0;s->raw_mv[1]=rm1;s->sampled=true;fw_fault(s,F_INTERNAL);return;}
   if(j==0){mw0=p;rm0=mv;acc0+=p*0.000005f;}else{mw1=p;rm1=mv;acc1+=p*0.000005f;}
   if(firing&&p>peak[j]){s->bin_measured_j=acc0;s->bin_measured_ref_j=acc1;s->measured_w[0]=mw0;s->measured_w[1]=mw1;s->raw_mv[0]=rm0;s->raw_mv[1]=rm1;s->sampled=true;fw_fault(s,F_RMS_PEAK);return;}
  }
 }
 s->bin_measured_j=acc0;s->bin_measured_ref_j=acc1;s->measured_w[0]=mw0;s->measured_w[1]=mw1;s->raw_mv[0]=rm0;s->raw_mv[1]=rm1;s->sampled=true;
}
void fw_monitor(fw_core *s,const uint16_t raw[8],uint32_t now) {
 for(unsigned j=0;j<8;j++){if(raw[j]>4095){fw_fault(s,F_INTERNAL);return;}s->monitor[j]=raw[j];}
 s->last_monitor_us=now;s->monitor_generation++;
 float k=s->cal->adc_ref_mv/4096.0f;
 float v5=raw[6]*k*2, v3=raw[7]*k*2;
 s->monitor_ok=(v5>=4750&&v5<=5250&&v3>=3000&&v3<=3550);
 if(!s->monitor_ok&&(s->configured||s->state==FW_FIRING))fw_fault(s,F_RAIL);
 if(s->configured&&!s->dac_busy&&(s->state!=FW_PREPARING||elapsed(now,s->phase_us)>=20000u)) {
  for(unsigned j=0;j<4;j++)if(fabsf(raw[j+2]*k-1000*s->output.threshold_v[j])>s->cal->readback_tolerance_mv){fw_fault(s,F_DAC);return;}
  if(s->readback_good_frames<2u)s->readback_good_frames++;
 }
}
/* Rapports de division : 10k/(47k+10k), 10k/(22k+10k), 10k/(10k+10k) x2. Fenetres larges : un defaut franc, pas une tolerance. */
static const float rail_ratio[4]={10.0f/57.0f,10.0f/32.0f,0.5f,0.5f};
static const float rail_lo[4]={9.0f,6.0f,4.75f,3.0f},rail_hi[4]={14.5f,7.0f,5.25f,3.55f};   /* 3,3 V : MIC5239-3.3 3,23 a 3,37 V sur toute la plage de temperature + 2 % de mesure ; OVLO eFuse >= 3,54 V */
void fw_rails(fw_core *s,const uint16_t raw[4],uint16_t vref_raw,uint16_t vref_cal,uint32_t now) {
 if(!vref_raw||!vref_cal||vref_raw>4095||vref_cal>4095){fw_fault(s,F_INTERNAL);return;}
 for(unsigned j=0;j<4;j++)if(raw[j]>4095){fw_fault(s,F_INTERNAL);return;}
 float vdda=3.3f*(float)vref_cal/(float)vref_raw;uint8_t bad=0;
 s->rails_vdda=vdda;
 for(unsigned j=0;j<4;j++){float v=raw[j]*vdda/4096.0f/rail_ratio[j];s->rails_v[j]=v;if(!(v>=rail_lo[j]&&v<=rail_hi[j]))bad|=(uint8_t)(1u<<j);}
 if(!(vdda>=3.0f&&vdda<=3.6f))bad|=FW_RAIL_VDDA;
 /* Recoupement avec le MCP3208 (CH6 = 5 V/2, CH7 = 3,3 V/2) : diagnostic seul, il ne coupe rien. */
 if(s->monitor_generation){
  float k=s->cal->adc_ref_mv/4096.0f/1000.0f;
  if(fabsf(s->monitor[6]*k*2.0f-s->rails_v[2])>0.35f)bad|=FW_RAIL_X5V;
  if(fabsf(s->monitor[7]*k*2.0f-s->rails_v[3])>0.25f)bad|=FW_RAIL_X3V3;
 }
 s->rails_bad=bad;s->rails_seen=true;s->last_rails_us=now;
 /* Deux lectures consecutives hors fenetre avant d'agir ; seules les tensions (bits 0 a 4) coupent, et seulement une fois configure. */
 if(bad&0x1fu){if(s->rails_strikes<255u)s->rails_strikes++;}else s->rails_strikes=0;
 if(s->rails_strikes>=2u&&(s->configured||s->state==FW_FIRING))fw_fault(s,F_RAIL);
}
void fw_conditions(fw_core *s,uint32_t phys,uint32_t now) {
 uint32_t ok=phys&FW_COND_PHYSICAL;
 if(((s->inputs&I_RANGE1)!=0)==((s->output.ranges&1u)!=0))ok|=FW_COND_GAIN_J1;
 if(((s->inputs&I_RANGE2)!=0)==((s->output.ranges&2u)!=0))ok|=FW_COND_GAIN_J2;
 if(!(s->inputs&I_OV))ok|=FW_COND_OV;
 if(s->inputs&I_ARMED)ok|=FW_COND_ARMED;
 if(!s->cond_seen||ok!=s->cond_ok)s->cond_changes++;
 s->cond_ok=(uint16_t)ok;s->cond_seen=true;s->last_cond_us=now;
}
void fw_vdet(fw_core *s,uint16_t raw,uint32_t now) {
 if(raw>4095||!(s->rails_vdda>0.0f))return;
 s->vdet_hi_v=raw*s->rails_vdda/4096.0f;s->vdet_half_v=s->vdet_hi_v-FW_VBIAS_RF_V;s->last_vdet_us=now;s->vdet_seen=true;
}
void fw_tick_ms(fw_core *s,uint32_t now,uint32_t gate_us,uint32_t edges) {
 s->now_us=now;
 if(gate_us>1500u||edges>1000u){fw_fault(s,F_TIMING);return;}
 float measured=s->bin_measured_j*1000000.0f;
 /* Independent conservative dose bound from hardware gate-on time and programmed peak ceiling. */
 float on_bound=0;
 if(s->output.peak_w[0]>0)on_bound=s->output.peak_w[0]*((float)gate_us+(float)edges*s->cal->capture_edge_guard_us)*s->cal->time_guard;
 if(s->output.peak_w[0]>0)on_bound=fminf(on_bound,s->output.peak_w[0]*1800.0f);   /* plafond = 1500 us de GATE acceptes par tick x garde de temps maximale 1,2 */
 float e=maxf(measured,on_bound);
 if(!isfinite(e)||e>4000000000.0f){fw_fault(s,F_INTERNAL);return;}
 uint32_t uj=(uint32_t)e;if((float)uj<e)uj++;
 uint32_t ix=s->history_index;
 unsigned short_old=(ix+FW_HISTORY_MS-s->short_window_ms)%FW_HISTORY_MS;
 if(s->short_uj<s->bins_uj[short_old]||s->long_uj<s->bins_uj[ix]){fw_fault(s,F_INTERNAL);return;}
 s->short_uj-=s->bins_uj[short_old];s->short_uj+=uj;
 s->long_uj-=s->bins_uj[ix];s->long_uj+=uj;s->bins_uj[ix]=uj;
 s->history_index=(ix+1)%FW_HISTORY_MS;if(s->history_ticks<FW_HISTORY_MS)s->history_ticks++;
 s->last_mean_w[0]=(float)s->short_uj/((float)s->short_window_ms*1000.0f);
 s->last_mean_w[1]=(float)s->long_uj/10000000.0f;
 s->bin_measured_j=0;s->bin_measured_ref_j=0;
 bool quiet=!(s->inputs&(I_RF_PRESENT|I_GATE_IN|I_GATE_OUT))&&s->measured_w[0]<maxf(s->cal->rms_floor_w*4,0.1f);
 if(!quiet){s->quiet_since_us=now;s->quiet_tracking=false;}
 else if(!s->quiet_tracking){s->quiet_since_us=now;s->quiet_tracking=true;}
 if(s->history_ticks==FW_HISTORY_MS&&s->quiet_tracking&&elapsed(now,s->quiet_since_us)>=10000000u){s->history_uncertain=false;if(s->state==FW_BOOT)s->state=FW_SAFE;}
 /* Detector self-check from the two independent RF paths (no injection hardware needed).
    - Armed and quiet (no RF_PRESENT/gate): an ADL5511 reading above the noise floor, or below half its calibrated zero-input offset (output at ground), is stuck.
    - Firing with a full 1 ms of gate: the ADC path sees at least half the peak ceiling (and >= 1 W) while the fast
      comparator path (RF_PRESENT) sees nothing: the OPA810/comparator chain is blind.
    A stuck-low detector is already covered for dose by the gate-time bound; these checks make the fault visible. */
 if(s->profile_valid&&s->sampled) {
  bool ready=(s->state==FW_READY)&&!(s->inputs&(I_RF_PRESENT|I_GATE_IN|I_GATE_OUT));
  bool hi=false,lo=false;
  for(unsigned j=0;j<2;j++) {
   float off=s->cal->rms_b_mv[j];
   if(s->measured_w[j]>maxf(s->cal->rms_floor_w*4.0f,0.1f))hi=true;
   if(off>5.0f&&s->raw_mv[j]<0.5f*off)lo=true;
  }
  s->det_hi=(ready&&hi)?(uint8_t)(s->det_hi<255?s->det_hi+1:255):0;
  s->det_lo=(ready&&lo)?(uint8_t)(s->det_lo<255?s->det_lo+1:255):0;
  bool seen=measured>0.5f*s->output.peak_w[0]*(float)gate_us&&measured>(float)gate_us;
  bool blind=s->state==FW_FIRING&&gate_us>=900u&&seen&&!(s->inputs&I_RF_PRESENT);
  s->det_blind=blind?(uint8_t)(s->det_blind<255?s->det_blind+1:255):0;
  if(s->det_hi>=5||s->det_lo>=5||s->det_blind>=3){s->sampled=false;fw_fault(s,F_DETECTOR);return;}
 }
 s->sampled=false;
 if(s->state==FW_FIRING) {
  float guard=s->output.peak_w[0]*(float)s->cal->response_guard_us;
  if((float)s->long_uj+(s->output.long_limit_w<s->output.peak_w[0]?guard:0.0f)>s->output.long_limit_w*10000000.0f)fw_fault(s,F_MEAN_LONG);
  else if((float)s->short_uj+(s->output.short_limit_w<s->output.peak_w[0]?guard:0.0f)>s->output.short_limit_w*(float)s->short_window_ms*1000.0f)fw_fault(s,F_MEAN_SHORT);
 }
}
void fw_poll(fw_core *s,uint32_t now) {
 s->now_us=now;
 /* Verification des invariants d'etat a chaque tour : voir integrity.h. */
 fw_invariant violation=fw_check_invariants(s);
 if(violation!=INV_OK){s->invariant_violation=(uint8_t)violation;fw_fault(s,F_INTEGRITY);return;}
 if(elapsed(now,s->last_adc_us)>1500u){fw_fault(s,F_ADC_STALE);return;}
 /* RF presente sans aucune gate (entree ou sortie) : l'ampli ignore la gate. Le transducteur est deja isole par la carte ; ce defaut ouvre le contacteur secteur. */
 if((s->inputs&I_RF_PRESENT)&&!(s->inputs&(I_GATE_IN|I_GATE_OUT))) {
  if(!s->rf_stuck_tracking){s->rf_stuck_tracking=true;s->rf_stuck_since_us=now;}
  else if(elapsed(now,s->rf_stuck_since_us)>=FW_RF_STUCK_US){fw_fault(s,F_RF_STUCK);return;}
 } else s->rf_stuck_tracking=false;
 if(s->configured&&elapsed(now,s->last_monitor_us)>30000u){fw_fault(s,F_ADC_STALE);return;}
 if(s->configured&&(!s->heartbeat_seen||elapsed(now,s->last_host_us)>s->cfg.host_timeout_ms*1000u)){fw_fault(s,F_HOST_LOST);return;}
 if(s->state==FW_PREPARING&&!s->dac_busy&&elapsed(now,s->phase_us)>=30000u&&s->readback_good_frames>=2u) {
  drive(s,false,true);s->state=FW_WAIT_ACK;s->phase_us=now;
 }
 if((s->state==FW_WAIT_ACK||s->state==FW_READY)&&elapsed(now,s->phase_us)>=2000u) {
  uint8_t actual=(uint8_t)(((s->inputs&I_RANGE1)?1:0)|((s->inputs&I_RANGE2)?2:0));
  if(actual!=s->output.ranges){fw_fault(s,F_RANGE);return;}
  if(s->inputs&I_ARMED)s->state=FW_READY;else s->state=FW_WAIT_ACK;
 }
 if(s->state==FW_FIRING&&elapsed(now,s->shot_start_us)>=s->cfg.duration_us)fw_stop(s);
}
bool fw_start(fw_core *s,uint32_t digest,uint32_t now) {
 fw_poll(s,now);
 /* Dernier controle avant d'autoriser la RF : limites, seuils et calibration doivent etre intacts. */
 if(!fw_integrity_verify_critical(s)||!fw_integrity_verify_calibration(s)){fw_fault(s,F_INTEGRITY);return false;}
 if(s->state!=FW_READY||!s->configured||digest!=s->config_digest||!s->monitor_ok||
   (s->inputs&(I_RF_PRESENT|I_GATE_IN|I_GATE_OUT|I_OV))||!(s->inputs&I_ARMED)||
   !window_ok(s,s->output.short_limit_w,s->output.long_limit_w,s->output.peak_w[0]))return false;
 s->shot_start_us=now;s->state=FW_FIRING;drive(s,true,true);return true;
}
bool fw_clear(fw_core *s,uint32_t now) {
 if(s->state!=FW_FAULT||!s->monitor_ok||(s->inputs&(I_RF_PRESENT|I_GATE_IN|I_GATE_OUT|I_OV)))return false;
 /* Do not clear dose history, quiet interval, calibration or exposure accounting. */
 s->faults=0;s->invariant_violation=0;s->configured=false;s->state=FW_SAFE;s->last_adc_us=now;drive(s,false,false);return true;
}
