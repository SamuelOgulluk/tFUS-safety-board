#include "board.h"
#include "stm32f401xe.h"
#include <stddef.h>
#ifndef FW_HOST_UART
#define FW_HOST_UART 2
#endif
#if FW_HOST_UART==1
#define HOST_USART USART1
#define HOST_IRQ USART1_IRQn
#else
#define HOST_USART USART2
#define HOST_IRQ USART2_IRQn
#endif
uint32_t SystemCoreClock=80000000u;
static volatile uint32_t kill_flags,stop_event;
static volatile bool permitting;
static uint32_t shot_duration_us;
static volatile uint16_t adc_dma[FW_ADC_PAIRS_PER_BLOCK*4];
static volatile uint8_t adc_ready[2];
static volatile uint32_t adc_stamp[2];
static volatile uint64_t gate_total;
static volatile uint32_t gate_rise,gate_edges;
static volatile bool gate_high;
#define RX_SIZE 512u
#define TX_SIZE 1024u
static uint8_t rx_ring[RX_SIZE],tx_ring[TX_SIZE];
static volatile unsigned rx_head,rx_tail,tx_head,tx_tail;
static uint32_t irq_lock(void){uint32_t x=__get_PRIMASK();__disable_irq();return x;}
static void irq_unlock(uint32_t x){__set_PRIMASK(x);}
void SystemInit(void){SCB->CPACR|=(0xfu<<20);SCB->VTOR=FLASH_BASE;__DSB();__ISB();}
void __libc_init_array(void){}
static void gpio_mode(GPIO_TypeDef *g,unsigned n,unsigned mode,unsigned pull){g->MODER=(g->MODER&~(3u<<(n*2)))|(mode<<(n*2));g->PUPDR=(g->PUPDR&~(3u<<(n*2)))|(pull<<(n*2));}
static void gpio_af(GPIO_TypeDef *g,unsigned n,unsigned af){g->AFR[n/8]=(g->AFR[n/8]&~(15u<<((n%8)*4)))|(af<<((n%8)*4));gpio_mode(g,n,2,0);}
uint32_t board_now_us(void){return TIM5->CNT;}
void board_delay_us(uint32_t us){uint32_t t=board_now_us();while((uint32_t)(board_now_us()-t)<us){__NOP();}}
void board_emergency(uint32_t f){
 /* This path is callable from fault handlers and high priority interrupts. No serial, SPI, allocation or FPU. */
 GPIOB->BSRR=(1u<<5)<<16;GPIOC->BSRR=(1u<<7)<<16;GPIOB->BSRR=(1u<<10)<<16;
 permitting=false;TIM5->DIER&=~TIM_DIER_CC1IE;kill_flags|=f;
}
static bool clock_init(void){
 RCC->CR|=RCC_CR_HSION;unsigned n=1000000;while(!(RCC->CR&RCC_CR_HSIRDY)&&--n){}if(!n)return false;
 RCC->CFGR=0;RCC->CR&=~RCC_CR_PLLON;n=1000000;while((RCC->CR&RCC_CR_PLLRDY)&&--n){}if(!n)return false;
 FLASH->ACR=FLASH_ACR_ICEN|FLASH_ACR_DCEN|FLASH_ACR_PRFTEN|FLASH_ACR_LATENCY_2WS;
 RCC->APB1ENR|=RCC_APB1ENR_PWREN;PWR->CR=(PWR->CR&~PWR_CR_VOS)|PWR_CR_VOS_1; /* F401 Scale 2: up to 84 MHz. */
 (void)PWR->CR;
 /* Require the existing 8 MHz ST-LINK MCO (NUCLEO MB1136 C-02 or configured solder bridges).
    No silent HSI fallback: clock accuracy is part of exposure accounting. */
 RCC->CR&=~RCC_CR_HSEON;n=1000000;while((RCC->CR&RCC_CR_HSERDY)&&--n){}if(!n)return false;
 RCC->CR|=RCC_CR_HSEBYP|RCC_CR_HSEON;n=1000000;while(!(RCC->CR&RCC_CR_HSERDY)&&--n){}if(!n)return false;
 RCC->PLLCFGR=8u|(320u<<6)|(1u<<16)|(7u<<24)|RCC_PLLCFGR_PLLSRC_HSE;RCC->CFGR=RCC_CFGR_PPRE1_DIV2;
 RCC->CR|=RCC_CR_PLLON;n=1000000;while(!(RCC->CR&RCC_CR_PLLRDY)&&--n){}if(!n)return false;
 n=1000000;while(!(PWR->CSR&PWR_CSR_VOSRDY)&&--n){}if(!n)return false;
 RCC->CFGR|=RCC_CFGR_SW_PLL;n=1000000;while((RCC->CFGR&RCC_CFGR_SWS)!=RCC_CFGR_SWS_PLL&&--n){}if(n)RCC->CR|=RCC_CR_CSSON;return n!=0;
}
static void adc_init(void){
 RCC->AHB1ENR|=RCC_AHB1ENR_DMA2EN;RCC->APB2ENR|=RCC_APB2ENR_ADC1EN;RCC->APB1ENR|=RCC_APB1ENR_TIM2EN;
 gpio_mode(GPIOA,0,3,0);gpio_mode(GPIOA,1,3,0);
 gpio_mode(GPIOA,6,3,0);gpio_mode(GPIOA,7,3,0);gpio_mode(GPIOB,1,3,0);gpio_mode(GPIOC,5,3,0); /* rails : PA6 IN6, PA7 IN7, PB1 IN9, PC5 IN15 */
 gpio_mode(GPIOC,4,3,0); /* seuil de detection RF V_DET_HI_MON : PC4 IN14 (R206/C208) */
 DMA2_Stream0->CR=0;while(DMA2_Stream0->CR&DMA_SxCR_EN){}DMA2->LIFCR=0x3du;
 DMA2_Stream0->PAR=(uint32_t)(uintptr_t)&ADC1->DR;DMA2_Stream0->M0AR=(uint32_t)(uintptr_t)adc_dma;
 DMA2_Stream0->NDTR=FW_ADC_PAIRS_PER_BLOCK*4;DMA2_Stream0->FCR=0;
 DMA2_Stream0->CR=DMA_SxCR_MINC|DMA_SxCR_CIRC|DMA_SxCR_PSIZE_0|DMA_SxCR_MSIZE_0|
   DMA_SxCR_HTIE|DMA_SxCR_TCIE|DMA_SxCR_TEIE|DMA_SxCR_DMEIE|DMA_SxCR_PL_1;
 ADC->CCR=ADC_CCR_ADCPRE_0|ADC_CCR_TSVREFE; /* PCLK2 / 4 = 20 MHz ; VREFINT pour la surveillance des rails */
 ADC1->CR1=ADC_CR1_SCAN|ADC_CR1_OVRIE;ADC1->SMPR2=(2u<<0)|(2u<<3)|(5u<<18)|(5u<<21)|(5u<<27); /* 28 cycles pour IN0/IN1 ; 144 pour IN6/IN7/IN9 (rails) */
 ADC1->SMPR1=(7u<<12)|(5u<<15)|(7u<<21); /* IN14 (V_DET_HI_MON) : 480 cycles ; IN15 : 144 cycles ; IN17 (VREFINT) : 480 cycles (>= 10 us) */
 ADC1->SQR1=1u<<20;ADC1->SQR3=(0u<<0)|(1u<<5);
 ADC1->CR2=ADC_CR2_DMA|ADC_CR2_DDS|ADC_CR2_EXTEN_0|(6u<<24)|ADC_CR2_ADON;
 NVIC_SetPriority(DMA2_Stream0_IRQn,2);NVIC_EnableIRQ(DMA2_Stream0_IRQn);NVIC_SetPriority(ADC_IRQn,1);NVIC_EnableIRQ(ADC_IRQn);
 TIM2->PSC=0;TIM2->ARR=399;TIM2->CR2=TIM_CR2_MMS_1;TIM2->EGR=TIM_EGR_UG; /* TIM2 et DMA ne demarrent qu'a board_sampling_start(), apres l'initialisation du coeur */
}
void board_sampling_start(void){
 DMA2_Stream0->CR|=DMA_SxCR_EN;board_delay_us(10);TIM2->CR1=TIM_CR1_CEN;
}
static void capture_init(void){
 RCC->APB1ENR|=RCC_APB1ENR_TIM4EN;gpio_af(GPIOB,8,2);gpio_af(GPIOB,9,2);gpio_af(GPIOB,6,2);
 TIM4->PSC=79;TIM4->ARR=65535;TIM4->CCMR2=(1u<<0)|(1u<<8);
 /* CH1 = TR (rising edge, TI1, input filter fDTS/32 x8 = 3.2 us). */
 TIM4->CCMR1=(1u<<0)|(15u<<4);
 TIM4->CCER=TIM_CCER_CC1E|TIM_CCER_CC3E|TIM_CCER_CC3P|TIM_CCER_CC3NP|TIM_CCER_CC4E|TIM_CCER_CC4P|TIM_CCER_CC4NP;
 TIM4->DIER=TIM_DIER_CC1IE|TIM_DIER_CC3IE|TIM_DIER_CC4IE;TIM4->EGR=TIM_EGR_UG;TIM4->CR1=TIM_CR1_CEN;
 NVIC_SetPriority(TIM4_IRQn,0);NVIC_EnableIRQ(TIM4_IRQn);
}
static void uart_init(void){
#if FW_HOST_UART==1
 RCC->APB2ENR|=RCC_APB2ENR_USART1EN;gpio_af(GPIOA,9,7);gpio_af(GPIOA,10,7);HOST_USART->BRR=694u;
#else
 RCC->APB1ENR|=RCC_APB1ENR_USART2EN;gpio_af(GPIOA,2,7);gpio_af(GPIOA,3,7);HOST_USART->BRR=347u;
#endif
 HOST_USART->CR1=USART_CR1_UE|USART_CR1_TE|USART_CR1_RE|USART_CR1_RXNEIE;
 HOST_USART->CR3=USART_CR3_EIE;NVIC_SetPriority(HOST_IRQ,3);NVIC_EnableIRQ(HOST_IRQ);
}
bool board_init(void){
 RCC->AHB1ENR|=RCC_AHB1ENR_GPIOAEN|RCC_AHB1ENR_GPIOBEN|RCC_AHB1ENR_GPIOCEN|RCC_AHB1ENR_GPIODEN;__DSB();
 GPIOB->BSRR=((1u<<5)|(1u<<10)|(1u<<0))<<16;GPIOC->BSRR=(1u<<7)<<16;
 GPIOB->BSRR=1u<<12;GPIOC->BSRR=(1u<<8)|(1u<<9);GPIOA->BSRR=(1u<<4)<<16;
 gpio_mode(GPIOB,5,1,2);gpio_mode(GPIOB,10,1,2);gpio_mode(GPIOB,12,1,1);
 gpio_mode(GPIOC,7,1,2);gpio_mode(GPIOC,8,1,1);gpio_mode(GPIOC,9,1,1);
 GPIOC->BSRR=(1u<<10)<<16;gpio_mode(GPIOC,10,1,2); /* PA_PWR_REQ : bas, pull-down */
 gpio_mode(GPIOA,4,1,2);gpio_mode(GPIOB,0,1,2);
 gpio_mode(GPIOB,4,0,2);gpio_mode(GPIOC,0,0,2);gpio_mode(GPIOC,1,0,2);
 gpio_mode(GPIOC,2,0,0);gpio_mode(GPIOC,3,0,0);gpio_mode(GPIOC,6,0,0); /* OV_TRIP_MON, ARMED_MON, RF_PRESENT_MON: 47 kohm in series (R119, R125, R123); an internal pull-down (30-50 kohm) would divide the 3.3 V level to 1.3-1.7 V, below VIH */gpio_mode(GPIOA,8,0,2);
 gpio_mode(GPIOA,11,0,0);gpio_mode(GPIOA,12,0,0);gpio_mode(GPIOB,7,0,0);gpio_mode(GPIOC,11,0,0);gpio_mode(GPIOC,12,0,0);gpio_mode(GPIOD,2,0,0); /* conditions de CLEAR_N (R207-R211, R122) : entrees sans tirage, les sources ont leur propre rappel */
 if(!clock_init())return false;
 RCC->APB1ENR|=RCC_APB1ENR_TIM5EN;TIM5->PSC=79;TIM5->ARR=0xffffffffu;TIM5->EGR=TIM_EGR_UG;TIM5->CR1=TIM_CR1_CEN;
 NVIC_SetPriority(TIM5_IRQn,0);NVIC_EnableIRQ(TIM5_IRQn);
 RCC->APB2ENR|=RCC_APB2ENR_SYSCFGEN;SYSCFG->EXTICR[0]=(SYSCFG->EXTICR[0]&~0xff00u)|0x2200u;
 EXTI->IMR|=(1u<<2)|(1u<<3);EXTI->RTSR|=1u<<2;EXTI->FTSR|=1u<<3;EXTI->PR=(1u<<2)|(1u<<3);
 NVIC_SetPriority(EXTI2_IRQn,0);NVIC_EnableIRQ(EXTI2_IRQn);NVIC_SetPriority(EXTI3_IRQn,0);NVIC_EnableIRQ(EXTI3_IRQn);
 RCC->APB1ENR|=RCC_APB1ENR_SPI2EN;gpio_af(GPIOB,13,5);gpio_af(GPIOB,14,5);gpio_af(GPIOB,15,5);
 GPIOB->OSPEEDR=(GPIOB->OSPEEDR&~((3u<<26)|(3u<<28)|(3u<<30)))|((2u<<26)|(2u<<28)|(2u<<30));
 capture_init();adc_init();uart_init();
 IWDG->KR=0xccccu; /* Start first: this forces the LSI clock on, as in the ST initialization sequence. */
 IWDG->KR=0x5555u;IWDG->PR=3u;IWDG->RLR=63u;
 uint32_t t=board_now_us();while(IWDG->SR&(IWDG_SR_PVU|IWDG_SR_RVU)){if(board_now_us()-t>25000u)return false;}
 IWDG->KR=0xaaaau;
 return true;
}
uint32_t board_conditions(void){uint32_t a=GPIOA->IDR,b=GPIOB->IDR,c=GPIOC->IDR,d=GPIOD->IDR,r=0;
 if(a&(1u<<11))r|=FW_COND_PWR5;if(a&(1u<<12))r|=FW_COND_SUPPLY;if(b&(1u<<7))r|=FW_COND_WD;
 if(c&(1u<<12))r|=FW_COND_TRX;if(c&(1u<<11))r|=FW_COND_CONFIG;if(d&(1u<<2))r|=FW_COND_CLEAR_N;return r;
}
uint32_t board_inputs(void){uint32_t a=GPIOA->IDR,b=GPIOB->IDR,c=GPIOC->IDR,r=0;(void)a;
 if(c&(1u<<3))r|=I_ARMED;if(c&(1u<<2))r|=I_OV;if(c&(1u<<6))r|=I_RF_PRESENT;
 if(b&(1u<<8))r|=I_GATE_IN;if(b&(1u<<9))r|=I_GATE_OUT;if(c&(1u<<1))r|=I_RANGE1;if(c&1u)r|=I_RANGE2;return r;
}
uint32_t board_take_faults(void){uint32_t k=irq_lock(),f=kill_flags;irq_unlock(k);return f;}
bool board_clear_kill(void){uint32_t k=irq_lock();bool ok=!(board_inputs()&(I_OV|I_GATE_OUT|I_RF_PRESENT|I_GATE_IN))&&!permitting;if(ok)kill_flags=0;irq_unlock(k);return ok;}
void board_pa_power(bool on){GPIOC->BSRR=on?(1u<<10):((1u<<10)<<16);}
void board_set_duration(uint32_t us){shot_duration_us=us;}
void board_outputs(void *u,bool out,bool config){(void)u;uint32_t k=irq_lock();
 if(kill_flags){out=false;config=false;}
 if(out&&!permitting){TIM5->CCR1=board_now_us()+shot_duration_us;TIM5->SR=~TIM_SR_CC1IF;TIM5->DIER|=TIM_DIER_CC1IE;}
 if(!out){permitting=false;GPIOB->BSRR=(1u<<5)<<16;TIM5->DIER&=~TIM_DIER_CC1IE;}
 GPIOC->BSRR=config?(1u<<7):((1u<<7)<<16);
 if(out){permitting=true;GPIOB->BSRR=1u<<5;}irq_unlock(k);
}
void board_ranges(void *u,uint8_t r){(void)u;GPIOA->BSRR=(r&1)?(1u<<4):((1u<<4)<<16);GPIOB->BSRR=(r&2)?1u:(1u<<16);}
bool board_outputs_match(const fw_outputs *o){bool out=(GPIOB->ODR&(1u<<5))!=0,cfg=(GPIOC->ODR&(1u<<7))!=0;return out==o->out&&cfg==o->config_valid;}
bool board_deadline_stopped(void){uint32_t k=irq_lock();bool s=stop_event!=0;stop_event=0;irq_unlock(k);return s;}
void TIM5_IRQHandler(void){if(TIM5->SR&TIM_SR_CC1IF){TIM5->SR=~TIM_SR_CC1IF;permitting=false;GPIOB->BSRR=(1u<<5)<<16;GPIOC->BSRR=(1u<<7)<<16;TIM5->DIER&=~TIM_DIER_CC1IE;stop_event=1;}}
void EXTI2_IRQHandler(void){EXTI->PR=1u<<2;if(GPIOC->IDR&(1u<<2))board_emergency(F_HW_TRIP);}
void EXTI3_IRQHandler(void){EXTI->PR=1u<<3;if(permitting)board_emergency(F_ARM_LOST);}
/* MRI TR trigger: edges closer than TR_MIN_US are counted as rejected (noise); a full ring counts as dropped. */
#define TR_MIN_US 200u
#define TR_RING 16u
static volatile uint32_t tr_stamp[TR_RING],tr_interval[TR_RING],tr_head,tr_tail,tr_count,tr_last,tr_rejected,tr_dropped;
static void tr_edge(uint32_t stamp){
 if(tr_count&&(uint32_t)(stamp-tr_last)<TR_MIN_US){tr_rejected++;return;}
 uint32_t h=tr_head;if(((h+1u)%TR_RING)==tr_tail){tr_dropped++;return;}
 tr_stamp[h]=stamp;tr_interval[h]=tr_count?(uint32_t)(stamp-tr_last):0u;tr_head=(h+1u)%TR_RING;tr_last=stamp;tr_count++;
}
bool board_tr_pop(uint32_t *index,uint32_t *stamp_us,uint32_t *interval_us){
 uint32_t k=irq_lock();bool ok=tr_tail!=tr_head;
 if(ok){uint32_t t=tr_tail;*stamp_us=tr_stamp[t];*interval_us=tr_interval[t];tr_tail=(t+1u)%TR_RING;
  *index=tr_count-((tr_head+TR_RING-tr_tail)%TR_RING);}
 irq_unlock(k);return ok;
}
void board_tr_counts(uint32_t *rejected,uint32_t *dropped){uint32_t k=irq_lock();*rejected=tr_rejected;*dropped=tr_dropped;irq_unlock(k);}
void TIM4_IRQHandler(void){
 uint32_t sr=TIM4->SR;uint16_t cc4=0;
 /* Read only captures that were pending. CCR reads clear CCxIF; a later capture
    must remain pending for the next IRQ. Read overcapture flags after the data. */
 if(sr&TIM_SR_CC3IF)(void)TIM4->CCR3;
 if(sr&TIM_SR_CC4IF)cc4=(uint16_t)TIM4->CCR4;
 uint16_t counter=(uint16_t)TIM4->CNT;uint32_t now=board_now_us();
 if(sr&TIM_SR_CC1IF){uint16_t cc1=(uint16_t)TIM4->CCR1;tr_edge(now-(uint16_t)(counter-cc1));}
 if(TIM4->SR&TIM_SR_CC1OF){TIM4->SR=~TIM_SR_CC1OF;tr_dropped++;}
 uint32_t over=(sr|TIM4->SR)&(TIM_SR_CC3OF|TIM_SR_CC4OF);
 if(over){
  TIM4->SR=~over;
  /* The missed interval is unknown: inhibit and rebuild history. Keep the
     running total monotonic and resynchronize the level for recovery at idle. */
  if(gate_high)gate_total+=(uint32_t)(now-gate_rise);
  gate_high=(GPIOB->IDR&(1u<<9))!=0;gate_rise=now;
  board_emergency(F_CAPTURE);return;
 }
 if(sr&TIM_SR_CC4IF){
  uint32_t edge=now-(uint16_t)(counter-cc4);bool high=(GPIOB->IDR&(1u<<9))!=0;
  if(high==gate_high){board_emergency(F_CAPTURE);return;}
  gate_edges++;
  if(high){gate_rise=edge;gate_high=true;if(!permitting)board_emergency(F_GATE);}
  else{gate_total+=(uint32_t)(edge-gate_rise);gate_high=false;}
 }
}
void board_gate_snapshot(uint64_t *total,uint32_t *edges){uint32_t k=irq_lock();*total=gate_total;if(gate_high)*total+=(uint32_t)(board_now_us()-gate_rise);*edges=gate_edges;irq_unlock(k);}
void DMA2_Stream0_IRQHandler(void){uint32_t f=DMA2->LISR;DMA2->LIFCR=f&0x3du;
 if(f&(DMA_LISR_TEIF0|DMA_LISR_DMEIF0|DMA_LISR_FEIF0)){board_emergency(F_ADC_OVERRUN);return;}
 if(f&DMA_LISR_HTIF0){if(adc_ready[0]||adc_ready[1])board_emergency(F_ADC_OVERRUN);adc_stamp[0]=board_now_us();__DMB();adc_ready[0]=1;}
 if(f&DMA_LISR_TCIF0){if(adc_ready[0]||adc_ready[1])board_emergency(F_ADC_OVERRUN);adc_stamp[1]=board_now_us();__DMB();adc_ready[1]=1;}
}
void ADC_IRQHandler(void){if(ADC1->SR&ADC_SR_OVR){ADC1->SR&=~ADC_SR_OVR;board_emergency(F_ADC_OVERRUN);}}
bool board_adc_block(unsigned *half,const uint16_t **p,uint32_t *stamp){
 uint32_t k=irq_lock();unsigned h=adc_ready[0]?0:1;if(!adc_ready[h]){irq_unlock(k);return false;}
 *half=h;*stamp=adc_stamp[h];*p=(const uint16_t *)(uintptr_t)&adc_dma[h*FW_ADC_PAIRS_PER_BLOCK*2];__DMB();irq_unlock(k);return true;
}
/* Groupe injecte (declenchement logiciel) : IN15 (12 V), IN6 (6,5 V), IN7 (5 V), IN9 (3,3 V), puis IN14 (V_DET_HI_MON) et IN17 (VREFINT).
   Les declenchements du scan regulier perdus pendant ces ~60 us sont sans effet hors tir ; pas de lecture si Out est actif. */
