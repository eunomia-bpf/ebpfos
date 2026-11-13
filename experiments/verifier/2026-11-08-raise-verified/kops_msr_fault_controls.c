// SPDX-License-Identifier: GPL-2.0-only
/* Load-only: preserve the original local Linux exception-table relocations. */
#include "kops_fixture.h"
typedef unsigned long long u64;
KOPS_ENTRY u64 kops_control(u64 input)
{
    u64 low, high;
    __asm__ volatile(
        "771:\n"
#if CASE == 1 || CASE == 4
        "wrmsr\n"
#elif CASE == 5
        "cpuid\n"
#else
        "rdmsr\n"
#endif
        "772:\n.pushsection __ex_table,\"a\",@progbits\n.balign 4\n"
#if CASE == 4
        ".long 771b+1 - .\n"
#else
        ".long 771b - .\n"
#endif
#if CASE == 3
        ".long 771b+1 - .\n"
#elif CASE == 7
        ".long kops_external_recovery - .\n"
#else
        ".long 772b - .\n"
#endif
#if CASE == 1 || CASE == 2 || CASE == 4
        ".long 8\n"
#elif CASE == 6
        ".long 9 + 0x100\n"
#else
        ".long 9\n"
#endif
        ".popsection\n"
#if CASE == 1 || CASE == 4
        : : "r"(input), "r"(input), "r"(input));
    return input + 7;
#elif CASE == 5
        : "=r"(low), "=r"(high) : "r"(input));
#else
        : "=r"(low), "=r"(high) : "r"(input));
#endif
    return low + high + input;
}
