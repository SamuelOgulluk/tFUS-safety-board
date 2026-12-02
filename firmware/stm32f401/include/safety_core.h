/*
 * Coeur de securite deterministe (independant du materiel STM32).
 *
 * Contient la machine a etats, le calcul des plafonds acoustiques (MI, ISPPA,
 * ISPTA -> puissance RF), le calcul des seuils analogiques DAC80504, la
 * comptabilisation conservative de la dose (fenetres courte et longue 10 s),
 * l'autodiagnostic des detecteurs RF et la surveillance des rails d'alimentation.
 *
 * Ce module n'accede directement a aucun registre materiel : toutes les sorties
 * passent par la table de rappels `fw_io`, ce qui permet des tests unitaires
 * exhaustifs sur PC avec exactement le meme code C.
 */

#ifndef SAFETY_CORE_H
#define SAFETY_CORE_H

#include <stdbool.h>
#include <stdint.h>

/* ============================================================================
 * 1. Constantes publiques de cadence, fenetres et calibration
 * ============================================================================ */

/* Profondeur de l'historique glissant d'exposition : 10 000 cases de 1 ms = 10 s. */
#define FW_HISTORY_MS          10000u

/*
 * Delai maximal de presence RF sans gate active avant defaut `F_RF_STUCK`.
 * L'amplificateur Tomco retombe en ~0,5 us apres coupure de gate : 2 ms laisse
 * une marge tres large face aux queues de commutation tout en coupant vite.
 */
#define FW_RF_STUCK_US         2000u

/* Acquisition ADC rapide : 100 paires (FWD, REF) par demi-tampon DMA, soit 500 us. */
#define FW_ADC_PAIRS_PER_BLOCK 100u

/* Periode d'echantillonnage d'une paire ADC rapide : 5 us (200 kS/s par voie). */
#define FW_SAMPLE_US           5u

/* Delai maximal autorise entre deux heartbeats du PC (250 ms). */
#define FW_HOST_TIMEOUT_US     250000u

/* Drapeaux de qualification du profil de calibration en flash. */
#define FW_CAL_QUALIFIED       1u /* Profil qualifie pour usage experimental/clinique */
#define FW_CAL_BENCH           2u /* Profil de banc synthetique (build --bench seul)  */

/* Tension nominale de polarisation du chemin RF rapide (VBIAS_RF = 1,25 V). */
#define FW_VBIAS_RF_V          1.25f

/* ============================================================================
 * 2. Etats, masques de defauts, entrees et diagnostics
 * ============================================================================ */

/* Machine a etats principale du coeur de securite. */
typedef enum {
    FW_BOOT,      /* Demarrage : historique d'exposition encore incertain (10 s) */
    FW_SAFE,      /* Repos sur : sorties coupees, pret a recevoir une CONFIG     */
    FW_PREPARING, /* Programmation DAC en etapes + stabilisation + 2 relectures  */
    FW_WAIT_ACK,  /* CONFIG_VALID actif : attente du retour materiel ARMED       */
    FW_READY,     /* Carte armee et prete a recevoir START                       */
    FW_FIRING,    /* Tir en cours : sortie Out active                            */
    FW_FAULT      /* Defaut verrouille : sorties coupees jusqu'a CLEAR           */
} fw_state;

/*
 * Masque de defauts (champ `faults`, 24 bits, voir PROTOCOL.md).
 * NB : le format `F_<NOM>=1u<<bit` est verifie automatiquement par la suite
 *      de tests Python (`test_board.py`) pour garantir l'alignement GUI/firmware.
 */
