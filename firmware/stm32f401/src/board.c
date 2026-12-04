/*
 * Pilote materiel STM32F401RE (horloges, GPIO, ADC/DMA, TIM4/5, SPI2, UART, IWDG).
 *
 * Architecture des priorites NVIC (0 = plus haute priorite) :
 *   - 0 : TIM5 (echeance de tir), TIM4 (capture GATE/TR), EXTI2 (OV_TRIP), EXTI3 (ARMED)
 *   - 1 : ADC1 (overrun)
 *   - 2 : DMA2_Stream0 (blocs 500 us de l'ADC rapide)
 *   - 3 : USART hote (liaison serie PC)
 *
 * Toutes les interruptions critiques s'appuient sur `board_emergency()` qui
 * coupe immediatement Out, CONFIG_VALID et l'impulsion watchdog sans utiliser
 * ni FPU, ni SPI, ni UART.
 */

#include "board.h"

#include <stddef.h>
#include "stm32f401xe.h"

/* ============================================================================
 * 1. Configuration UART hote, horloges et constantes registres STM32F401
 * ============================================================================ */

#ifndef FW_HOST_UART
#define FW_HOST_UART 2
#endif

#if FW_HOST_UART == 1
#define HOST_USART      USART1
#define HOST_IRQ        USART1_IRQn
#define HOST_UART_BRR   694u /* APB2 = 80 MHz -> 80e6 / 115200 = 694,44 (115 274 baud) */
#else
#define HOST_USART      USART2
#define HOST_IRQ        USART2_IRQn
#define HOST_UART_BRR   347u /* APB1 = 40 MHz -> 40e6 / 115200 = 347,22 (115 274 baud) */
#endif

/* Horloge systeme : HSE bypass 8 MHz (MCO ST-LINK) -> PLL 80 MHz */
#define SYSCLK_HZ                  80000000u
#define CLOCK_WAIT_LOOPS           1000000u
#define PLL_M_DIV8                 8u        /* 8 MHz / 8 = 1 MHz (entree VCO)      */
#define PLL_N_MUL320               320u      /* 1 MHz x 320 = 320 MHz (VCO)         */
#define PLL_P_DIV4_CODE            1u        /* Code 01 = /4 -> 80 MHz SYSCLK       */
#define PLL_Q_DIV7                 7u        /* 320 MHz / 7 = 45,7 MHz              */
#define SCB_CPACR_FPU_FULL_ACCESS  (0xFu << 20)

/* Priorites d'interruption NVIC */
#define IRQ_PRIO_CRITICAL          0u /* TIM4, TIM5, EXTI2, EXTI3 */
#define IRQ_PRIO_ADC_OVR           1u /* ADC1 overrun             */
#define IRQ_PRIO_DMA               2u /* DMA2_Stream0 (ADC)       */
#define IRQ_PRIO_UART              3u /* USART1 / USART2          */

/* Codes generiques GPIO (MODER, PUPDR, OSPEEDR, AFR) */
#define GPIO_MODE_INPUT            0u
#define GPIO_MODE_OUTPUT           1u
#define GPIO_MODE_AF               2u
#define GPIO_MODE_ANALOG           3u
#define GPIO_PULL_NONE             0u
#define GPIO_PULL_UP               1u
#define GPIO_PULL_DOWN             2u
#define GPIO_SPEED_HIGH            2u
#define GPIO_AF_TIM4               2u
#define GPIO_AF_SPI2               5u
#define GPIO_AF_USART              7u
#define GPIO_PIN_MASK(pin)         (1u << (pin))
#define GPIO_BSRR_SET(pin)         (1u << (pin))
#define GPIO_BSRR_RESET(pin)       ((1u << (pin)) << 16)

/* Brochage STM32F401RE <-> carte de securite (voir schema KiCad) */
/* Sorties numeriques */
#define PIN_OUT                    5u  /* PB5  : permission de tir RF (Out)            */
#define PIN_CONFIG_VALID           7u  /* PC7  : configuration validee (CONFIG_VALID)  */
#define PIN_WD_PULSE               10u /* PB10 : impulsion watchdog materiel           */
#define PIN_PA_PWR_REQ             10u /* PC10 : contacteur secteur ampli (J14 pad 2)  */
#define PIN_RANGE1_CMD             4u  /* PA4  : commande relais gamme incidente (J1)  */
#define PIN_RANGE2_CMD             0u  /* PB0  : commande relais gamme reflechie (J2)  */
#define PIN_DAC_CS                 12u /* PB12 : chip select DAC80504 (actif bas)      */
#define PIN_ADC_CS                 8u  /* PC8  : chip select MCP3208 (actif bas)       */
#define PIN_DAC_LDAC               9u  /* PC9  : verrouillage synchrone LDAC (actif bas) */

/* Entrees numeriques de securite et retours de gammes */
#define PIN_RANGE2_FB              0u  /* PC0  : retour relais gamme reflechie         */
#define PIN_RANGE1_FB              1u  /* PC1  : retour relais gamme incidente         */
#define PIN_OV_TRIP                2u  /* PC2  : OV_TRIP_MON (47 kOhm R119, EXTI2 +)   */
#define PIN_ARMED                  3u  /* PC3  : ARMED_MON (47 kOhm R125, EXTI3 -)     */
#define PIN_RF_PRESENT             6u  /* PC6  : RF_PRESENT_MON (47 kOhm R123)         */
#define PIN_SPARE_PB4              4u  /* PB4  : entree reservee (pull-down)           */
#define PIN_SPARE_PA8              8u  /* PA8  : entree reservee (pull-down)           */

/* Entrees recopies des conditions de CLEAR_N (R207-R211, R122 : sans tirage interne) */
#define PIN_COND_PWR5              11u /* PA11 : PWR5_OK                               */
#define PIN_COND_SUPPLY            12u /* PA12 : HW_SUPPLY_OK                          */
#define PIN_COND_WD                7u  /* PB7  : WD_OK                                 */
#define PIN_COND_CONFIG            11u /* PC11 : CONFIG_OK                             */
#define PIN_COND_TRX               12u /* PC12 : TRX_CUT_OK                            */
#define PIN_COND_CLEAR_N           2u  /* PD2  : CLEAR_N                               */

/* Broches TIM4 (AF2), SPI2 (AF5), USART (AF7) et ADC1 (analogique) */
#define PIN_TR_IN                  6u  /* PB6  : TIM4_CH1 (declencheur IRM TR)         */
#define PIN_GATE_IN                8u  /* PB8  : TIM4_CH3 (GATE_IN)                    */
#define PIN_GATE_OUT               9u  /* PB9  : TIM4_CH4 (GATE_OUT)                   */
#define PIN_SPI2_SCK               13u /* PB13                                         */
#define PIN_SPI2_MISO              14u /* PB14                                         */
#define PIN_SPI2_MOSI              15u /* PB15                                         */
#define PIN_UART1_TX               9u  /* PA9                                          */
#define PIN_UART1_RX               10u /* PA10                                         */
#define PIN_UART2_TX               2u  /* PA2                                          */
#define PIN_UART2_RX               3u  /* PA3                                          */
#define PIN_ADC_FWD                0u  /* PA0  : ADC1_IN0 (ADL5511 incident)           */
#define PIN_ADC_REF                1u  /* PA1  : ADC1_IN1 (ADL5511 reflechi)           */
#define PIN_ADC_RAIL_6V5           6u  /* PA6  : ADC1_IN6 (rail 6,5 V)                 */
#define PIN_ADC_RAIL_5V            7u  /* PA7  : ADC1_IN7 (rail 5 V)                   */
#define PIN_ADC_RAIL_3V3           1u  /* PB1  : ADC1_IN9 (rail 3,3 V)                 */
#define PIN_ADC_VDET_HI            4u  /* PC4  : ADC1_IN14 (V_DET_HI_MON, R206/C208)   */
#define PIN_ADC_RAIL_12V           5u  /* PC5  : ADC1_IN15 (rail 12 V)                 */

