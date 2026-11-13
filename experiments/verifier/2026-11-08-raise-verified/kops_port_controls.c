// SPDX-License-Identifier: GPL-2.0-only
/* Load-only: no port access is executed by these controls. */
#include "kops_fixture.h"
typedef unsigned long long u64;
KOPS_ENTRY u64 kops_control(u64 input)
{
#if CASE == 0 || CASE == 8
    __asm__ volatile(".byte 0xe6, 0x80" : : "r"(input));
#elif CASE == 1
    __asm__ volatile(".byte 0xee" : : "r"(input), "r"(input));
#elif CASE == 2
    __asm__ volatile(".byte 0xef" : : "r"(input), "r"(input));
#elif CASE == 3
    __asm__ volatile(".byte 0x66, 0xef" : : "r"(input), "r"(input));
#elif CASE == 7
    __asm__ volatile(".byte 0xe6, 0x80; nop" : : "r"(input));
#else
    u64 value;
#if CASE == 5
    __asm__ volatile(".byte 0xe5, 0x80" : "=r"(value));
#elif CASE == 6
    __asm__ volatile(".byte 0xec" : "=r"(value) : "r"(input));
#else
    __asm__ volatile(".byte 0xed" : "=r"(value) : "r"(input));
#endif
#if CASE == 9
    return *(volatile u64 *)value;
#else
    return value + input;
#endif
#endif
    return input + 7;
}