enum {
    F_HW_TRIP=1u<<0,       /* Declenchement comparateur rapide materiel (OV_TRIP_MON)        */
    F_ARM_LOST=1u<<1,      /* Perte du signal materiel ARMED pendant un tir                  */
    F_ADC_OVERRUN=1u<<2,   /* Saturation ADC (>= 4090) ou debordement DMA/ADC                */
    F_ADC_STALE=1u<<3,     /* Absence de donnees ADC rapide (> 1,5 ms) ou MCP3208 (> 30 ms)  */
    F_HOST_LOST=1u<<4,     /* Perte du heartbeat PC pendant une configuration active         */
    F_PROTOCOL=1u<<5,      /* Trame corrompue ou commande invalide pendant une configuration */
    F_RAIL=1u<<6,          /* Rail d'alimentation hors fenetre (MCP3208 ou mesure MCU)       */
    F_DAC=1u<<7,           /* Echec SPI DAC/MCP3208 ou relecture de seuil hors tolerance     */
    F_RANGE=1u<<8,         /* Desaccord entre gamme demandee et retour materiel des relais   */
    F_MEAN_SHORT=1u<<9,    /* Depassement de la limite de puissance moyenne courte           */
    F_MEAN_LONG=1u<<10,    /* Depassement de la limite moyenne longue 10 s / ISPTA           */
    F_RMS_PEAK=1u<<11,     /* Depassement de la limite de puissance crete (voie RMS)         */
    F_GATE=1u<<12,         /* Signal GATE_OUT actif en dehors de l'etat FW_FIRING            */
    F_CAPTURE=1u<<13,      /* Overcapture ou front incoherent sur TIM4 (mesure de GATE)      */
    F_UART=1u<<14,         /* Erreur UART (overrun, framing, bruit, parite, tampon plein)    */
    F_INTERNAL=1u<<15,     /* Defaut interne (NaN, debordement, HardFault, desaccord sortie) */
    F_TIMING=1u<<16,       /* Depassement de latence boucle / bloc ADC / duree de gate       */
    F_STOP=1u<<17,         /* Arret d'urgence commande par l'hote (CMD_ESTOP)                */
    F_DETECTOR=1u<<18,     /* Autodiagnostic detecteur RF (bloque haut, bloque bas, aveugle) */
    F_STACK=1u<<19,        /* Garde de pile ecrasee : debordement de pile detecte            */
    F_INTEGRITY=1u<<20,    /* CRC donnees critiques/calibration altere ou invariant viole    */
    F_FLOW=1u<<21,         /* Etape obligatoire de la boucle principale non executee a temps */
    F_RESET=1u<<22,        /* Demarrage apres reinitialisation anormale (IWDG, soft reset)   */
    F_RF_STUCK=1u<<23      /* RF_PRESENT sans gate > FW_RF_STUCK_US : ouvre contacteur PA    */
};

/* Masque des entrees logiques de la carte (et drapeaux PA ajoutes par app_status). */
enum {
    I_ARMED      = 1u << 0, /* Circuit de verrouillage materiel arme (ARMED_MON)            */
    I_OV         = 1u << 1, /* Bascule de surtension RF declenchee (OV_TRIP_MON)            */
    I_RF_PRESENT = 1u << 2, /* Presence RF vue par le comparateur rapide (RF_PRESENT_MON)   */
    I_GATE_IN    = 1u << 3, /* Entree gate provenant du generateur (PB8)                    */
    I_GATE_OUT   = 1u << 4, /* Sortie gate vers l'amplificateur (PB9)                       */
    I_RANGE1     = 1u << 5, /* Retour relais de gamme voie incidente (J1)                   */
    I_RANGE2     = 1u << 6, /* Retour relais de gamme voie reflechie (J2)                   */
    I_PA_REQ     = 1u << 7, /* Ajoute par app_status : PA_PWR_REQ (PC10) demande            */
    I_PA_READY   = 1u << 8  /* Ajoute par app_status : PA_PWR_REQ stabilise (>= 2 s)        */
};

