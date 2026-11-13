// SPDX-License-Identifier: GPL-2.0-only
#include "kops_fixture.h"
typedef unsigned long long u64;
KOPS_ENTRY u64 kops_control(u64 input)
{
    __asm__ volatile(
        "771:\n"
#if CASE == 7
        ".byte 0x90, 0x90\n"
#elif CASE == 10
        "ud2; nop\n"
#elif CASE == 11
        ".byte 0x90, 0x90, 0x90, 0x90\n"
#elif CASE == 3
        "lfence\n"
#else
        ".byte 0x90, 0x90, 0x90\n"
#endif
        ".pushsection .altinstr_replacement,\"ax\"\n774:\n"
#if CASE == 0 || CASE == 4 || CASE == 9 || CASE == 11
        "clac\n"
#elif CASE == 1
        "stac\n"
#elif CASE == 2
        "lfence\n"
#elif CASE == 3
        "mfence\n"
#elif CASE == 5
        /* Empty replacement: Linux fills the original interval with NOPs. */
#elif CASE == 6
        "hlt\n"
#elif CASE == 10
        "nop; nop\n"
#else
        "clac\n"
#endif
        "775:\n"
#if CASE == 4 || CASE == 11
        "776: stac\n777:\n"
#endif
        ".popsection\n.pushsection .altinstructions,\"aM\",@progbits,14\n"
#if CASE == 8
        ".long kops_external_patch_site - .\n"
#elif CASE == 10
        ".long 771b+1 - .\n"
#else
        ".long 771b - .\n"
#endif
        ".long 774b - .\n"
#if CASE == 9
        ".long 308 + 0x20000\n"
#elif CASE == 1
        ".long 308 + 0x10000\n"
#else
        ".long 308\n"
#endif
#if CASE == 10
        ".byte 2\n"
#else
        ".byte 3\n"
#endif
        ".byte 775b-774b\n"
#if CASE == 4 || CASE == 11
#if CASE == 11
        ".long 771b+1 - .\n"
#else
        ".long 771b - .\n"
#endif
        ".long 776b - .\n.long 308\n.byte 3\n.byte 777b-776b\n"
#endif
        ".popsection\n" : : : "memory");
    return input + 7;
}
