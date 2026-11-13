// SPDX-License-Identifier: GPL-2.0-only
#include "kops_fixture.h"
typedef unsigned long long u64;
struct kops_value { u64 value; };
#if CASE == 13
KOPS_ENTRY u64 kops_control(u64 input, u64 index)
{
    __asm__ volatile("lock; incw (%0)" : : "r"(input) : "memory", "cc");
    return index;
}
#else
KOPS_ENTRY u64 kops_control(struct kops_value *input, u64 index)
{
    u64 value = index;
    _Bool condition = 0;
#if CASE == 0
    __asm__ volatile("lock; incw %0" : "+m"(*(unsigned short *)input) : : "cc");
#elif CASE == 1
    __asm__ volatile("lock; decw %0" : "+m"(*(unsigned short *)input) : : "cc");
#elif CASE == 2
    __asm__ volatile("orw $1,%0" : "+m"(*(unsigned short *)input) : : "cc");
#elif CASE == 3
    __asm__ volatile("andw $-2,%0" : "+m"(*(unsigned short *)input) : : "cc");
#elif CASE == 4
    __asm__ volatile("xorw %w1,%0" : "+m"(*(unsigned short *)input) : "r"(index) : "cc");
#elif CASE == 5
    __asm__ volatile("addw %w1,%0" : "+m"(*(unsigned short *)input) : "r"(index) : "cc");
#elif CASE == 6
    __asm__ volatile("subw $2,%0" : "+m"(*(unsigned short *)input) : : "cc");
#elif CASE == 7
    __asm__ volatile("lock; xaddw %w1,%0" : "+m"(*(unsigned short *)input), "+r"(value) : : "cc");
#elif CASE == 8
    __asm__ volatile("xchgw %w1,%0" : "+m"(*(unsigned short *)input), "+r"(value) : : "cc");
#elif CASE == 9
    __asm__ volatile("lock; cmpxchgw %w2,%1" : "+r"(value), "+m"(*(unsigned short *)input) : "r"((u64)7) : "cc");
#elif CASE == 10 || CASE == 12
    __asm__ volatile("btw %w2,%1" : "=r"(condition) : "m"(*(unsigned short *)input), "r"(CASE == 10 ? index & 15 : index) : "cc");
#elif CASE == 11
    __asm__ volatile("orw $1,%%gs:__softirq_pending" : : : "memory", "cc");
#elif CASE == 14
    __asm__ volatile("orw $1,%%fs:__softirq_pending" : : : "memory", "cc");
#else
    __asm__ volatile("orw $1,%0; nop" : "+m"(*(unsigned short *)input) : : "cc");
#endif
    return value + input->value + condition;
}
#endif