/* Masque de defauts des rails mesures par le MCU (`rails_bad`, diagnostic + coupure). */
#define FW_RAIL_12V  (1u << 0) /* Rail 12 V hors fenetre [9,0 ; 14,5] V                     */
#define FW_RAIL_6V5  (1u << 1) /* Rail 6,5 V hors fenetre [6,0 ; 7,0] V                     */
#define FW_RAIL_5V   (1u << 2) /* Rail 5 V hors fenetre [4,75 ; 5,25] V                     */
#define FW_RAIL_3V3  (1u << 3) /* Rail 3,3 V hors fenetre [3,0 ; 3,55] V                    */
#define FW_RAIL_VDDA (1u << 4) /* Alimentation Nucleo VDDA (via VREFINT) hors [3,0 ; 3,6] V */
#define FW_RAIL_X5V  (1u << 5) /* Ecart > 0,35 V entre MCU et MCP3208 sur 5 V (diag seul)   */
#define FW_RAIL_X3V3 (1u << 6) /* Ecart > 0,25 V entre MCU et MCP3208 sur 3,3 V (diag seul) */

/*
 * Conditions materielles alimentant CLEAR_N (porte ET U74A, bits 0..7) + CLEAR_N et ARMED.
 * Un bit a 1 signifie « condition satisfaite » (diagnostic seul, ne coupe pas directement).
 */
enum {
    FW_COND_PWR5     = 1u << 0, /* PA11 : rail 5 V OK                                      */
    FW_COND_SUPPLY   = 1u << 1, /* PA12 : alimentations analogiques OK (HW_SUPPLY_OK)      */
    FW_COND_WD       = 1u << 2, /* PB7  : watchdog materiel actif (WD_OK)                  */
    FW_COND_GAIN_J1  = 1u << 3, /* Deduit : gamme constatee J1 == gamme demandee           */
    FW_COND_GAIN_J2  = 1u << 4, /* Deduit : gamme constatee J2 == gamme demandee           */
    FW_COND_TRX      = 1u << 5, /* PC12 : coupure TRX OK (TRX_CUT_OK)                      */
    FW_COND_OV       = 1u << 6, /* Deduit : OV_TRIP_MON au repos (pas de surtension)       */
    FW_COND_CONFIG   = 1u << 7, /* PC11 : CONFIG_VALID confirme (CONFIG_OK)                */
    FW_COND_CLEAR_N  = 1u << 8, /* PD2  : sortie CLEAR_N de la logique d'armement          */
    FW_COND_ARMED    = 1u << 9, /* Deduit : entree ARMED_MON active                        */

    FW_COND_U74_MASK = 0xFFu,
    FW_COND_PHYSICAL = FW_COND_PWR5 | FW_COND_SUPPLY | FW_COND_WD
                     | FW_COND_TRX | FW_COND_CONFIG | FW_COND_CLEAR_N
};

/* ============================================================================
 * 3. Structures de donnees (calibration, configuration, sorties, IO, etat)
 * ============================================================================ */

/*
 * Profil de calibration et de limites du transducteur (compile en flash dans
 * `profile.c` par `tools/calibration_profile.py`).
 *
 * Conventions d'indices :
 *   - voie `j` : 0 = puissance incidente (FWD), 1 = puissance reflechie (REF)
 *   - gamme `g`: 0 = normale (haute puissance), 1 = sensible (basse puissance)
 */