/* EXTI2 (PC2) et EXTI3 (PC3) : selecteur port C = 0x2 dans SYSCFG_EXTICR1 */
#define EXTI2_3_PORT_MASK          0xFF00u
#define EXTI2_3_PORT_C             0x2200u

/* Timers (horloge timer APB1 = 2 x 40 MHz = 80 MHz) */
#define TIM_1US_PRESCALER          79u         /* 80 MHz / (79 + 1) = 1 MHz (1 us)     */
#define TIM5_MAX_AUTORELOAD        0xFFFFFFFFu /* Compteur 32 bits libre (~71,5 min)   */
#define TIM4_MAX_AUTORELOAD        65535u      /* Compteur 16 bits libre               */
#define TIM2_ADC_PRESCALER         0u
#define TIM2_ADC_ARR_200KHZ        399u        /* 80 MHz / (399 + 1) = 200 kHz (5 us)  */
#define TIM4_CC1_TI1               (1u << 0)   /* CC1S = 01 (entree TI1)               */
#define TIM4_CC1_FILTER_3P2US      (15u << 4)  /* IC1F = 1111 : fDTS/32 x 8 = 3,2 us   */
#define TIM4_CC3_TI3               (1u << 0)   /* CC3S = 01 (entree TI3)               */
#define TIM4_CC4_TI4               (1u << 8)   /* CC4S = 01 (entree TI4)               */

/* ADC1 + DMA2_Stream0 */
#define DMA2_STREAM0_ALL_FLAGS     0x3Du       /* FEIF0|DMEIF0|TEIF0|HTIF0|TCIF0       */
#define ADC_SMPR_28_CYCLES         2u          /* 1,4 us a 20 MHz (IN0, IN1 rapides)   */
#define ADC_SMPR_144_CYCLES        5u          /* 7,2 us a 20 MHz (rails)              */
#define ADC_SMPR_480_CYCLES        7u          /* 24 us a 20 MHz (V_DET_HI, VREFINT)   */
#define ADC_EXTSEL_TIM2_TRGO       (6u << 24)  /* Declencheur materiel TIM2 TRGO       */
#define ADC_12BIT_MASK             0x0FFFu
#define ADC_INJECTED_TIMEOUT_US    200u
#define ADC_DMA_SETTLE_DELAY_US    10u
#define STM32_VREFINT_CAL_ADDR     0x1FFF7A2Au /* Calibration usine VREFINT a 3,3 V    */

/* Sequences injectees ADC1 (voir RM0368 : JL = N - 1, demarre a JSQ(4 - JL)) */
#define ADC_JSQR_RAILS_4CH         ((3u << 20) | (15u << 0) | (6u << 5) | (7u << 10) | (9u << 15))
#define ADC_JSQR_VDET_VREF_2CH     ((1u << 20) | (14u << 10) | (17u << 15))
#define ADC_JSQR_RAIL_3V3_1CH      (9u << 15)

/*
 * Presence du +3,3 V de la carte, lu sur PB1 (pont 1/2) avec VDDA = 3,3 V environ :
 * 1737 pts = 2,8 V (mise en service), 1551 pts = 2,5 V (retrait).
 */
#define IO_RAIL_ON_RAW             1737u
#define IO_RAIL_OFF_RAW            1551u
#define IO_RAIL_PERIOD_US          100000u
#define IO_ADC_STABILISATION_US    10u

/* Watchdog interne IWDG (LSI ~32 kHz / 32 = 1 kHz ; RLR=63 -> ~64 ms) */
#define IWDG_KEY_START             0xCCCCu
#define IWDG_KEY_UNLOCK            0x5555u
#define IWDG_KEY_RELOAD            0xAAAAu
#define IWDG_PRESCALER_DIV32       3u
#define IWDG_RELOAD_64MS           63u
#define IWDG_SYNC_TIMEOUT_US       25000u
#define WD_EXT_PULSE_WIDTH_US      10u

/* SPI2 (horloge APB1 = 40 MHz) */
#define SPI2_BR_DIV8               2u  /* 5 MHz   : DAC80504 */
#define SPI2_BR_DIV64              5u  /* 625 kHz : MCP3208  */
#define SPI2_BR_DIV256             7u  /* 156 kHz : repli    */
#define SPI2_DIV_DAC               8u
#define SPI2_DIV_ADC               64u
#define SPI2_TIMEOUT_US            100u

/* Tampons circulaires UART et file d'evenements TR (puissances de 2) */
#define UART_RX_RING_SIZE          512u
#define UART_TX_RING_SIZE          1024u
#define TR_MIN_INTERVAL_US         200u /* Fronts plus proches = bruit rejete */
#define TR_RING_SIZE               16u

/* Garde de pile (16 mots sentinelles places juste au-dessus de `_ebss`) */
#define STACK_GUARD_WORDS          16u
#define STACK_GUARD_PATTERN        0x5AFE57ACu

/* ============================================================================
 * 2. Etat statique partage avec les interruptions
 * ============================================================================ */

uint32_t SystemCoreClock = SYSCLK_HZ;

static volatile uint32_t kill_flags;
static volatile uint32_t stop_event;
static volatile bool permitting;
static bool io_powered;          /* Les sorties vers la carte sont actives          */
static uint32_t io_checked_us;
static uint32_t shot_duration_us;

/* Double tampon DMA circulaire : 2 moities de 100 paires (FWD, REF). */
static volatile uint16_t adc_dma[FW_ADC_PAIRS_PER_BLOCK * 4u];
static volatile uint8_t adc_ready[2];
static volatile uint32_t adc_stamp[2];

/* Mesure materielle du temps de GATE (TIM4_CH4 / PB9). */
static volatile uint64_t gate_total;
static volatile uint32_t gate_rise;
static volatile uint32_t gate_edges;
static volatile bool gate_high;

/* File circulaire du declencheur IRM TR (TIM4_CH1 / PB6). */
static volatile uint32_t tr_stamp[TR_RING_SIZE];
static volatile uint32_t tr_interval[TR_RING_SIZE];
static volatile uint32_t tr_head;
static volatile uint32_t tr_tail;
static volatile uint32_t tr_count;
static volatile uint32_t tr_last;
static volatile uint32_t tr_rejected;
static volatile uint32_t tr_dropped;

/* Anneaux RX/TX UART. */
static uint8_t rx_ring[UART_RX_RING_SIZE];
static uint8_t tx_ring[UART_TX_RING_SIZE];
static volatile unsigned rx_head;
static volatile unsigned rx_tail;
static volatile unsigned tx_head;
static volatile unsigned tx_tail;

/* Etat de la programmation asynchrone du DAC80504. */
static dac_job dac_programming;

/* Symbole de fin de section BSS fourni par le script de liaison `stm32f401re.ld`. */
extern uint32_t _ebss;

/* ============================================================================
 * 3. Primitives bas niveau (sections critiques, demarrage CMSIS, GPIO, temps)
 * ============================================================================ */

static uint32_t irq_lock(void)
{
    const uint32_t primask = __get_PRIMASK();
    __disable_irq();
    return primask;
}

static void irq_unlock(uint32_t primask)
{
    __set_PRIMASK(primask);
}

void SystemInit(void)
{
    /* Active la FPU Cortex-M4F (CP10/CP11) et place la table des vecteurs en flash. */
    SCB->CPACR |= SCB_CPACR_FPU_FULL_ACCESS;
    SCB->VTOR   = FLASH_BASE;
    __DSB();
    __ISB();
}

void __libc_init_array(void)
{
    /* Aucun constructeur C++ en firmware C freestanding. */
}

static void gpio_mode(GPIO_TypeDef *port, unsigned pin, unsigned mode, unsigned pull)
{
    const unsigned shift = pin * 2u;
    port->MODER = (port->MODER & ~(3u << shift)) | (mode << shift);
    port->PUPDR = (port->PUPDR & ~(3u << shift)) | (pull << shift);
}

