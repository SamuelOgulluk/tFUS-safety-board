/*
 * CRC32 ISO-HDLC (Ethernet / zlib / protocole de liaison).
 *
 * Parametres normalises :
 *   - polynome reflechi : 0xEDB88320
 *   - valeur initiale   : 0xFFFFFFFF
 *   - XOR final         : 0xFFFFFFFF
 *   - vecteur de test   : CRC32("123456789") == 0xCBF43926
 *
 * Utilise par le protocole serie (trames), le scellement des donnees critiques
 * en RAM et la verification de la calibration en flash.
 */

#ifndef FW_CRC32_H
#define FW_CRC32_H

#include <stddef.h>
#include <stdint.h>

uint32_t fw_crc32(const uint8_t *data, size_t length);

#endif /* FW_CRC32_H */