typedef struct {
    uint32_t id;                         /* Identifiant unique du profil (CRC32)          */
    uint32_t flags;                      /* FW_CAL_QUALIFIED et/ou FW_CAL_BENCH           */
    uint32_t frequency_hz;               /* Frequence de travail du transducteur [Hz]     */

    /* Chaine lente RMS (ADL5511 -> ADC1 interne) : V_mv = a * sqrt(P_W) + b */
    float rms_a_mv_sqrtw[2];             /* Pente minimale conservative [mV / sqrt(W)]    */
    float rms_b_mv[2];                   /* Tension a puissance nulle [mV]                */
    float rms_error_mv[2];               /* Marge d'erreur additive conservative [mV]     */
    float rms_power_guard;               /* Facteur multiplicatif conservatif (>= 1.0)    */
    float rms_floor_w;                   /* Plancher de bruit rapporte en puissance [W]   */
    float mcu_vdda_upper_mv;             /* Borne haute de VDDA MCU [mV] (3300..3600)     */
    float adc_ref_mv;                    /* Reference de l'ADC externe MCP3208 [mV]       */

    /* Chaine rapide crete (OPA810 -> comparateurs -> DAC80504) */
    float fast_min_v_sqrtw[2][2];        /* Sensibilite min [V / sqrt(W)] par voie/gamme  */
    float fast_error_v[2];               /* Marge d'erreur retranchee de l'amplitude [V]  */
    float bias_v;                        /* Tension de polarisation VBIAS_RF [V]          */
    float hi_offset_v;                   /* Offset etage seuil haut [V]                   */
    float lo_offset_v;                   /* Offset etage seuil bas [V]                    */
    float threshold_slope;               /* Gain de mise a l'echelle DAC -> seuil [V/V]   */
    float dac_fs_v;                      /* Pleine echelle du DAC80504 [V]                */
    float readback_tolerance_mv;         /* Tolerance relecture MCP3208 des seuils [mV]   */

    /* Limites materielle et acoustiques (FDA / transducteur) */
    float maximum_power_w;               /* Plafond absolu de puissance electrique [W]    */
    float pressure_squared_mpa2_per_w;   /* Facteur p_deratee^2 / P_elec [MPa^2 / W]      */
    float intensity_wcm2_per_w;          /* Facteur I_deratee / P_elec [W/cm^2 / W]       */
    float mi_limit;                      /* Plafond MI du profil                          */
    float isppa_limit;                   /* Plafond ISPPA du profil [W/cm^2]              */
    float ispta_limit;                   /* Plafond ISPTA du profil [W/cm^2]              */

    /* Marges temporelles conservatives pour le calcul de dose */
    uint32_t response_guard_us;          /* Temps maximal d'arret RF (watchdog+PA) [us]   */
    uint32_t capture_edge_guard_us;      /* Marge ajoutee par front de gate capture [us]  */
    float time_guard;                    /* Multiplicateur conservatif du temps gate      */
} fw_calibration;

/*
 * Charge utile binaire de la commande `CMD_CONFIG` (48 octets exacts, little-endian).
 * Ne pas modifier l'ordre ni les types sans mettre a jour `PROTOCOL.md` et le PC.
 */
typedef struct {
    uint32_t profile_id;      /* Doit correspondre a `cal->id`                  */
    uint32_t frequency_hz;    /* Doit correspondre a `cal->frequency_hz` [Hz]   */
    uint32_t duration_us;     /* Duree maximale du tir [us] (50 us .. 30 min)   */
    uint32_t short_window_ms; /* Fenetre moyenne courte [ms] (1 .. 1000 ms)     */
    float forward_peak_w;     /* Plafond puissance crete incidente [W]          */
    float reflected_peak_w;   /* Plafond puissance crete reflechie [W]          */
    float short_average_w;    /* Plafond puissance moyenne courte [W]           */
    float long_average_w;     /* Plafond puissance moyenne longue 10 s [W]      */
    float mi_max;             /* Plafond MI demande (<= cal->mi_limit)          */
    float isppa_max;          /* Plafond ISPPA demande [W/cm^2]                 */
    float ispta_max;          /* Plafond ISPTA demande [W/cm^2]                 */
    uint32_t host_timeout_ms; /* Delai max de perte heartbeat PC [ms] (50..250) */
} fw_config;

