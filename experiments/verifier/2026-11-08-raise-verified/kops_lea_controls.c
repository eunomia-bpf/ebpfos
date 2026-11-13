// SPDX-License-Identifier: GPL-2.0-only
#include "kops_fixture.h"
typedef unsigned long long u64;
struct bug_entry { int bug_addr_disp, format_disp; unsigned short flags; };
KOPS_ENTRY u64 kops_control(u64 input)
{
    u64 value;
#if CASE == 1 || CASE == 2 || CASE == 3 || CASE == 5 || CASE == 9
    struct bug_entry *record;
    __asm__ volatile("lea 2f"
#if CASE == 5
        "+1"
#endif
        "(%%rip), %0\n.pushsection __bug_table,\"aw\"\n2:\n"
#if CASE == 9
        ".byte 0\n"
#else
        ".long 0\n.long 0\n.word 1\n.space 2\n"
#endif
        ".popsection\n" : "=r"(record));
#if CASE == 2
    return input + 7;
#elif CASE == 3
    return record->bug_addr_disp + input;
#elif CASE == 5
    return (u64)record + input;
#else
    return record->flags + input;
#endif
#elif CASE == 4
    __asm__ volatile("lea jiffies(%%rip), %0" : "=r"(value));
#elif CASE == 7
    __asm__ volatile("1: lea 0(%%rip), %0\n.reloc 1b, R_X86_64_16, 0" : "=r"(value));
#elif CASE == 8
    __asm__ volatile("lea (%1), %0" : "=r"(value) : "r"(input));
#else
    __asm__ volatile("lea 0(%%rip), %0" : "=r"(value));
#if CASE == 6
    return *(volatile u64 *)value;
#endif
#endif
    return value + input;
}
