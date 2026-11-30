#ifndef FW_CRC32_H
#define FW_CRC32_H

#include <stddef.h>
#include <stdint.h>

/*
 * CRC32 ISO-HDLC (le CRC32 d'Ethernet et de zlib).
 *
 *   polynome reflechi 0xEDB88320, valeur initiale 0xFFFFFFFF, XOR final 0xFFFFFFFF.
 *   Verification : le CRC de la chaine ASCII "123456789" vaut 0xCBF43926.
 *
 * Utilise par le protocole (trames), par la verification d'integrite des
 * donnees critiques et par celle de la calibration.
 */
uint32_t fw_crc32(const uint8_t *data, size_t length);

#endif
