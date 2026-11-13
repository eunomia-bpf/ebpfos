// SPDX-License-Identifier: GPL-2.0-only
/* Load/JIT controls; CPU translation and cache effects are not executed. */
#include "kops_fixture.h"
typedef unsigned long long u64;
KOPS_ENTRY u64 kops_control(u64 input)
{
    u64 value;
#if CASE == 0
    __asm__ volatile("movq %%cr0, %0" : "=r"(value));
#elif CASE == 1
    __asm__ volatile("movq %%cr2, %0" : "=r"(value));
#elif CASE == 2 || CASE == 7 || CASE == 10
    __asm__ volatile("movq %%cr3, %0" : "=r"(value));
#elif CASE == 3
    __asm__ volatile("movq %%cr4, %0" : "=r"(value));
#elif CASE == 4
    __asm__ volatile("movq %%cr8, %0" : "=r"(value));
#elif CASE == 5
    __asm__ volatile("movq %0, %%cr3" : : "r"(input) : "memory");
    return input;
#elif CASE == 6
    __asm__ volatile("wbinvd" : : : "memory");
    return input;
#elif CASE == 8
    __asm__ volatile("movq %%cr3, %0; nop" : "=r"(value));
#else
    __asm__ volatile(".byte 0x0f, 0x20, 0xc8" : "=r"(value));
#endif
#if CASE == 7
    return *(volatile u64 *)value;
#elif CASE == 10
    if (value)
        return *(volatile u64 *)input;
    return 0;
#else
    return value;
#endif
}
