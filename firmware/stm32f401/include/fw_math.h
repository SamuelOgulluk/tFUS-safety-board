/*
 * Utilitaires mathematiques minimaux pour compilation freestanding (sans libm).
 *
 * Fournit des primitives IEEE-754 binary32 et les intrinseques FPU Cortex-M4F
 * utilisees par le coeur de securite (`safety_core.c`) sans dependre d'errno.
 */

#ifndef FW_MATH_H
#define FW_MATH_H

#include <stdint.h>

/* ============================================================================
 * 1. Constantes IEEE-754 (simple precision, 32 bits)
 * ============================================================================ */

/* Masque des 8 bits d'exposant (bits 23..30) : tous a 1 => +/-Inf ou NaN. */
#define FW_IEEE754_EXP_MASK 0x7F800000u

/* ============================================================================
 * 2. Primitives inline
 * ============================================================================ */

/* Retourne non-nul si `x` est fini (ni infini, ni NaN). */
static inline int fw_isfinite(float x)
{
    union {
        float f;
        uint32_t u;
    } bits = { x };

    return (bits.u & FW_IEEE754_EXP_MASK) != FW_IEEE754_EXP_MASK;
}

/* Retourne le minimum de deux flottants (sans gestion d'errno). */
static inline float fw_min(float a, float b)
{
    return (a < b) ? a : b;
}

/* ============================================================================
 * 3. Alias compatibles avec <math.h>
 * ============================================================================ */

#define isfinite fw_isfinite
#define fminf    fw_min
#define fabsf    __builtin_fabsf
#define sqrtf    __builtin_sqrtf

#endif /* FW_MATH_H */