static void gpio_af(GPIO_TypeDef *port, unsigned pin, unsigned af)
{
    const unsigned reg_idx = pin / 8u;
    const unsigned shift   = (pin % 8u) * 4u;
    port->AFR[reg_idx] = (port->AFR[reg_idx] & ~(0xFu << shift)) | (af << shift);
    gpio_mode(port, pin, GPIO_MODE_AF, GPIO_PULL_NONE);
}

uint32_t board_now_us(void)
{
    return TIM5->CNT;
}

void board_delay_us(uint32_t microseconds)
{
    const uint32_t start = board_now_us();
    while ((uint32_t)(board_now_us() - start) < microseconds) {
        __NOP();
    }
}

void board_emergency(uint32_t fault_bits)
{
    /*
     * Chemin d'urgence callable depuis HardFault et les IRQ de priorite 0 :
     * coupe immediatement Out, CONFIG_VALID et le signal watchdog sans FPU/SPI/UART.
     */
    GPIOB->BSRR = GPIO_BSRR_RESET(PIN_OUT);
    GPIOC->BSRR = GPIO_BSRR_RESET(PIN_CONFIG_VALID);
    GPIOB->BSRR = GPIO_BSRR_RESET(PIN_WD_PULSE);
    permitting  = false;
    TIM5->DIER &= ~TIM_DIER_CC1IE;
    kill_flags |= fault_bits;
}

/* ============================================================================
 * 4. Initialisation des peripheriques (horloges, GPIO, ADC, TIM4, UART, IWDG)
 * ============================================================================ */

static bool wait_register_flag(volatile uint32_t *reg, uint32_t mask, uint32_t expected)
{
    unsigned loops = CLOCK_WAIT_LOOPS;
    while (((*reg) & mask) != expected && --loops > 0u) {
        /* Attente bornee de stabilisation d'horloge. */
    }
    return loops != 0u;
}

/*
 * Configure SYSCLK a 80 MHz a partir du MCO 8 MHz du ST-LINK (HSE bypass).
 * Aucun repli silencieux sur HSI : la precision d'horloge garantit la dose.
 */
static bool clock_init(void)
{
    RCC->CR |= RCC_CR_HSION;
    if (!wait_register_flag(&RCC->CR, RCC_CR_HSIRDY, RCC_CR_HSIRDY)) {
        return false;
    }

    RCC->CFGR = 0u;
    RCC->CR  &= ~RCC_CR_PLLON;
    if (!wait_register_flag(&RCC->CR, RCC_CR_PLLRDY, 0u)) {
        return false;
    }

    FLASH->ACR   = FLASH_ACR_ICEN | FLASH_ACR_DCEN | FLASH_ACR_PRFTEN | FLASH_ACR_LATENCY_2WS;
    RCC->APB1ENR |= RCC_APB1ENR_PWREN;
    PWR->CR      = (PWR->CR & ~PWR_CR_VOS) | PWR_CR_VOS_1; /* Scale 2 : jusqu'a 84 MHz */
    (void)PWR->CR;

    RCC->CR &= ~RCC_CR_HSEON;
    if (!wait_register_flag(&RCC->CR, RCC_CR_HSERDY, 0u)) {
        return false;
    }

    RCC->CR |= RCC_CR_HSEBYP | RCC_CR_HSEON;
    if (!wait_register_flag(&RCC->CR, RCC_CR_HSERDY, RCC_CR_HSERDY)) {
        return false;
    }

    RCC->PLLCFGR = PLL_M_DIV8
                 | (PLL_N_MUL320 << 6)
                 | (PLL_P_DIV4_CODE << 16)
                 | (PLL_Q_DIV7 << 24)
                 | RCC_PLLCFGR_PLLSRC_HSE;
    RCC->CFGR    = RCC_CFGR_PPRE1_DIV2; /* APB1 = 40 MHz, APB2 = 80 MHz */

    RCC->CR |= RCC_CR_PLLON;
    if (!wait_register_flag(&RCC->CR, RCC_CR_PLLRDY, RCC_CR_PLLRDY)) {
        return false;
    }
    if (!wait_register_flag(&PWR->CSR, PWR_CSR_VOSRDY, PWR_CSR_VOSRDY)) {
        return false;
    }

    RCC->CFGR |= RCC_CFGR_SW_PLL;
    if (!wait_register_flag(&RCC->CFGR, RCC_CFGR_SWS, RCC_CFGR_SWS_PLL)) {
        return false;
    }

    RCC->CR |= RCC_CR_CSSON; /* Clock Security System actif sur HSE */
    return true;
}

static bool adc_read_injected(uint32_t jsqr, uint16_t *dst, unsigned count);

static void gpio_init_safe_defaults(void)
{
    RCC->AHB1ENR |= RCC_AHB1ENR_GPIOAEN | RCC_AHB1ENR_GPIOBEN
                  | RCC_AHB1ENR_GPIOCEN | RCC_AHB1ENR_GPIODEN;
    __DSB();

    /* Etat de repos sur AVANT d'activer les broches en sortie. */
    GPIOB->BSRR = GPIO_BSRR_RESET(PIN_OUT) | GPIO_BSRR_RESET(PIN_WD_PULSE) | GPIO_BSRR_RESET(PIN_RANGE2_CMD);
    GPIOC->BSRR = GPIO_BSRR_RESET(PIN_CONFIG_VALID) | GPIO_BSRR_RESET(PIN_PA_PWR_REQ);
    GPIOA->BSRR = GPIO_BSRR_RESET(PIN_RANGE1_CMD);

    /* Chip-selects SPI et LDAC a l'etat inactif (haut). */
    GPIOB->BSRR = GPIO_BSRR_SET(PIN_DAC_CS);
    GPIOC->BSRR = GPIO_BSRR_SET(PIN_ADC_CS) | GPIO_BSRR_SET(PIN_DAC_LDAC);

    /* Sorties numeriques */
    gpio_mode(GPIOB, PIN_OUT,          GPIO_MODE_OUTPUT, GPIO_PULL_DOWN);
    gpio_mode(GPIOB, PIN_WD_PULSE,     GPIO_MODE_INPUT,  GPIO_PULL_NONE);
    gpio_mode(GPIOB, PIN_DAC_CS,       GPIO_MODE_INPUT,  GPIO_PULL_NONE);
    gpio_mode(GPIOC, PIN_CONFIG_VALID, GPIO_MODE_OUTPUT, GPIO_PULL_DOWN);
    gpio_mode(GPIOC, PIN_ADC_CS,       GPIO_MODE_INPUT,  GPIO_PULL_NONE);
    gpio_mode(GPIOC, PIN_DAC_LDAC,     GPIO_MODE_INPUT,  GPIO_PULL_NONE);
    gpio_mode(GPIOC, PIN_PA_PWR_REQ,   GPIO_MODE_OUTPUT, GPIO_PULL_DOWN);
    gpio_mode(GPIOA, PIN_RANGE1_CMD,   GPIO_MODE_OUTPUT, GPIO_PULL_DOWN);
    gpio_mode(GPIOB, PIN_RANGE2_CMD,   GPIO_MODE_OUTPUT, GPIO_PULL_DOWN);

    /* Entrees avec tirage interne */
    gpio_mode(GPIOB, PIN_SPARE_PB4,    GPIO_MODE_INPUT,  GPIO_PULL_DOWN);
    gpio_mode(GPIOC, PIN_RANGE2_FB,    GPIO_MODE_INPUT,  GPIO_PULL_DOWN);
    gpio_mode(GPIOC, PIN_RANGE1_FB,    GPIO_MODE_INPUT,  GPIO_PULL_DOWN);
    gpio_mode(GPIOA, PIN_SPARE_PA8,    GPIO_MODE_INPUT,  GPIO_PULL_DOWN);

    /*
     * OV_TRIP_MON, ARMED_MON, RF_PRESENT_MON : resistance serie 47 kOhm
     * (R119, R125, R123). Un pull-down interne (30-50 kOhm) diviserait le
     * signal 3,3 V a 1,3-1,7 V (sous VIH) -> entree haute impedance obligatoire.
     */
    gpio_mode(GPIOC, PIN_OV_TRIP,      GPIO_MODE_INPUT,  GPIO_PULL_NONE);
    gpio_mode(GPIOC, PIN_ARMED,        GPIO_MODE_INPUT,  GPIO_PULL_NONE);
    gpio_mode(GPIOC, PIN_RF_PRESENT,   GPIO_MODE_INPUT,  GPIO_PULL_NONE);

    /* Recopies des conditions CLEAR_N (R207-R211, R122) : sans tirage interne. */
    gpio_mode(GPIOA, PIN_COND_PWR5,    GPIO_MODE_INPUT,  GPIO_PULL_NONE);
    gpio_mode(GPIOA, PIN_COND_SUPPLY,  GPIO_MODE_INPUT,  GPIO_PULL_NONE);
    gpio_mode(GPIOB, PIN_COND_WD,      GPIO_MODE_INPUT,  GPIO_PULL_NONE);
    gpio_mode(GPIOC, PIN_COND_CONFIG,  GPIO_MODE_INPUT,  GPIO_PULL_NONE);
    gpio_mode(GPIOC, PIN_COND_TRX,     GPIO_MODE_INPUT,  GPIO_PULL_NONE);
    gpio_mode(GPIOD, PIN_COND_CLEAR_N, GPIO_MODE_INPUT,  GPIO_PULL_NONE);
}

