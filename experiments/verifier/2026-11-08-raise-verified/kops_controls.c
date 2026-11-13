// SPDX-License-Identifier: GPL-2.0-only
/* Load-only controls. No trap or unsupported machine instruction is executed. */
#include "kops_fixture.h"
typedef unsigned long long u64;
struct kops_value { u64 value; };

#if CASE == 8
KOPS_ENTRY u64 kops_control(struct kops_value *input)
#else
KOPS_ENTRY u64 kops_control(u64 input)
#endif
{
#if CASE == 1
    __asm__ volatile("1: ud2\n"
        ".pushsection __bug_table,\"aw\"\n"
        "2: .long 1b-.\n.long 0\n.word 1\n.org 2b+12\n.popsection\n");
#elif CASE == 2
    if (input & 1)
        __asm__ volatile("ud2");
    __asm__ volatile("ud2");
#elif CASE == 3
    __asm__ volatile("ud2" : : : "memory");
#elif CASE == 4
    __asm__ volatile("hlt");
#elif CASE == 5
    __asm__ volatile("ud2; nop");
#elif CASE == 6
    __asm__ volatile("ud2\n.pushsection .altinstructions,\"a\"\n.byte 0\n.popsection");
#elif CASE == 9
    /* The unrelocated bytes spell UD2, but the linked opcode is different. */
    __asm__ volatile("1: ud2\n.reloc 1b, R_X86_64_16, 0");
#else
    __asm__ volatile("ud2");
#endif
#if CASE == 7
    return *(volatile u64 *)input;
#elif CASE == 8
    return input->value;
#else
    return input + 7;
#endif
}
