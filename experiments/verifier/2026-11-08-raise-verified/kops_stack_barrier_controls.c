// SPDX-License-Identifier: GPL-2.0-only
#include "kops_fixture.h"
typedef unsigned long long u64;
KOPS_ENTRY u64 kops_control(u64 input)
{
#if CASE == 0
    __asm__ volatile("lock; addl $0, -4(%%rsp)" : : : "memory", "cc");
#elif CASE == 1
    __asm__ volatile("lock; addl $0, -4(%%rsp); mfence" : : : "memory", "cc");
#elif CASE == 2
    __asm__ volatile("1: lock; addl $0, -4(%%rsp)\n2:\n"
        ".pushsection .altinstructions,\"a\"\n.long 1b-.\n.long 3f-.\n.long 0\n.byte 2b-1b\n.byte 4f-3f\n.popsection\n"
        ".pushsection .altinstr_replacement,\"ax\"\n3: mfence\n4:\n.popsection\n" : : : "memory", "cc");
#elif CASE == 3
    __asm__ volatile("sti; hlt" : : : "memory", "cc");
#elif CASE == 4
    __asm__ volatile("lock; addl $1, -4(%%rsp)" : : : "memory", "cc");
#elif CASE == 5
    __asm__ volatile("lock; addl $0, -8(%%rsp)" : : : "memory", "cc");
#elif CASE == 6
    __asm__ volatile("lock; addl $0, (%0)" : : "r"(input) : "memory", "cc");
#else
    __asm__ volatile("1: lock; addl $0, -4(%%rsp)\n2:\n"
        ".pushsection .altinstructions,\"a\"\n.long 1b+1-.\n.long 3f-.\n.long 0\n.byte 2b-1b\n.byte 4f-3f\n.popsection\n"
        ".pushsection .altinstr_replacement,\"ax\"\n3: mfence\n4:\n.popsection\n" : : : "memory", "cc");
#endif
    return input + 7;
}
