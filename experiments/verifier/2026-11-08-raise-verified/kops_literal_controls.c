// SPDX-License-Identifier: GPL-2.0-only
#include "kops_fixture.h"
typedef unsigned long long u64;
KOPS_ENTRY u64 kops_control(u64 input)
{
    __asm__ volatile("1: ud2\n"
#if CASE == 0
        ".pushsection .rodata.bpf.native,\"a\",@progbits\n"
#elif CASE == 1
        ".pushsection .rodata.str1.1,\"aMS\",@progbits,1\n"
#elif CASE == 2
        ".pushsection .rodata.bpf.native,\"aw\",@progbits\n"
#elif CASE == 3
        ".pushsection .data,\"a\",@progbits\n"
#elif CASE == 4
        ".pushsection .text.literal,\"ax\",@progbits\n"
#else
        ".pushsection .rodata.bpf.native,\"a\",@nobits\n"
#endif
#if CASE == 5
        "3: .zero 16\n"
#else
        "3: .asciz \"native literal\"\n"
#endif
        ".popsection\n.pushsection __bug_table,\"aw\"\n"
        "2: .long 1b-.\n.long 3b-.\n.word 1\n.org 2b+12\n.popsection\n");
    return input + 7;
}