static bool injected(uint32_t jsqr,uint16_t *dst,unsigned n){
 ADC1->SR&=~(ADC_SR_JEOC|ADC_SR_JSTRT);ADC1->JSQR=jsqr;ADC1->CR2|=ADC_CR2_JSWSTART;
 uint32_t t=board_now_us();while(!(ADC1->SR&ADC_SR_JEOC)){if(board_now_us()-t>200u)return false;}
 volatile uint32_t *jdr[4]={&ADC1->JDR1,&ADC1->JDR2,&ADC1->JDR3,&ADC1->JDR4};
 for(unsigned i=0;i<n;i++)dst[i]=(uint16_t)(*jdr[i]&0xfffu);
 ADC1->SR&=~(ADC_SR_JEOC|ADC_SR_JSTRT);return true;
}
bool board_rails_read(uint16_t raw[4],uint16_t *vdet_raw,uint16_t *vref_raw,uint16_t *vref_cal){
 if(permitting)return false;
 if(!injected((3u<<20)|(15u<<0)|(6u<<5)|(7u<<10)|(9u<<15),raw,4))return false;
 uint16_t v[2];if(!injected((1u<<20)|(14u<<10)|(17u<<15),v,2)||permitting)return false; /* JL=1 : JSQ3=IN14 -> JDR1, JSQ4=IN17 -> JDR2 */
 *vdet_raw=v[0];*vref_raw=v[1];*vref_cal=*(volatile const uint16_t *)0x1FFF7A2Au;return true;
}
void board_adc_done(unsigned h){__DMB();adc_ready[h]=0;}
static void uart_irq(void){uint32_t sr=HOST_USART->SR;
 if(sr&(USART_SR_ORE|USART_SR_FE|USART_SR_NE|USART_SR_PE)){(void)HOST_USART->DR;board_emergency(F_UART);return;}
 if(sr&USART_SR_RXNE){uint8_t b=(uint8_t)HOST_USART->DR;unsigned n=(rx_head+1)&(RX_SIZE-1);if(n==rx_tail){board_emergency(F_UART);}else{rx_ring[rx_head]=b;__DMB();rx_head=n;}}
 if((sr&USART_SR_TXE)&&(HOST_USART->CR1&USART_CR1_TXEIE)){if(tx_tail!=tx_head){HOST_USART->DR=tx_ring[tx_tail];tx_tail=(tx_tail+1)&(TX_SIZE-1);}else HOST_USART->CR1&=~USART_CR1_TXEIE;}
}
void USART1_IRQHandler(void){uart_irq();}void USART2_IRQHandler(void){uart_irq();}
bool board_uart_pop(uint8_t *b){if(rx_tail==rx_head)return false;*b=rx_ring[rx_tail];rx_tail=(rx_tail+1)&(RX_SIZE-1);return true;}
bool board_uart_write(const uint8_t *p,unsigned n){
 /* Main is the only producer. Publish the new head only after copying, so capture/deadline IRQs stay enabled. */
 unsigned head=tx_head,free=(tx_tail-head-1)&(TX_SIZE-1);if(n>free)return false;
 for(unsigned i=0;i<n;i++){tx_ring[head]=p[i];head=(head+1)&(TX_SIZE-1);}
 __DMB();uint32_t k=irq_lock();tx_head=head;HOST_USART->CR1|=USART_CR1_TXEIE;irq_unlock(k);return true;
}
unsigned board_uart_free(void){return (tx_tail-tx_head-1u)&(TX_SIZE-1u);}
static bool bus_prepare(void *u,unsigned mode,unsigned div){(void)u;
 if(!(GPIOB->ODR&(1u<<12))||!(GPIOC->ODR&(1u<<8))||!(GPIOC->ODR&(1u<<9)))return false;
 unsigned br=div==8?2:div==64?5:7;
 uint32_t t=board_now_us();while(SPI2->SR&SPI_SR_BSY){if(board_now_us()-t>100u)return false;}
 SPI2->CR1&=~SPI_CR1_SPE; /* Change clock mode only while disabled and both CS are high. */
 SPI2->CR1=SPI_CR1_MSTR|SPI_CR1_SSM|SPI_CR1_SSI|(br<<3)|(mode?SPI_CR1_CPHA:0);SPI2->CR2=0;SPI2->CR1|=SPI_CR1_SPE;return true;
}
static bool bus_transfer(void *u,const uint8_t *tx,uint8_t *rx,size_t n){(void)u;
 for(size_t i=0;i<n;i++){
  uint32_t t=board_now_us();while(!(SPI2->SR&SPI_SR_TXE)){if(board_now_us()-t>100u)return false;}
  *(volatile uint8_t *)&SPI2->DR=tx[i];t=board_now_us();while(!(SPI2->SR&SPI_SR_RXNE)){if(board_now_us()-t>100u)return false;}
  rx[i]=*(volatile uint8_t *)&SPI2->DR;
 }
 uint32_t t=board_now_us();while(SPI2->SR&SPI_SR_BSY){if(board_now_us()-t>100u)return false;}return true;
}
static void bus_select(void *u,unsigned d,bool active){(void)u;if(d==0)GPIOB->BSRR=active?((1u<<12)<<16):(1u<<12);else GPIOC->BSRR=active?((1u<<8)<<16):(1u<<8);}
static void bus_ldac(void *u,bool h){(void)u;GPIOC->BSRR=h?(1u<<9):((1u<<9)<<16);}
static void bus_delay(void *u,uint32_t us){(void)u;board_delay_us(us);}
static const fw_bus bus={bus_prepare,bus_transfer,bus_select,bus_ldac,bus_delay,NULL};
const fw_bus *board_bus(void){return &bus;}

