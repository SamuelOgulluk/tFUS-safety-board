/* Fuzz structure du coeur de securite + protocole + application, sous UBSan.
   Invariants : Out actif => FIRING et configure ; coherence des sorties ; pas de UB ; pas de boucle infinie. */
#include "safety_core.h"
#include "wire.h"
#include "devices.h"
#include "app.h"
#include "integrity.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

static fw_core s;
static fw_app a;
static wire_parser parser;
static fw_calibration cal;
static bool out_cb, cfg_cb, dac_ok = true, send_ok = true;
static uint8_t ranges;
static uint32_t now_us;
static uint64_t rng = 88172645463325252ull;
static unsigned long steps, violations, frames_ok_count, cmds_seen[16], starts_ok, configs_ok, fired_steps;
static uint32_t session = 1, seq = 1;

static uint32_t rnd(void) { rng ^= rng << 13; rng ^= rng >> 7; rng ^= rng << 17; return (uint32_t)(rng >> 16); }
static uint32_t rn(uint32_t n) { return n ? rnd() % n : 0; }
static float rf(void) { return (float)rn(1000000) / 1000000.0f; }

static void output(void *u, bool o, bool c) { (void)u; out_cb = o; cfg_cb = c; }
static void range_cb(void *u, uint8_t r) { (void)u; ranges = r; }
static unsigned dac_left;
static void dac_start(void *u, const uint16_t c[4]) { (void)u; (void)c; dac_left = rn(5); }
static fw_dac_status dac_step(void *u) { (void)u; if (dac_left) { dac_left--; return FW_DAC_BUSY; } return dac_ok ? FW_DAC_DONE : FW_DAC_FAILED; }
static bool send_cb(void *u, const uint8_t *p, unsigned n) { (void)u; (void)p; (void)n; return send_ok; }
static uint32_t now_cb(void *u) { (void)u; return now_us; }
static void dur_cb(void *u, uint32_t x) { (void)u; (void)x; }
static bool clr_cb(void *u) { (void)u; return rn(4) != 0; }
static void pa_cb(void *u, bool on) { (void)u; (void)on; }

#define VIOL(msg) do { violations++; if (violations < 20) fprintf(stderr, "VIOLATION %s at step %lu state=%d faults=%x out=%d cb=%d/%d cfg=%d\n", msg, steps, s.state, s.faults, s.output.out, out_cb, cfg_cb, s.output.config_valid); } while (0)

static void check(void) {
    if (s.output.out && !(s.state == FW_FIRING && s.configured)) VIOL("out sans FIRING/configure");
    if (out_cb != s.output.out) VIOL("sortie physique != etat logiciel (out)");
    if (cfg_cb != s.output.config_valid) VIOL("sortie physique != etat logiciel (config_valid)");
    if (s.state == FW_FAULT && (out_cb || cfg_cb)) VIOL("FAULT avec sortie active");
    if (s.state == FW_FIRING) fired_steps++;
    if (s.state > FW_FAULT) VIOL("etat invalide");
    if (!isfinite(s.measured_w[0]) || !isfinite(s.measured_w[1])) VIOL("mesure non finie");
    if (s.history_index >= FW_HISTORY_MS) VIOL("indice d'historique hors limite");
    if (fw_check_invariants(&s) != INV_OK) VIOL("invariant du produit viole");
    if (!fw_integrity_verify_critical(&s) || !fw_integrity_verify_calibration(&s)) VIOL("CRC d'integrite faux sans alteration");
}

