// SPDX-License-Identifier: GPL-2.0-only
/* Load-only. The builder binds implicit x86 registers in the retained LLVM IR. */
#include "kops_fixture.h"
typedef unsigned long long u64;
KOPS_ENTRY u64 kops_control(u64 input)
{
    u64 low, high;
#if CASE >= 16
#if CASE == 18 || CASE == 19 || CASE == 21
    __asm__ volatile(
#if CASE == 19
                     "wrgsbase %0"
#elif CASE == 21
                     "wrfsbase %k0"
#else
                     "wrfsbase %0"
#endif
                     : : "r"(input) : "memory");
    return input + 7;
#else
    __asm__ volatile(
#if CASE == 17
                     "rdgsbase %0"
#elif CASE == 20
                     "rdfsbase %k0"
#elif CASE == 23
                     ".byte 0xf2,0x48,0x0f,0xae,0xc0"
#else
                     "rdfsbase %0"
#endif
#if CASE == 22
                     "; nop"
#endif
                     : "=r"(low));
#if CASE == 24
    return *(volatile u64 *)low;
#else
    return low + input;
#endif
#endif
#elif CASE == 10 || CASE == 13
    __asm__ volatile("rdpmc" : "=r"(low), "=r"(high) : "r"(input));
#elif CASE == 11 || CASE == 14
    __asm__ volatile("xgetbv" : "=r"(low), "=r"(high) : "r"(input));
#elif CASE == 12 || CASE == 15
    __asm__ volatile("xsetbv"
#if CASE == 15
                     "; nop"
#endif
                     : : "r"(input), "r"(input), "r"(input));
    return input + 7;
#elif CASE == 0 || CASE == 6 || CASE == 8
    __asm__ volatile("rdmsr" : "=r"(low), "=r"(high) : "r"(input));
#if CASE == 8
    return *(volatile u64 *)low;
#endif
#elif CASE == 1
    __asm__ volatile("wrmsr" : : "r"(input), "r"(input), "r"(input));
    return input + 7;
#elif CASE == 2
    u64 second, fourth;
    __asm__ volatile("cpuid" : "=r"(low), "=r"(second), "=r"(high), "=r"(fourth)
                     : "r"(input), "r"((u64)0));
    return low + second + high + fourth;
#elif CASE == 3
    __asm__ volatile("rdtsc" : "=r"(low), "=r"(high));
#elif CASE == 4
    u64 auxiliary;
    __asm__ volatile("rdtscp" : "=r"(low), "=r"(high), "=r"(auxiliary));
    return low + high + auxiliary;
#elif CASE == 5
    __asm__ volatile("sysretq" : : "r"(input));
    return input + 7;
#elif CASE == 7
    __asm__ volatile("rdmsr; nop" : "=r"(low), "=r"(high) : "r"(input));
#else
    __asm__ volatile("wrmsr; rdmsr" : "=r"(low), "=r"(high)
                     : "r"(input), "r"(input), "r"(input));
#endif
    return low + high + input;
}