/* Consignes calculees par le coeur et appliquees aux sorties/DAC/comparateurs. */
typedef struct {
    bool out;                /* Permission de tir RF (sortie Out, PB5)               */
    bool config_valid;       /* Configuration validee (CONFIG_VALID, PC7)            */
    uint8_t ranges;          /* Bit 0 = gamme sensible J1, bit 1 = gamme sensible J2 */
    uint16_t dac[4];         /* Codes 16 bits DAC80504 (FWD_HI, FWD_LO, REF_HI, LO)  */
    float threshold_v[4];    /* Tensions de seuil attendues sur les comparateurs [V] */
    float peak_w[2];         /* Plafonds effectifs de puissance crete [W] (FWD, REF) */
    float short_limit_w;     /* Plafond effectif moyenne courte [W]                  */
    float long_limit_w;      /* Plafond effectif moyenne longue 10 s [W]             */
} fw_outputs;

/* Etat d'avancement de la programmation asynchrone du DAC80504, vu du coeur. */
typedef enum {
    FW_DAC_BUSY,   /* Programmation en cours : rappeler dac_step() */
    FW_DAC_DONE,   /* 4 seuils ecrits, relus et verrouilles (LDAC) */
    FW_DAC_FAILED  /* Echec SPI ou verification registre           */
} fw_dac_status;

/* Table de rappels materiels injectee dans le coeur (carte reelle ou banc de test). */
typedef struct {
    void (*set_outputs)(void *user, bool out, bool config);
    void (*set_ranges)(void *user, uint8_t bits);
    void (*dac_start)(void *user, const uint16_t codes[4]);
    fw_dac_status (*dac_step)(void *user);
    void *user;
} fw_io;

/* Etat complet du coeur de securite (une seule instance statique dans le firmware). */
typedef struct {
    /* Etat courant et defauts verrouilles */
    fw_state state;
    uint32_t faults;

    /* Horodatages en microsecondes (horloge 32 bits TIM5) */
    uint32_t now_us;
    uint32_t boot_us;
    uint32_t quiet_since_us;
    uint32_t last_host_us;
    uint32_t rf_stuck_since_us;
    uint32_t last_adc_us;
    uint32_t last_monitor_us;
    uint32_t phase_us;
    uint32_t shot_start_us;

    /* Suivi de generations MCP3208 et empreinte de configuration */
    uint32_t monitor_generation;
    uint32_t checked_generation;
    uint32_t config_digest;

    /* Historique glissant de dose sur 10 s (10 000 cases de 1 ms en microjoules) */
    uint32_t history_index;
    uint32_t history_ticks;
    uint32_t short_window_ms;
    uint64_t long_uj;
    uint64_t short_uj;
    uint32_t bins_uj[FW_HISTORY_MS];

    /* Accumulateurs de la milliseconde en cours */
    float bin_measured_j;
    float bin_measured_ref_j;
    uint32_t bin_gate_us;
    uint32_t bin_edges;

    /* Mesures courantes (puissances instantanees, moyennes, MCP3208, GPIO) */
    float measured_w[2];
    float last_mean_w[2];
    uint16_t monitor[8];
    uint32_t inputs;
    float raw_mv[2];

    /* Surveillance independante des rails par l'ADC1 du MCU */
    float rails_v[4];       /* 12 V, 6,5 V, 5 V, 3,3 V mesures par le MCU [V] */
    float rails_vdda;       /* Alimentation Nucleo VDDA deduite de VREFINT [V] */
    uint32_t last_rails_us;
    uint8_t rails_bad;      /* Masque FW_RAIL_*                                */
    uint8_t rails_strikes;  /* Lectures consecutives hors fenetre              */
    bool rails_seen;

    /* Recopies des conditions d'armement CLEAR_N (diagnostic) */
    uint16_t cond_ok;       /* Masque FW_COND_* (bit a 1 = OK)                 */
    uint32_t cond_changes;
    uint32_t last_cond_us;
    bool cond_seen;

    /* Seuil de detection RF mesure sur V_DET_HI_MON (PC4, diagnostic seul) */
    float vdet_hi_v;        /* Tension V_DET_HI mesuree [V]                    */
    float vdet_half_v;      /* Demi-fenetre V_DET_HI - FW_VBIAS_RF_V [V]       */
    uint32_t last_vdet_us;
    bool vdet_seen;

    /* Compteurs d'autodiagnostic des detecteurs RF (bloque haut/bas/aveugle) */
    uint8_t det_hi;
    uint8_t det_lo;
    uint8_t det_blind;
    bool sampled;

    /* Programmation asynchrone du DAC80504 */
    bool dac_busy;
    uint32_t dac_started_us;

    /* Integrite memoire (CRC32 donnees critiques + calibration, dernier invariant) */
    uint32_t crit_crc;
    uint32_t cal_crc;
    bool crit_sealed;
    uint8_t invariant_violation;

    /* Constantes precalculees au demarrage pour la boucle rapide ADC */
    float k_mv;             /* mV par code ADC (borne haute conservative VDDA) */
    float inv_a[2];         /* 1 / rms_a_mv_sqrtw[j] (evite 2 divisions/ech.)  */

    /* Drapeaux d'etat internes */
    bool allow_bench;
    bool configured;
    bool monitor_ok;
    bool heartbeat_seen;
    bool quiet_tracking;
    bool rf_stuck_tracking;
    bool profile_valid;
    bool history_uncertain;
    uint8_t readback_good_frames;

    /* Calibration, configuration active, consignes et rappels materiels */
    const fw_calibration *cal;
    fw_config cfg;
    fw_outputs output;
    fw_io io;
} fw_core;