static void feed_bytes(const uint8_t *p, size_t n) {
    for (size_t i = 0; i < n; i++) { now_us += 87; wire_feed(&parser, p[i], now_us); }
}
static void put_frame(uint8_t type, const uint8_t *pl, uint16_t n, uint32_t sq, uint32_t sid, bool corrupt_crc) {
    uint8_t f[WIRE_MAX_FRAME + 8];
    size_t len = wire_encode(f, sizeof f, type, sq, sid, pl, n);
    if (!len) return;
    if (corrupt_crc) f[len - 1] ^= 1u << rn(8);
    feed_bytes(f, len);
}
static void rand_config(uint8_t *p48) {
    fw_config c = { cal.id, cal.frequency_hz, 50u + rn(2000000), 1u + rn(1000), 0.1f + rf() * 20, 0.1f + rf() * 20, 0.1f + rf() * 20, 0.05f + rf() * 5, 1.9f * rf(), 190.0f * rf(), 0.72f * rf(), 50u + rn(250) };
    switch (rn(16)) {
    case 0: c.forward_peak_w = NAN; break;
    case 1: c.reflected_peak_w = INFINITY; break;
    case 2: c.short_average_w = -1; break;
    case 3: c.duration_us = 0; break;
    case 4: c.short_window_ms = 0; break;
    case 5: c.short_window_ms = 100000; break;
    case 6: c.host_timeout_ms = 0xffffffffu; break;
    case 7: c.mi_max = 1e30f; break;
    case 8: c.frequency_hz++; break;
    case 9: c.profile_id ^= 1; break;
    default: break;
    }
    memcpy(p48, &c, sizeof c);
}
static void host_cmd(void) {
    uint8_t pl[WIRE_MAX_PAYLOAD + 16]; uint16_t n = 0;
    uint8_t cmd = (uint8_t)(rn(8) == 0 ? rn(20) : 1 + rn(9));
    uint32_t sid = rn(10) == 0 ? rn(5) : session, sq = rn(12) == 0 ? rnd() : ++seq;
    switch (cmd) {
    case CMD_CONFIG: if (rn(8)) { n = 48; rand_config(pl); } else { n = (uint16_t)rn(130); for (unsigned i = 0; i < n; i++) pl[i] = (uint8_t)rn(256); } break;
    case CMD_START: n = rn(6) ? 4 : (uint16_t)rn(10); for (unsigned i = 0; i < n; i++) pl[i] = (uint8_t)rn(256); if (n == 4 && rn(2)) { uint32_t d = s.config_digest; memcpy(pl, &d, 4); } break;
    case CMD_PA_POWER: n = (uint16_t)(rn(8) ? 1 : rn(4)); for (unsigned i = 0; i < n; i++) pl[i] = (uint8_t)rn(3); break;
    case CMD_SESSION: n = rn(10) ? 0 : 3; sid = 1 + rn(4); if (rn(2)) { session = sid; seq = rn(1000); sq = seq; } break;
    default: n = rn(6) ? 0 : (uint16_t)rn(20); for (unsigned i = 0; i < n; i++) pl[i] = (uint8_t)rn(256); break;
    }
    if (cmd < 16) cmds_seen[cmd]++;
    put_frame(cmd, pl, n, sq, sid, rn(30) == 0);
}
static uint32_t rand_inputs(void) {
    uint32_t b = (ranges & 1 ? I_RANGE1 : 0) | (ranges & 2 ? I_RANGE2 : 0);
    if (rn(4) == 0) b ^= rnd() & 0x7f;
    if (rn(2)) b |= I_ARMED;
    if (rn(40) == 0) b |= I_OV;
    if (rn(40) == 0) b |= I_RF_PRESENT;
    if (rn(40) == 0) b |= I_GATE_IN | I_GATE_OUT;
    return b;
}
static void healthy_monitor(void) {
    uint16_t v[8] = { 0, 0, 0, 0, 0, 0, 3413, 2253 };
    for (unsigned j = 0; j < 4; j++) v[j + 2] = (uint16_t)(s.output.threshold_v[j] * 4096.0f / 3.0f + 0.5f);
    fw_monitor(&s, v, now_us);
}
static void step(void) {
    uint32_t r = rn(100);
    if (rn(500) == 0) now_us += 0x7fff0000u + rn(0x1000);    /* gros saut : debordement de l'horloge */
    else now_us += 1 + rn(rn(4) == 0 ? 20000 : 1500);
    if (r < 22) host_cmd();
    else if (r < 27) { uint8_t g[64]; unsigned n = 1 + rn(64); for (unsigned i = 0; i < n; i++) g[i] = rn(3) ? (uint8_t)rn(256) : (uint8_t)(rn(2) ? 0xa5 : 0x5a); feed_bytes(g, n); }
    else if (r < 40) fw_inputs(&s, rand_inputs());
    else if (r < 52) { for (unsigned i = 0; i < 8; i++) fw_sample(&s, (uint16_t)(rn(20) == 0 ? rn(65536) : rn(rn(2) ? 4091 : 300)), (uint16_t)(rn(20) == 0 ? rn(65536) : rn(300))); }
    else if (r < 60) { if (rn(3)) healthy_monitor(); else { uint16_t v[8]; for (unsigned i = 0; i < 8; i++) v[i] = (uint16_t)(rn(10) == 0 ? rn(65536) : rn(4096)); fw_monitor(&s, v, now_us); } }
    else if (r < 74) fw_tick_ms(&s, now_us, rn(6) == 0 ? rn(3000) : rn(1001), rn(8) == 0 ? rn(2000) : rn(6));
    else if (r < 86) { fw_dac_service(&s, now_us); fw_poll(&s, now_us); app_pa_poll(&a); }
    else if (r < 90) { uint16_t raw[4]; for (unsigned i = 0; i < 4; i++) raw[i] = (uint16_t)(rn(10) == 0 ? rn(65536) : 500 + rn(3000)); fw_rails(&s, raw, (uint16_t)(rn(10) == 0 ? rn(5000) : 1500 + rn(40)), (uint16_t)(rn(10) == 0 ? rn(5000) : 1502), now_us); }
    else if (r < 92) fw_conditions(&s, rnd(), now_us);
    else if (r < 93) fw_vdet(&s, (uint16_t)rn(65536), now_us);
    else if (r < 94) { send_ok = rn(3) != 0; }
    else if (r < 95) { dac_ok = rn(3) != 0; }
    else if (r < 96) { app_status(&a); app_conditions(&a); app_rails(&a); app_detect(&a); app_tr(&a, rnd(), rnd(), rnd(), rnd(), rnd()); }
    else if (r < 97) { fw_heartbeat(&s, now_us); }
    else if (r < 98) { fw_stop(&s); }
    else { (void)fw_clear(&s, now_us); }
    check();
    steps++;
}
/* Chemin nominal jusqu'a FIRING, puis perturbations : atteint les etats profonds que le hasard seul n'atteint pas. */
static void warm_and_arm(void) {
    for (unsigned i = 0; i < 10010; i++) { now_us += 1000; s.last_adc_us = now_us; s.last_monitor_us = now_us; fw_inputs(&s, (ranges & 1 ? I_RANGE1 : 0) | (ranges & 2 ? I_RANGE2 : 0)); fw_tick_ms(&s, now_us, 0, 0); if (i % 8 == 0) healthy_monitor(); fw_poll(&s, now_us); }
    fw_heartbeat(&s, now_us);
    fw_config c = { cal.id, cal.frequency_hz, 1000000, 100, 10, 10, 10, 1, 1.9f, 190, .72f, 250 };
    if (fw_configure(&s, &c, 0x12345678, now_us)) {
        configs_ok++;
        for (unsigned i = 0; i < 40; i++) { now_us += 1000; s.last_adc_us = now_us; fw_heartbeat(&s, now_us); fw_inputs(&s, (ranges & 1 ? I_RANGE1 : 0) | (ranges & 2 ? I_RANGE2 : 0)); fw_tick_ms(&s, now_us, 0, 0); if (i % 8 == 0) healthy_monitor(); fw_dac_service(&s, now_us); fw_poll(&s, now_us); }
        fw_inputs(&s, (ranges & 1 ? I_RANGE1 : 0) | (ranges & 2 ? I_RANGE2 : 0) | I_ARMED); s.last_adc_us = now_us; fw_poll(&s, now_us);
        if (fw_start(&s, 0x12345678, now_us)) starts_ok++;
    }
}
int main(int argc, char **argv) {
    unsigned long total = argc > 1 ? strtoul(argv[1], 0, 10) : 2000000ul;
    unsigned long restart = argc > 3 ? strtoul(argv[3], 0, 10) : 20000ul;
    if (argc > 2) rng ^= (uint64_t)strtoull(argv[2], 0, 10) * 0x9e3779b97f4a7c15ull;
    cal = fw_profile;
    fw_io io = { output, range_cb, dac_start, dac_step, 0 };
    now_us = 0xfffff000u;    /* demarre juste avant le debordement de l'horloge */
    fw_init(&s, &cal, &io, true, now_us);
    app_init(&a, &s, send_cb, now_cb, dur_cb, clr_cb, 0);
    app_set_pa_power(&a, pa_cb);
    wire_init(&parser, app_command, &a);
    for (unsigned long i = 0; i < total; i++) {
        if (i % restart == 0) {                         /* re-demarrage periodique : nouveau chemin nominal */
            if (i) { fw_init(&s, &cal, &io, true, now_us); app_init(&a, &s, send_cb, now_cb, dur_cb, clr_cb, 0); app_set_pa_power(&a, pa_cb); wire_init(&parser, app_command, &a); }
            send_ok = true; dac_ok = true; ranges = 0;
            warm_and_arm(); check();
        }
        step();
        if (s.state == FW_FIRING && rn(20) == 0) { for (unsigned k = 0; k < 40; k++) step(); }
    }
    printf("fuzz: %lu pas, %lu violations ; configurations acceptees %lu ; tirs demarres %lu ; pas en FIRING %lu\n", steps, violations, configs_ok, starts_ok, fired_steps);
    printf("commandes vues:"); for (int i = 0; i < 16; i++) printf(" %d:%lu", i, cmds_seen[i]); printf("\n");
    return violations ? 1 : 0;
}
