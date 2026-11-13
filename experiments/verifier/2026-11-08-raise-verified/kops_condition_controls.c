// SPDX-License-Identifier: GPL-2.0-only
#include "kops_fixture.h"
typedef unsigned long long u64;
struct kops_value { u64 value; };
KOPS_ENTRY u64 kops_control(struct kops_value *input, u64 index)
{
    _Bool condition;
#if CASE == 0
    __asm__ volatile("lock; incq %1" : "=r"(condition), "+m"(input->value) : : "cc");
#elif CASE == 1
    __asm__ volatile("lock; decl %1" : "=r"(condition), "+m"(*(unsigned int *)input) : : "cc");
#elif CASE == 2
    __asm__ volatile("addq %2, %1" : "=r"(condition), "+m"(input->value) : "r"(index) : "cc");
#elif CASE == 3
    __asm__ volatile("btsq $7, %1" : "=r"(condition), "+m"(input->value) : : "cc");
#elif CASE == 4
    u64 expected = index;
    __asm__ volatile("lock; cmpxchgq %3, %2" : "=r"(condition), "+r"(expected), "+m"(input->value) : "r"((u64)7) : "cc");
#elif CASE == 5
    __asm__ volatile("xorb $1, %1" : "=r"(condition), "+m"(*(unsigned char *)input) : : "cc");
#elif CASE == 6
    __asm__ volatile("lock; incq %1; setz %b0" : "=r"(condition), "+m"(input->value) : : "cc");
#else
    __asm__ volatile("lock; incq %1; setz %b0; movzbl %b0, %k0; nop" : "=r"(condition), "+m"(input->value) : : "cc");
#endif
    return condition + input->value;
}