static void adc_init(void)
{
    RCC->AHB1ENR |= RCC_AHB1ENR_DMA2EN;
    RCC->APB2ENR |= RCC_APB2ENR_ADC1EN;
    RCC->APB1ENR |= RCC_APB1ENR_TIM2EN;

    /* Broches analogiques : RMS rapide (PA0/PA1), 4 rails, V_DET_HI_MON (PC4). */
    gpio_mode(GPIOA, PIN_ADC_FWD,      GPIO_MODE_ANALOG, GPIO_PULL_NONE);
    gpio_mode(GPIOA, PIN_ADC_REF,      GPIO_MODE_ANALOG, GPIO_PULL_NONE);
    gpio_mode(GPIOA, PIN_ADC_RAIL_6V5, GPIO_MODE_ANALOG, GPIO_PULL_NONE);
    gpio_mode(GPIOA, PIN_ADC_RAIL_5V,  GPIO_MODE_ANALOG, GPIO_PULL_NONE);
    gpio_mode(GPIOB, PIN_ADC_RAIL_3V3, GPIO_MODE_ANALOG, GPIO_PULL_NONE);
    gpio_mode(GPIOC, PIN_ADC_RAIL_12V, GPIO_MODE_ANALOG, GPIO_PULL_NONE);
    gpio_mode(GPIOC, PIN_ADC_VDET_HI,  GPIO_MODE_ANALOG, GPIO_PULL_NONE);

    /* Configuration DMA2_Stream0 en mode circulaire (demi-tampon + tampon complet). */
    DMA2_Stream0->CR = 0u;
    while ((DMA2_Stream0->CR & DMA_SxCR_EN) != 0u) {
        /* Attente arret effectif du flux DMA. */
    }
    DMA2->LIFCR        = DMA2_STREAM0_ALL_FLAGS;
    DMA2_Stream0->PAR  = (uint32_t)(uintptr_t)&ADC1->DR;
    DMA2_Stream0->M0AR = (uint32_t)(uintptr_t)adc_dma;
    DMA2_Stream0->NDTR = FW_ADC_PAIRS_PER_BLOCK * 4u;
    DMA2_Stream0->FCR  = 0u;
    DMA2_Stream0->CR   = DMA_SxCR_MINC | DMA_SxCR_CIRC
                       | DMA_SxCR_PSIZE_0 | DMA_SxCR_MSIZE_0
                       | DMA_SxCR_HTIE | DMA_SxCR_TCIE | DMA_SxCR_TEIE | DMA_SxCR_DMEIE
                       | DMA_SxCR_PL_1;

    /* ADC1 : horloge PCLK2/4 = 20 MHz, VREFINT active, scan IN0 + IN1 sur TIM2_TRGO. */
    ADC->CCR   = ADC_CCR_ADCPRE_0 | ADC_CCR_TSVREFE;
    ADC1->CR1  = ADC_CR1_SCAN | ADC_CR1_OVRIE;
    ADC1->SMPR2 = (ADC_SMPR_28_CYCLES  << 0)  /* IN0 : FWD RMS  */
                | (ADC_SMPR_28_CYCLES  << 3)  /* IN1 : REF RMS  */
                | (ADC_SMPR_144_CYCLES << 18) /* IN6 : 6,5 V    */
                | (ADC_SMPR_144_CYCLES << 21) /* IN7 : 5 V      */
                | (ADC_SMPR_144_CYCLES << 27);/* IN9 : 3,3 V    */
    ADC1->SMPR1 = (ADC_SMPR_480_CYCLES << 12) /* IN14 : V_DET_HI_MON */
                | (ADC_SMPR_144_CYCLES << 15) /* IN15 : 12 V         */
                | (ADC_SMPR_480_CYCLES << 21);/* IN17 : VREFINT (>= 10 us) */
    ADC1->SQR1 = 1u << 20;                    /* 2 conversions regulieres */
    ADC1->SQR3 = (0u << 0) | (1u << 5);       /* SQ1 = IN0, SQ2 = IN1     */
    ADC1->CR2  = ADC_CR2_DMA | ADC_CR2_DDS | ADC_CR2_EXTEN_0
               | ADC_EXTSEL_TIM2_TRGO | ADC_CR2_ADON;

    NVIC_SetPriority(DMA2_Stream0_IRQn, IRQ_PRIO_DMA);
    NVIC_EnableIRQ(DMA2_Stream0_IRQn);
    NVIC_SetPriority(ADC_IRQn, IRQ_PRIO_ADC_OVR);
    NVIC_EnableIRQ(ADC_IRQn);

    /* TIM2 : cadenceur 200 kHz (5 us) demarre plus tard par board_sampling_start(). */
    TIM2->PSC = TIM2_ADC_PRESCALER;
    TIM2->ARR = TIM2_ADC_ARR_200KHZ;
    TIM2->CR2 = TIM_CR2_MMS_1; /* TRGO sur evenement Update */
    TIM2->EGR = TIM_EGR_UG;
}

void board_sampling_start(void)
{
    DMA2_Stream0->CR |= DMA_SxCR_EN;
    board_delay_us(ADC_DMA_SETTLE_DELAY_US);
    TIM2->CR1 = TIM_CR1_CEN;
}

static void capture_init(void)
{
    RCC->APB1ENR |= RCC_APB1ENR_TIM4EN;
    gpio_af(GPIOB, PIN_GATE_IN,  GPIO_AF_TIM4);
    gpio_af(GPIOB, PIN_GATE_OUT, GPIO_AF_TIM4);
    gpio_af(GPIOB, PIN_TR_IN,    GPIO_AF_TIM4);

    TIM4->PSC   = TIM_1US_PRESCALER;
    TIM4->ARR   = TIM4_MAX_AUTORELOAD;
    TIM4->CCMR1 = TIM4_CC1_TI1 | TIM4_CC1_FILTER_3P2US;
    TIM4->CCMR2 = TIM4_CC3_TI3 | TIM4_CC4_TI4;
    TIM4->CCER  = TIM_CCER_CC1E
                | TIM_CCER_CC3E | TIM_CCER_CC3P | TIM_CCER_CC3NP
                | TIM_CCER_CC4E | TIM_CCER_CC4P | TIM_CCER_CC4NP;
    TIM4->DIER  = TIM_DIER_CC1IE | TIM_DIER_CC3IE | TIM_DIER_CC4IE;
    TIM4->EGR   = TIM_EGR_UG;
    TIM4->CR1   = TIM_CR1_CEN;

    NVIC_SetPriority(TIM4_IRQn, IRQ_PRIO_CRITICAL);
    NVIC_EnableIRQ(TIM4_IRQn);
}