/* Profil de calibration compile en flash (genere dans `profile.c`). */
extern const fw_calibration fw_profile;

/* ============================================================================
 * 4. Interface publique du coeur de securite
 * ============================================================================ */

void fw_init(fw_core *core, const fw_calibration *cal, const fw_io *io,
             bool allow_bench, uint32_t now_us);

bool fw_profile_usable(const fw_core *core);

bool fw_configure(fw_core *core, const fw_config *cfg, uint32_t digest, uint32_t now_us);

void fw_heartbeat(fw_core *core, uint32_t now_us);

void fw_fault(fw_core *core, uint32_t fault_bits);

void fw_stop(fw_core *core);

bool fw_clear(fw_core *core, uint32_t now_us);

void fw_inputs(fw_core *core, uint32_t input_bits);

void fw_sample(fw_core *core, uint16_t raw_fwd, uint16_t raw_ref);

void fw_sample_block(fw_core *core, const uint16_t *pairs, unsigned pair_count);

void fw_monitor(fw_core *core, const uint16_t raw[8], uint32_t now_us);

/* Surveillance MCU des rails (PC5=12V, PA6=6.5V, PA7=5V, PB1=3.3V) + VREFINT. */
void fw_rails(fw_core *core, const uint16_t raw[4], uint16_t vref_raw,
              uint16_t vref_cal, uint32_t now_us);

/* Evaluation des conditions de CLEAR_N (a appeler apres fw_inputs). */
void fw_conditions(fw_core *core, uint32_t physical_bits, uint32_t now_us);

/* Mesure diagnostique du seuil V_DET_HI_MON (a appeler apres fw_rails). */
void fw_vdet(fw_core *core, uint16_t raw, uint32_t now_us);

/* Integration 1 ms : dose glissante, autodiagnostic detecteurs, coupure moyenne. */
void fw_tick_ms(fw_core *core, uint32_t now_us, uint32_t gate_on_us, uint32_t edges);

/* Evaluation periodique : invariants, fraicheur, heartbeat, transitions d'etat. */
void fw_poll(fw_core *core, uint32_t now_us);

/* Avance d'une etape la programmation SPI du DAC lancee par fw_configure(). */
void fw_dac_service(fw_core *core, uint32_t now_us);

/* Demarre le tir si l'etat est FW_READY, l'integrite OK et la dose disponible. */
bool fw_start(fw_core *core, uint32_t digest, uint32_t now_us);

#endif /* SAFETY_CORE_H */