/* ------------------------------------------------------------------------ */
/* Programmation du DAC en etapes (voir devices.h)                           */
/* ------------------------------------------------------------------------ */

static dac_job dac_programming;

void board_dac_start(void *u,const uint16_t codes[4]) {
 (void)u;
 dac80504_job_start(&dac_programming,codes);
}

fw_dac_status board_dac_step(void *u) {
 (void)u;
 dac_job_state state=dac80504_job_step(&bus,&dac_programming);
 if(state==DAC_JOB_DONE)return FW_DAC_DONE;
 if(state==DAC_JOB_FAILED)return FW_DAC_FAILED;
 return FW_DAC_BUSY; /* DAC_JOB_BUSY, et DAC_JOB_IDLE par prudence : on ne conclut pas a une reussite */
}

/* ------------------------------------------------------------------------ */
/* Garde de pile                                                             */
/* ------------------------------------------------------------------------ */

/*
 * La pile occupe le haut de la RAM et descend vers la fin des variables (_ebss).
 * Seize mots sentinelles sont poses juste au-dessus de _ebss : si la pile deborde,
 * elle les ecrase AVANT d'atteindre les variables, et board_stack_guard_ok() le voit.
 */
extern uint32_t _ebss;
#define STACK_GUARD_WORDS   16u
#define STACK_GUARD_PATTERN 0x5AFE57ACu