static void uart_init(void)
{
#if FW_HOST_UART == 1
    RCC->APB2ENR |= RCC_APB2ENR_USART1EN;
    gpio_af(GPIOA, PIN_UART1_TX, GPIO_AF_USART);
    gpio_af(GPIOA, PIN_UART1_RX, GPIO_AF_USART);
#else
    RCC->APB1ENR |= RCC_APB1ENR_USART2EN;
    gpio_af(GPIOA, PIN_UART2_TX, GPIO_AF_USART);
    gpio_af(GPIOA, PIN_UART2_RX, GPIO_AF_USART);
#endif

    HOST_USART->BRR = HOST_UART_BRR;
    HOST_USART->CR1 = USART_CR1_UE | USART_CR1_TE | USART_CR1_RE | USART_CR1_RXNEIE;
    HOST_USART->CR3 = USART_CR3_EIE;

    NVIC_SetPriority(HOST_IRQ, IRQ_PRIO_UART);
    NVIC_EnableIRQ(HOST_IRQ);
}

static bool iwdg_init(void)
{
    /* Demarrer en premier force l'oscillateur LSI (sequence officielle ST). */
    IWDG->KR  = IWDG_KEY_START;
    IWDG->KR  = IWDG_KEY_UNLOCK;
    IWDG->PR  = IWDG_PRESCALER_DIV32;
    IWDG->RLR = IWDG_RELOAD_64MS;

    const uint32_t start = board_now_us();
    while ((IWDG->SR & (IWDG_SR_PVU | IWDG_SR_RVU)) != 0u) {
        if ((uint32_t)(board_now_us() - start) > IWDG_SYNC_TIMEOUT_US) {
            return false;
        }
    }

    IWDG->KR = IWDG_KEY_RELOAD;
    return true;
}

static void io_set(bool powered)
{
    if (powered) {
        gpio_mode(GPIOB, PIN_WD_PULSE, GPIO_MODE_OUTPUT, GPIO_PULL_DOWN);
        gpio_mode(GPIOB, PIN_DAC_CS,   GPIO_MODE_OUTPUT, GPIO_PULL_UP);
        gpio_mode(GPIOC, PIN_ADC_CS,   GPIO_MODE_OUTPUT, GPIO_PULL_UP);
        gpio_mode(GPIOC, PIN_DAC_LDAC, GPIO_MODE_OUTPUT, GPIO_PULL_UP);
        gpio_af(GPIOB, PIN_SPI2_SCK,  GPIO_AF_SPI2);
        gpio_af(GPIOB, PIN_SPI2_MISO, GPIO_AF_SPI2);
        gpio_af(GPIOB, PIN_SPI2_MOSI, GPIO_AF_SPI2);
    } else {
        gpio_mode(GPIOB, PIN_SPI2_SCK,  GPIO_MODE_INPUT, GPIO_PULL_NONE);
        gpio_mode(GPIOB, PIN_SPI2_MISO, GPIO_MODE_INPUT, GPIO_PULL_NONE);
        gpio_mode(GPIOB, PIN_SPI2_MOSI, GPIO_MODE_INPUT, GPIO_PULL_NONE);
        gpio_mode(GPIOB, PIN_WD_PULSE,  GPIO_MODE_INPUT, GPIO_PULL_NONE);
        gpio_mode(GPIOB, PIN_DAC_CS,    GPIO_MODE_INPUT, GPIO_PULL_NONE);
        gpio_mode(GPIOC, PIN_ADC_CS,    GPIO_MODE_INPUT, GPIO_PULL_NONE);
        gpio_mode(GPIOC, PIN_DAC_LDAC,  GPIO_MODE_INPUT, GPIO_PULL_NONE);
    }
    io_powered = powered;
}

void board_io_service(void)
{
    const uint32_t now = board_now_us();
    uint16_t raw;

    /* Jamais en tir : la conversion injectee retarde l'acquisition rapide. */
    if (permitting || (uint32_t)(now - io_checked_us) < IO_RAIL_PERIOD_US) {
        return;
    }
    io_checked_us = now;
    if (!adc_read_injected(ADC_JSQR_RAIL_3V3_1CH, &raw, 1u)) {
        raw = 0u;
    }
    if (!io_powered && raw >= IO_RAIL_ON_RAW) {
        io_set(true);
    } else if (io_powered && raw < IO_RAIL_OFF_RAW) {
        io_set(false);
    }
}

bool board_init(void)
{
    gpio_init_safe_defaults();

    if (!clock_init()) {
        return false;
    }

    /* TIM5 : base de temps 32 bits (1 us) + comparateur materiel CC1 (fin de tir). */
    RCC->APB1ENR |= RCC_APB1ENR_TIM5EN;
    TIM5->PSC = TIM_1US_PRESCALER;
    TIM5->ARR = TIM5_MAX_AUTORELOAD;
    TIM5->EGR = TIM_EGR_UG;
    TIM5->CR1 = TIM_CR1_CEN;
    NVIC_SetPriority(TIM5_IRQn, IRQ_PRIO_CRITICAL);
    NVIC_EnableIRQ(TIM5_IRQn);

    /* EXTI2 (PC2 = OV_TRIP montant) et EXTI3 (PC3 = ARMED descendant). */
    RCC->APB2ENR    |= RCC_APB2ENR_SYSCFGEN;
    SYSCFG->EXTICR[0] = (SYSCFG->EXTICR[0] & ~EXTI2_3_PORT_MASK) | EXTI2_3_PORT_C;
    EXTI->IMR       |= GPIO_PIN_MASK(PIN_OV_TRIP) | GPIO_PIN_MASK(PIN_ARMED);
    EXTI->RTSR      |= GPIO_PIN_MASK(PIN_OV_TRIP);
    EXTI->FTSR      |= GPIO_PIN_MASK(PIN_ARMED);
    EXTI->PR         = GPIO_PIN_MASK(PIN_OV_TRIP) | GPIO_PIN_MASK(PIN_ARMED);
    NVIC_SetPriority(EXTI2_IRQn, IRQ_PRIO_CRITICAL);
    NVIC_EnableIRQ(EXTI2_IRQn);
    NVIC_SetPriority(EXTI3_IRQn, IRQ_PRIO_CRITICAL);
    NVIC_EnableIRQ(EXTI3_IRQn);

    /* SPI2 (DAC80504 + MCP3208) : PB13 SCK, PB14 MISO, PB15 MOSI en haute vitesse. */
    RCC->APB1ENR |= RCC_APB1ENR_SPI2EN;
    const uint32_t spi_speed_mask = (3u << (PIN_SPI2_SCK * 2u))
                                  | (3u << (PIN_SPI2_MISO * 2u))
                                  | (3u << (PIN_SPI2_MOSI * 2u));
    const uint32_t spi_speed_val  = (GPIO_SPEED_HIGH << (PIN_SPI2_SCK * 2u))
                                  | (GPIO_SPEED_HIGH << (PIN_SPI2_MISO * 2u))
                                  | (GPIO_SPEED_HIGH << (PIN_SPI2_MOSI * 2u));
    GPIOB->OSPEEDR = (GPIOB->OSPEEDR & ~spi_speed_mask) | spi_speed_val;

    capture_init();
    adc_init();
    board_delay_us(IO_ADC_STABILISATION_US);
    io_checked_us = board_now_us() - IO_RAIL_PERIOD_US;
    board_io_service();
    uart_init();

    return iwdg_init();
}

