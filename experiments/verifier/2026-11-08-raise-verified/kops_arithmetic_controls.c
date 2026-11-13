// SPDX-License-Identifier: GPL-2.0-only
#include "kops_fixture.h"
typedef unsigned long long u64;
struct kops_value { u64 value; };
#if CASE == 12
KOPS_ENTRY u64 kops_control(u64 input, u64 index)
{
    __asm__ volatile("addq %1, (%0)" : : "r"(input), "r"(index) : "memory", "cc");
    return index;
}
#else
KOPS_ENTRY u64 kops_control(struct kops_value *input, u64 index)
{
    u64 before = input->value;
#if CASE == 0
    __asm__ volatile("addq $7, %0" : "+m"(input->value) : : "cc");
#elif CASE == 1
    __asm__ volatile("subl $3, %0" : "+m"(*(unsigned int *)input) : : "cc");
#elif CASE == 2
    __asm__ volatile("xorb $1, %0" : "+m"(*(unsigned char *)input) : : "cc");
#elif CASE == 3
    __asm__ volatile("addq %1, %0" : "+m"(input->value) : "r"(index) : "cc");
#elif CASE == 4
    __asm__ volatile("subl %1, %0" : "+m"(*(unsigned int *)input) : "r"((unsigned int)index) : "cc");
#elif CASE == 5
    __asm__ volatile("andb %1, %0" : "+m"(*(unsigned char *)input) : "r"((unsigned char)index) : "cc");
#elif CASE == 6
    __asm__ volatile("btsq $7, %0" : "+m"(input->value) : : "cc");
#elif CASE == 7
    __asm__ volatile("btrq $40, %0" : "+m"(input->value) : : "cc");
#elif CASE == 8
    __asm__ volatile("btcq %1, %0" : "+m"(input->value) : "r"(index & 63) : "cc");
#elif CASE == 9
    __asm__ volatile("btsl %1, %0" : "+m"(*(unsigned int *)input) : "r"((unsigned int)index & 31) : "cc");
#elif CASE == 13
    __asm__ volatile("btsq %1, %0" : "+m"(input->value) : "r"(index) : "cc");
#elif CASE == 14
    __asm__ volatile("addq %1, %0" : "+m"(input->value) : "r"(input) : "cc");
#elif CASE == 16
    __asm__ volatile("btcq %1, %0" : "+m"(input->value) : "r"((u64)64) : "cc");
#else
    __asm__ volatile(
        ".pushsection .smp_locks,\"a\",@progbits\n.balign 4\n"
#if CASE == 15
        ".long 771f+1 - .\n"
#elif CASE == 17
        ".long kops_external_lock_site - .\n"
#else
        ".long 771f - .\n"
#endif
        ".popsection\n771: lock; "
#if CASE == 11
        "btsq $5, %0"
#else
        "incq %0"
#endif
        : "+m"(input->value) : : "cc");
#endif
    return before + input->value;
}
#endif