void board_stack_guard_arm(void) {
 uint32_t *guard=&_ebss;
 for(unsigned i=0;i<STACK_GUARD_WORDS;i++)guard[i]=STACK_GUARD_PATTERN;
}

bool board_stack_guard_ok(void) {
 const volatile uint32_t *guard=&_ebss;
 for(unsigned i=0;i<STACK_GUARD_WORDS;i++){
  if(guard[i]!=STACK_GUARD_PATTERN)return false;
 }
 return true;
}

/* ------------------------------------------------------------------------ */
/* Cause de la derniere reinitialisation                                     */
/* ------------------------------------------------------------------------ */

/*
 * Une mise sous tension normale n'est pas un evenement anormal. En revanche un
 * reset du watchdog (le programme s'est bloque), un reset logiciel ou un reset
 * de mode basse consommation signalent que le MCU a redemarre sans l'avoir demande.
 */
bool board_take_unexpected_reset(void) {
 const uint32_t unexpected=RCC_CSR_IWDGRSTF|RCC_CSR_WWDGRSTF|RCC_CSR_SFTRSTF|RCC_CSR_LPWRRSTF;
 uint32_t flags=RCC->CSR;
 RCC->CSR|=RCC_CSR_RMVF; /* efface les indicateurs pour le prochain demarrage */
 return (flags&unexpected)!=0;
}
void board_internal_watchdog_service(void){IWDG->KR=0xaaaau;}
void board_watchdog_service(void){
 if(kill_flags)return;
 /* This pulse is produced only after the main loop has checked fresh ADC, scheduler and safety state. */
 GPIOB->BSRR=1u<<10;board_delay_us(10);GPIOB->BSRR=(1u<<10)<<16;IWDG->KR=0xaaaau;
}
void HardFault_Handler(void){board_emergency(F_INTERNAL);for(;;){}}
void MemManage_Handler(void){HardFault_Handler();}void BusFault_Handler(void){HardFault_Handler();}void UsageFault_Handler(void){HardFault_Handler();}
void NMI_Handler(void){board_emergency(F_INTERNAL);for(;;){}}
