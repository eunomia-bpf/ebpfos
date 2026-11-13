// SPDX-License-Identifier: GPL-2.0-only
/* Normal-load controls only: no device port is accessed. */
#include "kops_fixture.h"
typedef unsigned long long u64;
KOPS_ENTRY u64 kops_control(unsigned short input)
{
#if CASE == 0 || CASE == 2 || CASE == 7
    unsigned char value;
#elif CASE == 1 || CASE == 3
    unsigned short value;
#else
    u64 value;
#endif
#if CASE == 2
    __asm__ volatile(".byte 0xe4, 0x80" : "=r"(value));
#elif CASE == 3
    __asm__ volatile(".byte 0x66, 0xe5, 0x80" : "=r"(value));
#elif CASE == 1 || CASE == 5
    __asm__ volatile(".byte 0x66, 0xed" : "=r"(value) : "r"(input));
#else
    __asm__ volatile(".byte 0xec" : "=r"(value) : "r"(input));
#endif
#if CASE == 7
    return *(volatile u64 *)(u64)value;
#else
    return value;
#endif
}