/* ============================================================================
 * 5. Lecture des entrees et pilotage des sorties de securite
 * ============================================================================ */

uint32_t board_conditions(void)
{
    const uint32_t a = GPIOA->IDR;
    const uint32_t b = GPIOB->IDR;
    const uint32_t c = GPIOC->IDR;
    const uint32_t d = GPIOD->IDR;
    uint32_t mask    = 0u;

    if ((a & GPIO_PIN_MASK(PIN_COND_PWR5))    != 0u) { mask |= FW_COND_PWR5;    }
    if ((a & GPIO_PIN_MASK(PIN_COND_SUPPLY))  != 0u) { mask |= FW_COND_SUPPLY;  }
    if ((b & GPIO_PIN_MASK(PIN_COND_WD))      != 0u) { mask |= FW_COND_WD;      }
    if ((c & GPIO_PIN_MASK(PIN_COND_TRX))     != 0u) { mask |= FW_COND_TRX;     }
    if ((c & GPIO_PIN_MASK(PIN_COND_CONFIG))  != 0u) { mask |= FW_COND_CONFIG;  }
    if ((d & GPIO_PIN_MASK(PIN_COND_CLEAR_N)) != 0u) { mask |= FW_COND_CLEAR_N; }
    return mask;
}

uint32_t board_inputs(void)
{
    const uint32_t b = GPIOB->IDR;
    const uint32_t c = GPIOC->IDR;
    uint32_t mask    = 0u;

    if ((c & GPIO_PIN_MASK(PIN_ARMED))      != 0u) { mask |= I_ARMED;      }
    if ((c & GPIO_PIN_MASK(PIN_OV_TRIP))    != 0u) { mask |= I_OV;         }
    if ((c & GPIO_PIN_MASK(PIN_RF_PRESENT)) != 0u) { mask |= I_RF_PRESENT; }
    if ((b & GPIO_PIN_MASK(PIN_GATE_IN))    != 0u) { mask |= I_GATE_IN;    }
    if ((b & GPIO_PIN_MASK(PIN_GATE_OUT))   != 0u) { mask |= I_GATE_OUT;   }
    if ((c & GPIO_PIN_MASK(PIN_RANGE1_FB))  != 0u) { mask |= I_RANGE1;     }
    if ((c & GPIO_PIN_MASK(PIN_RANGE2_FB))  != 0u) { mask |= I_RANGE2;     }
    return mask;
}

uint32_t board_take_faults(void)
{
    const uint32_t key   = irq_lock();
    const uint32_t flags = kill_flags;
    irq_unlock(key);
    return flags;
}

bool board_clear_kill(void)
{
    const uint32_t key = irq_lock();
    const bool safe_to_clear = ((board_inputs() & (I_OV | I_GATE_OUT | I_RF_PRESENT | I_GATE_IN)) == 0u)
                            && !permitting;
    if (safe_to_clear) {
        kill_flags = 0u;
    }
    irq_unlock(key);
    return safe_to_clear;
}

void board_pa_power(bool on)
{
    GPIOC->BSRR = on ? GPIO_BSRR_SET(PIN_PA_PWR_REQ) : GPIO_BSRR_RESET(PIN_PA_PWR_REQ);
}

void board_set_duration(uint32_t duration_us)
{
    shot_duration_us = duration_us;
}

void board_outputs(void *user, bool out, bool config_valid)
{
    (void)user;
    const uint32_t key = irq_lock();

    if (kill_flags != 0u) {
        out          = false;
        config_valid = false;
    }

    if (out && !permitting) {
        TIM5->CCR1  = board_now_us() + shot_duration_us;
        TIM5->SR    = ~TIM_SR_CC1IF;
        TIM5->DIER |= TIM_DIER_CC1IE;
    }
    if (!out) {
        permitting   = false;
        GPIOB->BSRR  = GPIO_BSRR_RESET(PIN_OUT);
        TIM5->DIER  &= ~TIM_DIER_CC1IE;
    }

    GPIOC->BSRR = config_valid ? GPIO_BSRR_SET(PIN_CONFIG_VALID)
                               : GPIO_BSRR_RESET(PIN_CONFIG_VALID);

    if (out) {
        permitting  = true;
        GPIOB->BSRR = GPIO_BSRR_SET(PIN_OUT);
    }

    irq_unlock(key);
}

void board_ranges(void *user, uint8_t range_bits)
{
    (void)user;
    GPIOA->BSRR = ((range_bits & 1u) != 0u) ? GPIO_BSRR_SET(PIN_RANGE1_CMD)
                                            : GPIO_BSRR_RESET(PIN_RANGE1_CMD);
    GPIOB->BSRR = ((range_bits & 2u) != 0u) ? GPIO_BSRR_SET(PIN_RANGE2_CMD)
                                            : GPIO_BSRR_RESET(PIN_RANGE2_CMD);
}

bool board_outputs_match(const fw_outputs *expected)
{
    const bool actual_out = (GPIOB->ODR & GPIO_PIN_MASK(PIN_OUT)) != 0u;
    const bool actual_cfg = (GPIOC->ODR & GPIO_PIN_MASK(PIN_CONFIG_VALID)) != 0u;
    return (actual_out == expected->out) && (actual_cfg == expected->config_valid);
}

bool board_deadline_stopped(void)
{
    const uint32_t key  = irq_lock();
    const bool stopped  = (stop_event != 0u);
    stop_event          = 0u;
    irq_unlock(key);
    return stopped;
}

/* ============================================================================
 * 6. Captures TIM4 (GATE + declencheur IRM TR) et interruptions critiques
 * ============================================================================ */

static void tr_record_edge(uint32_t stamp_us)
{
    if (tr_count != 0u && (uint32_t)(stamp_us - tr_last) < TR_MIN_INTERVAL_US) {
        tr_rejected++;
        return;
    }

    const uint32_t head = tr_head;
    const uint32_t next = (head + 1u) % TR_RING_SIZE;
    if (next == tr_tail) {
        tr_dropped++;
        return;
    }

    tr_stamp[head]    = stamp_us;
    tr_interval[head] = (tr_count != 0u) ? (uint32_t)(stamp_us - tr_last) : 0u;
    tr_head           = next;
    tr_last           = stamp_us;
    tr_count++;
}

bool board_tr_pop(uint32_t *index, uint32_t *stamp_us, uint32_t *interval_us)
{
    const uint32_t key = irq_lock();
    const bool has_item = (tr_tail != tr_head);

    if (has_item) {
        const uint32_t tail = tr_tail;
        *stamp_us    = tr_stamp[tail];
        *interval_us = tr_interval[tail];
        tr_tail      = (tail + 1u) % TR_RING_SIZE;
        *index       = tr_count - ((tr_head + TR_RING_SIZE - tr_tail) % TR_RING_SIZE);
    }

    irq_unlock(key);
    return has_item;
}

void board_tr_counts(uint32_t *rejected, uint32_t *dropped)
{
    const uint32_t key = irq_lock();
    *rejected = tr_rejected;
    *dropped  = tr_dropped;
    irq_unlock(key);
}

void board_gate_snapshot(uint64_t *total_us, uint32_t *edges)
{
    const uint32_t key = irq_lock();
    *total_us = gate_total;
    if (gate_high) {
        *total_us += (uint32_t)(board_now_us() - gate_rise);
    }
    *edges = gate_edges;
    irq_unlock(key);
}

void TIM5_IRQHandler(void)
{
    if ((TIM5->SR & TIM_SR_CC1IF) != 0u) {
        TIM5->SR    = ~TIM_SR_CC1IF;
        permitting  = false;
        GPIOB->BSRR = GPIO_BSRR_RESET(PIN_OUT);
        GPIOC->BSRR = GPIO_BSRR_RESET(PIN_CONFIG_VALID);
        TIM5->DIER &= ~TIM_DIER_CC1IE;
        stop_event  = 1u;
    }
}

