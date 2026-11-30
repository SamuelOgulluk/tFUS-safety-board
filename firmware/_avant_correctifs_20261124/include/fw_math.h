#ifndef FW_MATH_H
#define FW_MATH_H
#include <stdint.h>
static inline int fw_isfinite(float x){union{float f;uint32_t u;}v={x};return(v.u&0x7f800000u)!=0x7f800000u;}
static inline float fw_min(float a,float b){return a<b?a:b;}
#define isfinite fw_isfinite
#define fminf fw_min
#define fabsf __builtin_fabsf
#define sqrtf __builtin_sqrtf
#endif
