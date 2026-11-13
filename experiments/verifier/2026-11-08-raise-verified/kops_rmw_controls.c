// SPDX-License-Identifier: GPL-2.0-only
#include "kops_fixture.h"
typedef unsigned long long u64;
struct kops_value { u64 value; };
#if CASE == 9
KOPS_ENTRY u64 kops_control(u64 input)
{
    volatile u64 local = input;
    __asm__ volatile("lock; incq %0" : "+m"(local) : : "memory", "cc");
    return local;
}
#elif CASE == 8
KOPS_ENTRY u64 kops_control(u64 input)
{
    __asm__ volatile("lock; incq (%0)" : : "r"(input) : "memory", "cc");
    return input + 7;
}
#else
KOPS_ENTRY u64 kops_control(struct kops_value *input)
{
    u64 before = input->value;
#if CASE == 0
    __asm__ volatile("lock; incq %0" : "+m"(input->value) : : "cc");
#elif CASE == 1
    __asm__ volatile("lock; decq %0" : "+m"(input->value) : : "cc");
#elif CASE == 2
    __asm__ volatile("lock; incl %0" : "+m"(*(unsigned int *)input) : : "cc");
#elif CASE == 3
    __asm__ volatile("lock; decl %0" : "+m"(*(unsigned int *)input) : : "cc");
#elif CASE == 4
    __asm__ volatile("lock; orb $1, %0" : "+m"(*(unsigned char *)input) : : "cc");
#elif CASE == 5
    __asm__ volatile("lock; andb $-2, %0" : "+m"(*(unsigned char *)input) : : "cc");
#elif CASE == 6
    __asm__ volatile("nop; lock; incq %0" : "+m"(input->value) : : "cc");
#else
    u64 value=1;
    __asm__ volatile("lock; xaddq %1, %0; nop" : "+m"(input->value), "+r"(value) : : "cc");
#endif
    return before + input->value;
}
#endif
