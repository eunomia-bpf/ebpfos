// SPDX-License-Identifier: GPL-2.0-only
#include "kops_fixture.h"
typedef unsigned long long u64;
struct kops_value { u64 value; };
#if CASE >= 10
#if CASE == 13
static const struct kops_value readonly_value = { 7 };
#endif
#if CASE == 12
KOPS_ENTRY u64 kops_control(u64 input, u64 index)
#else
KOPS_ENTRY u64 kops_control(struct kops_value *input, u64 index)
#endif
{
    u64 previous = index, error = 0;
#if CASE == 10 || CASE == 11
    if (!input)
        return 0;
#endif
#if CASE == 13
    const void *address = &readonly_value;
#elif CASE == 14
    u64 local;
    void *address = &local;
#elif CASE == 15
    u64 local = 7;
    void *address = &local;
#else
    void *address = (void *)input;
#endif
    __asm__ volatile("1: lock; "
#if CASE == 11
                     "cmpxchgq %3,(%2)\n"
#else
                     "cmpxchgl %k3,(%2)\n"
#endif
                     "2:\n.pushsection __ex_table,\"a\"\n.balign 4\n.long 1b-. ,"
#if CASE == 16
                     "1b-.\n"
#else
                     "2b-.\n"
#endif
#if CASE == 17
                     ".long 3\n"
#else
                     ".long 17 | (2 << 8) | (0xfff2 << 16)\n"
#endif
                     ".popsection\n"
                     : "+r"(previous), "+r"(error)
                     : "r"(address), "r"((u64)7) : "memory", "cc");
    return previous ^ error;
}
#elif CASE == 8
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
