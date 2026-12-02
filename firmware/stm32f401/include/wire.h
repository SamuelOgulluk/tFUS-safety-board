/*
 * Couche de tramage binaire PC <-> carte de securite (voir `PROTOCOL.md`).
 *
 * Format d'une trame (little-endian, 18 octets d'en-tete/pied + charge utile) :
 *   [0..1]   Synchronisation : 0xA5, 0x5A
 *   [2]      Version         : 1
 *   [3]      Type            : CMD_* (PC -> carte) ou MSG_* (carte -> PC)
 *   [4..5]   Longueur N      : uint16_t (0 .. WIRE_MAX_PAYLOAD)
 *   [6..9]   Sequence        : uint32_t strictement croissante (modulo 2^32)
 *   [10..13] Session         : uint32_t identifiant la session PC active
 *   [14..14+N-1] Charge utile (N octets)
 *   [14+N..17+N] CRC32 ISO-HDLC couvrant les octets [2 .. 14+N-1]
 */

#ifndef FW_WIRE_H
#define FW_WIRE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* ============================================================================
 * 1. Tailles de trame et identifiants de messages
 * ============================================================================ */

#define WIRE_MAX_PAYLOAD 128u
#define WIRE_OVERHEAD    18u
#define WIRE_MAX_FRAME   (WIRE_MAX_PAYLOAD + WIRE_OVERHEAD)

/* Codes de commandes (PC -> carte) et messages (carte -> PC). */
enum {
    CMD_STATUS     = 1,    /* Demande un MSG_STATUS immediat                     */
    CMD_SESSION    = 2,    /* Ouvre une session PC (au repos uniquement)         */
    CMD_CONFIG     = 3,    /* Envoie fw_config (48 octets) et lance la config    */
    CMD_START      = 4,    /* Demarre le tir (charge utile = digest 4 octets)    */
    CMD_STOP       = 5,    /* Arret normal (toujours accepte, meme hors session) */
    CMD_HEARTBEAT  = 6,    /* Maintien de liaison PC                             */
    CMD_CLEAR      = 7,    /* Acquitte un etat FW_FAULT                          */
    CMD_ESTOP      = 8,    /* Arret d'urgence verrouille + ouvre contacteur PA   */
    CMD_PA_POWER   = 9,    /* Commande contacteur secteur ampli (0=OFF, 1=ON)    */

    MSG_STATUS     = 0x80, /* Etat complet du coeur (96 octets)                  */
    MSG_ACK        = 0x81, /* Acquittement positif d'une commande (20 octets)    */
    MSG_ERROR      = 0x82, /* Refus d'une commande (20 octets)                   */
    MSG_TR         = 0x83, /* Evenement declencheur IRM TR (20 octets)           */
    MSG_RAILS      = 0x84, /* Rails mesures par le MCU (28 octets)               */
    MSG_DETECT     = 0x85, /* Seuil V_DET_HI_MON (12 octets)                     */
    MSG_CONDITIONS = 0x86  /* Conditions d'armement CLEAR_N (12 octets)          */
};

/* ============================================================================
 * 2. Structure du decodeur flux octet par octet
 * ============================================================================ */

typedef void (*wire_callback)(void *user, uint8_t type, uint32_t sequence,
                              uint32_t session, const uint8_t *payload, uint16_t length);

typedef struct {
    uint8_t data[WIRE_MAX_FRAME]; /* Tampon de reception de la trame en cours    */
    uint16_t used;                /* Nombre d'octets deja recus dans `data`      */
    uint16_t expected;            /* Taille totale attendue (connue a l'octet 6) */
    uint32_t last_byte_us;        /* Horodatage du dernier octet (timeout 50 ms) */
    uint32_t errors;              /* Compteur de trames corrompues ou expirees   */
    wire_callback callback;       /* Appele sur chaque trame valide (CRC OK)     */
    void *user;
} wire_parser;

/* ============================================================================
 * 3. Interface publique
 * ============================================================================ */

uint32_t wire_crc32(const uint8_t *data, size_t length);

void wire_init(wire_parser *parser, wire_callback callback, void *user);

void wire_feed(wire_parser *parser, uint8_t byte, uint32_t now_us);

size_t wire_encode(uint8_t *dst, size_t capacity, uint8_t type,
                   uint32_t sequence, uint32_t session,
                   const uint8_t *payload, uint16_t length);

/* Lecture / ecriture d'un entier 32 bits non signe en little-endian. */
uint32_t wire_u32(const uint8_t *src);
void wire_put32(uint8_t *dst, uint32_t value);

/* Arithmetique de numero de sequence (RFC 1982) : vrai si `next` suit `previous`. */
bool wire_new_sequence(uint32_t previous, uint32_t next);

#endif /* FW_WIRE_H */