void EXTI2_IRQHandler(void)
{
    EXTI->PR = GPIO_PIN_MASK(PIN_OV_TRIP);
    if ((GPIOC->IDR & GPIO_PIN_MASK(PIN_OV_TRIP)) != 0u) {
        board_emergency(F_HW_TRIP);
    }
}

void EXTI3_IRQHandler(void)
{
    EXTI->PR = GPIO_PIN_MASK(PIN_ARMED);
    if (permitting) {
        board_emergency(F_ARM_LOST);
    }
}

void TIM4_IRQHandler(void)
{
    const uint32_t sr = TIM4->SR;
    uint16_t cc4      = 0u;

    /* Ne lire CCRx que si CCxIF est leve (la lecture efface le drapeau). */
    if ((sr & TIM_SR_CC3IF) != 0u) {
        (void)TIM4->CCR3;
    }
    if ((sr & TIM_SR_CC4IF) != 0u) {
        cc4 = (uint16_t)TIM4->CCR4;
    }

    const uint16_t counter = (uint16_t)TIM4->CNT;
    const uint32_t now     = board_now_us();

    /* Voie 1 : declencheur IRM TR (diagnostic seul). */
    if ((sr & TIM_SR_CC1IF) != 0u) {
        const uint16_t cc1 = (uint16_t)TIM4->CCR1;
        tr_record_edge(now - (uint16_t)(counter - cc1));
    }
    if ((TIM4->SR & TIM_SR_CC1OF) != 0u) {
        TIM4->SR = ~TIM_SR_CC1OF;
        tr_dropped++;
    }

    /* Overcapture sur GATE_IN/GATE_OUT : intervalle perdu => coupure d'urgence. */
    const uint32_t overcapture = (sr | TIM4->SR) & (TIM_SR_CC3OF | TIM_SR_CC4OF);
    if (overcapture != 0u) {
        TIM4->SR = ~overcapture;
        if (gate_high) {
            gate_total += (uint32_t)(now - gate_rise);
        }
        gate_high = (GPIOB->IDR & GPIO_PIN_MASK(PIN_GATE_OUT)) != 0u;
        gate_rise = now;
        board_emergency(F_CAPTURE);
        return;
    }

    /* Voie 4 : fronts de GATE_OUT -> comptabilisation exacte du temps de gate. */
    if ((sr & TIM_SR_CC4IF) != 0u) {
        const uint32_t edge_us = now - (uint16_t)(counter - cc4);
        const bool is_high     = (GPIOB->IDR & GPIO_PIN_MASK(PIN_GATE_OUT)) != 0u;

        if (is_high == gate_high) {
            board_emergency(F_CAPTURE);
            return;
        }

        gate_edges++;
        if (is_high) {
            gate_rise = edge_us;
            gate_high = true;
            if (!permitting) {
                board_emergency(F_GATE);
            }
        } else {
            gate_total += (uint32_t)(edge_us - gate_rise);
            gate_high   = false;
        }
    }
}

/* ============================================================================
 * 7. Acquisition ADC1/DMA2 rapide et mesure des rails (groupe injecte)
 * ============================================================================ */

void DMA2_Stream0_IRQHandler(void)
{
    const uint32_t flags = DMA2->LISR;
    DMA2->LIFCR = flags & DMA2_STREAM0_ALL_FLAGS;

    if ((flags & (DMA_LISR_TEIF0 | DMA_LISR_DMEIF0 | DMA_LISR_FEIF0)) != 0u) {
        board_emergency(F_ADC_OVERRUN);
        return;
    }
    if ((flags & DMA_LISR_HTIF0) != 0u) {
        if (adc_ready[0] != 0u || adc_ready[1] != 0u) {
            board_emergency(F_ADC_OVERRUN);
        }
        adc_stamp[0] = board_now_us();
        __DMB();
        adc_ready[0] = 1u;
    }
    if ((flags & DMA_LISR_TCIF0) != 0u) {
        if (adc_ready[0] != 0u || adc_ready[1] != 0u) {
            board_emergency(F_ADC_OVERRUN);
        }
        adc_stamp[1] = board_now_us();
        __DMB();
        adc_ready[1] = 1u;
    }
}

void ADC_IRQHandler(void)
{
    if ((ADC1->SR & ADC_SR_OVR) != 0u) {
        ADC1->SR &= ~ADC_SR_OVR;
        board_emergency(F_ADC_OVERRUN);
    }
}

bool board_adc_block(unsigned *half, const uint16_t **pairs, uint32_t *stamp_us)
{
    const uint32_t key = irq_lock();
    const unsigned h   = (adc_ready[0] != 0u) ? 0u : 1u;

    if (adc_ready[h] == 0u) {
        irq_unlock(key);
        return false;
    }

    *half     = h;
    *stamp_us = adc_stamp[h];
    *pairs    = (const uint16_t *)(uintptr_t)&adc_dma[h * FW_ADC_PAIRS_PER_BLOCK * 2u];
    __DMB();
    irq_unlock(key);
    return true;
}

void board_adc_done(unsigned half)
{
    __DMB();
    adc_ready[half] = 0u;
}

/* Declenche une sequence du groupe injecte ADC1 (bloque <= 200 us, hors tir seul). */
static bool adc_read_injected(uint32_t jsqr, uint16_t *dst, unsigned count)
{
    ADC1->SR   &= ~(ADC_SR_JEOC | ADC_SR_JSTRT);
    ADC1->JSQR  = jsqr;
    ADC1->CR2  |= ADC_CR2_JSWSTART;

    const uint32_t start = board_now_us();
    while ((ADC1->SR & ADC_SR_JEOC) == 0u) {
        if ((uint32_t)(board_now_us() - start) > ADC_INJECTED_TIMEOUT_US) {
            return false;
        }
    }

    volatile uint32_t *const jdr[4] = { &ADC1->JDR1, &ADC1->JDR2, &ADC1->JDR3, &ADC1->JDR4 };
    for (unsigned i = 0u; i < count; i++) {
        dst[i] = (uint16_t)(*jdr[i] & ADC_12BIT_MASK);
    }

    ADC1->SR &= ~(ADC_SR_JEOC | ADC_SR_JSTRT);
    return true;
}

bool board_rails_read(uint16_t raw[4], uint16_t *vdet_raw,
                      uint16_t *vref_raw, uint16_t *vref_cal)
{
    if (permitting) {
        return false;
    }
    if (!adc_read_injected(ADC_JSQR_RAILS_4CH, raw, 4u)) {
        return false;
    }

    uint16_t aux[2];
    if (!adc_read_injected(ADC_JSQR_VDET_VREF_2CH, aux, 2u) || permitting) {
        return false;
    }

    *vdet_raw = aux[0];
    *vref_raw = aux[1];
    *vref_cal = *(volatile const uint16_t *)STM32_VREFINT_CAL_ADDR;
    return true;
}

/* ============================================================================
 * 8. Liaison serie UART (tampons circulaires RX/TX)
 * ============================================================================ */

static void uart_irq_handler(void)
{
    const uint32_t sr = HOST_USART->SR;

    if ((sr & (USART_SR_ORE | USART_SR_FE | USART_SR_NE | USART_SR_PE)) != 0u) {
        (void)HOST_USART->DR;
        board_emergency(F_UART);
        return;
    }

    if ((sr & USART_SR_RXNE) != 0u) {
        const uint8_t byte  = (uint8_t)HOST_USART->DR;
        const unsigned next = (rx_head + 1u) & (UART_RX_RING_SIZE - 1u);
        if (next == rx_tail) {
            board_emergency(F_UART);
        } else {
            rx_ring[rx_head] = byte;
            __DMB();
            rx_head = next;
        }
    }

    if ((sr & USART_SR_TXE) != 0u && (HOST_USART->CR1 & USART_CR1_TXEIE) != 0u) {
        if (tx_tail != tx_head) {
            HOST_USART->DR = tx_ring[tx_tail];
            tx_tail        = (tx_tail + 1u) & (UART_TX_RING_SIZE - 1u);
        } else {
            HOST_USART->CR1 &= ~USART_CR1_TXEIE;
        }
    }
}

