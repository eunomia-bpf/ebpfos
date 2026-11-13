// SPDX-License-Identifier: GPL-2.0-only
/* Load-only: all original registers and initialized stack bytes survive. */
#include "kops_fixture.h"
typedef unsigned long long u64;
KOPS_ENTRY u64 kops_control(u64 input)
{
    volatile u64 words[2] = {input, ~input};
#if CASE == 0
    __asm__ volatile("cli" : : : "memory");
#elif CASE == 1
    __asm__ volatile("sti" : : : "memory");
#elif CASE == 2
    __asm__ volatile("pause" : : : "memory");
#elif CASE == 3
    __asm__ volatile("lfence" : : : "memory");
#elif CASE == 4
    __asm__ volatile("mfence" : : : "memory");
#elif CASE == 5
    __asm__ volatile("sfence" : : : "memory");
#elif CASE == 6
    __asm__ volatile("stac; clac" : : : "memory");
#elif CASE == 7
    __asm__ volatile("ud2; nop" : : : "memory");
#elif CASE == 8
    __asm__ volatile("clc" : : : "cc");
#else
    __asm__ volatile("hlt" : : : "memory");
#endif
    return words[0] ^ words[1];
}
