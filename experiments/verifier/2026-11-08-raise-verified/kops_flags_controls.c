// SPDX-License-Identifier: GPL-2.0-only
/* Load-only: flags effects keep the source's CPU-context assumptions. */
#include "kops_fixture.h"
typedef unsigned long long u64;
KOPS_ENTRY u64 kops_control(u64 input)
{
    u64 flags;
#if CASE == 2 || CASE == 5
    __asm__ volatile("pushq %0; popfq" : : "r"(input) : "memory", "cc");
    return input + 7;
#elif CASE == 6
    __asm__ volatile("pushfq" : : : "memory");
    return input + 7;
#elif CASE == 8
    __asm__ volatile("pushq %0; popfq; pushq %0" : : "r"(input) : "memory", "cc");
    return input + 7;
#elif CASE == 9
    __asm__ volatile(".byte 0x66; pushfq; popq %0" : "=r"(flags) : : "memory");
#elif CASE == 1
    __asm__ volatile("pushfq; popq %0; cli" : "=r"(flags) : : "memory");
#else
    __asm__ volatile("pushfq; popq %0" : "=r"(flags) : : "memory");
#endif
#if CASE == 7
    return *(volatile u64 *)flags;
#elif CASE == 10
    if (flags)
        return *(volatile u64 *)input;
    return 0;
#else
    return flags + input;
#endif
}