void USART1_IRQHandler(void) { uart_irq_handler(); }
void USART2_IRQHandler(void) { uart_irq_handler(); }

bool board_uart_pop(uint8_t *byte)
{
    if (rx_tail == rx_head) {
        return false;
    }
    *byte   = rx_ring[rx_tail];
    rx_tail = (rx_tail + 1u) & (UART_RX_RING_SIZE - 1u);
    return true;
}

bool board_uart_write(const uint8_t *data, unsigned length)
{
    /*
     * Seule la boucle principale ecrit dans tx_ring : on copie sans masquer les
     * interruptions puis on publie `tx_head` en section critique courte.
     */
    unsigned head       = tx_head;
    const unsigned free = (tx_tail - head - 1u) & (UART_TX_RING_SIZE - 1u);
    if (length > free) {
        return false;
    }

    for (unsigned i = 0u; i < length; i++) {
        tx_ring[head] = data[i];
        head          = (head + 1u) & (UART_TX_RING_SIZE - 1u);
    }

    __DMB();
    const uint32_t key = irq_lock();
    tx_head            = head;
    HOST_USART->CR1   |= USART_CR1_TXEIE;
    irq_unlock(key);
    return true;
}

unsigned board_uart_free(void)
{
    return (tx_tail - tx_head - 1u) & (UART_TX_RING_SIZE - 1u);
}

/* ============================================================================
 * 9. Bus SPI2 partage et programmation asynchrone du DAC80504
 * ============================================================================ */

static bool spi_wait_flag(uint32_t mask, uint32_t expected)
{
    const uint32_t start = board_now_us();
    while ((SPI2->SR & mask) != expected) {
        if ((uint32_t)(board_now_us() - start) > SPI2_TIMEOUT_US) {
            return false;
        }
    }
    return true;
}

static bool bus_prepare(void *user, unsigned mode, unsigned divider)
{
    (void)user;

    /* Les deux chip-selects et LDAC doivent etre au repos (haut) avant changement de mode. */
    const bool idle_lines = ((GPIOB->ODR & GPIO_PIN_MASK(PIN_DAC_CS)) != 0u)
                         && ((GPIOC->ODR & GPIO_PIN_MASK(PIN_ADC_CS)) != 0u)
                         && ((GPIOC->ODR & GPIO_PIN_MASK(PIN_DAC_LDAC)) != 0u);
    if (!io_powered || !idle_lines || !spi_wait_flag(SPI_SR_BSY, 0u)) {
        return false;
    }

    unsigned br = SPI2_BR_DIV256;
    if (divider == SPI2_DIV_DAC) {
        br = SPI2_BR_DIV8;
    } else if (divider == SPI2_DIV_ADC) {
        br = SPI2_BR_DIV64;
    }

    SPI2->CR1 &= ~SPI_CR1_SPE;
    SPI2->CR1  = SPI_CR1_MSTR | SPI_CR1_SSM | SPI_CR1_SSI
               | (br << 3)
               | ((mode != 0u) ? SPI_CR1_CPHA : 0u);
    SPI2->CR2  = 0u;
    SPI2->CR1 |= SPI_CR1_SPE;
    return true;
}

static bool bus_transfer(void *user, const uint8_t *tx, uint8_t *rx, size_t length)
{
    (void)user;

    for (size_t i = 0u; i < length; i++) {
        if (!spi_wait_flag(SPI_SR_TXE, SPI_SR_TXE)) {
            return false;
        }
        *(volatile uint8_t *)&SPI2->DR = tx[i];

        if (!spi_wait_flag(SPI_SR_RXNE, SPI_SR_RXNE)) {
            return false;
        }
        rx[i] = *(volatile uint8_t *)&SPI2->DR;
    }

    return spi_wait_flag(SPI_SR_BSY, 0u);
}

static void bus_select(void *user, unsigned device, bool active)
{
    (void)user;
    if (device == 0u) {
        GPIOB->BSRR = active ? GPIO_BSRR_RESET(PIN_DAC_CS) : GPIO_BSRR_SET(PIN_DAC_CS);
    } else {
        GPIOC->BSRR = active ? GPIO_BSRR_RESET(PIN_ADC_CS) : GPIO_BSRR_SET(PIN_ADC_CS);
    }
}

static void bus_ldac(void *user, bool high)
{
    (void)user;
    GPIOC->BSRR = high ? GPIO_BSRR_SET(PIN_DAC_LDAC) : GPIO_BSRR_RESET(PIN_DAC_LDAC);
}

static void bus_delay(void *user, uint32_t microseconds)
{
    (void)user;
    board_delay_us(microseconds);
}

static const fw_bus BOARD_SPI_BUS = {
    bus_prepare,
    bus_transfer,
    bus_select,
    bus_ldac,
    bus_delay,
    NULL
};

const fw_bus *board_bus(void)
{
    return &BOARD_SPI_BUS;
}

void board_dac_start(void *user, const uint16_t codes[4])
{
    (void)user;
    dac80504_job_start(&dac_programming, codes);
}

fw_dac_status board_dac_step(void *user)
{
    (void)user;
    const dac_job_state state = dac80504_job_step(&BOARD_SPI_BUS, &dac_programming);
    if (state == DAC_JOB_DONE) {
        return FW_DAC_DONE;
    }
    if (state == DAC_JOB_FAILED) {
        return FW_DAC_FAILED;
    }
    return FW_DAC_BUSY;
}

/* ============================================================================
 * 10. Garde de pile, cause de reset, watchdogs et gestionnaires de fautes CPU
 * ============================================================================ */

void board_stack_guard_arm(void)
{
    uint32_t *guard = &_ebss;
    for (unsigned i = 0u; i < STACK_GUARD_WORDS; i++) {
        guard[i] = STACK_GUARD_PATTERN;
    }
}

bool board_stack_guard_ok(void)
{
    const volatile uint32_t *guard = &_ebss;
    for (unsigned i = 0u; i < STACK_GUARD_WORDS; i++) {
        if (guard[i] != STACK_GUARD_PATTERN) {
            return false;
        }
    }
    return true;
}

bool board_take_unexpected_reset(void)
{
    const uint32_t unexpected = RCC_CSR_IWDGRSTF | RCC_CSR_WWDGRSTF
                              | RCC_CSR_SFTRSTF  | RCC_CSR_LPWRRSTF;
    const uint32_t flags = RCC->CSR;
    RCC->CSR |= RCC_CSR_RMVF;
    return (flags & unexpected) != 0u;
}

void board_internal_watchdog_service(void)
{
    IWDG->KR = IWDG_KEY_RELOAD;
}

void board_watchdog_service(void)
{
    if (kill_flags != 0u) {
        return;
    }

    /* Impulsion watchdog materiel (PB10, carte alimentee) + rechargement IWDG interne. */
    if (io_powered) {
        GPIOB->BSRR = GPIO_BSRR_SET(PIN_WD_PULSE);
        board_delay_us(WD_EXT_PULSE_WIDTH_US);
        GPIOB->BSRR = GPIO_BSRR_RESET(PIN_WD_PULSE);
    }
    IWDG->KR    = IWDG_KEY_RELOAD;
}

void HardFault_Handler(void)
{
    board_emergency(F_INTERNAL);
    for (;;) {
        /* Arret sur : attend la coupure watchdog. */
    }
}

void MemManage_Handler(void)  { HardFault_Handler(); }
void BusFault_Handler(void)   { HardFault_Handler(); }
void UsageFault_Handler(void) { HardFault_Handler(); }

void NMI_Handler(void)
{
    board_emergency(F_INTERNAL);
    for (;;) {
        /* Horloge HSE perdue (CSS) ou NMI : sorties coupees, attend le watchdog. */
    }
}
