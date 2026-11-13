// SPDX-License-Identifier: GPL-2.0-only
#include "kops_fixture.h"
typedef unsigned long long u64;
struct kops_value { u64 value; };
#if CASE == 8
KOPS_ENTRY u64 kops_control(u64 input, u64 index)
{
    __asm__ volatile("xchgq %1, (%0)" : : "r"(input), "r"(index) : "memory", "cc");
    return index;
}
#else
KOPS_ENTRY u64 kops_control(struct kops_value *input, u64 index)
{
    u64 value = index;
#if CASE == 0
    __asm__ volatile("xchgq %1, %0" : "+m"(input->value), "+r"(value) : : "cc");
#elif CASE == 1
    __asm__ volatile("lock; xaddq %1, %0" : "+m"(input->value), "+r"(value) : : "cc");
#elif CASE == 2
    unsigned int word = index;
    __asm__ volatile("lock; xaddl %1, %0" : "+m"(*(unsigned int *)input), "+r"(word) : : "cc");
    value = word;
#elif CASE == 3
    __asm__ volatile("lock; cmpxchgq %2, %1" : "+r"(value), "+m"(input->value) : "r"((u64)7) : "cc");
#elif CASE == 4
    unsigned int word = index;
    __asm__ volatile("lock; cmpxchgl %2, %1" : "+r"(word), "+m"(*(unsigned int *)input) : "r"((unsigned int)7) : "cc");
    value = word;
#elif CASE == 5
    unsigned int word = index;
    __asm__ volatile("xchgl %1, %0" : "+m"(*(unsigned int *)input), "+r"(word) : : "cc");
    value = word;
#elif CASE == 6
    struct kops_value *replacement = input;
    __asm__ volatile("xchgq %1, %0" : "+m"(input->value), "+r"(replacement) : : "cc");
#elif CASE == 7
    __asm__ volatile("lock; xaddq %1, %0; nop" : "+m"(input->value), "+r"(value) : : "cc");
#else
    struct kops_value *expected = input;
    __asm__ volatile("lock; cmpxchgq %2, %1" : "+r"(expected), "+m"(input->value) : "r"(index) : "cc");
#endif
    return value + input->value;
}
#endif
