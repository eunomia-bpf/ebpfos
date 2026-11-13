// SPDX-License-Identifier: GPL-2.0-only
/* Normal-load controls only: none of these stores is executed. */
#include "kops_fixture.h"
typedef unsigned long long u64;
struct kops_value { u64 value; struct kops_value *next; };
#if CASE == 15
static const struct kops_value kops_readonly = { 7, 0 };
#endif
#if CASE == 14
KOPS_ENTRY u64 kops_control(u64 input)
#else
KOPS_ENTRY u64 kops_control(struct kops_value *input)
#endif
{
#if CASE != 14
    if (!input)
        return 0;
#endif
#if CASE == 0
    __asm__ volatile("movb %b1,%0" : "=m"(*(unsigned char *)input) : "r"(input->value));
#elif CASE == 1
    __asm__ volatile("movw %w1,%0" : "=m"(*(unsigned short *)input) : "r"(input->value));
#elif CASE == 2
    __asm__ volatile("movl %k1,%0" : "=m"(*(unsigned int *)input) : "r"(input->value));
#elif CASE == 3
    __asm__ volatile("movq %1,%0" : "=m"(input->value) : "r"(input->value));
#elif CASE == 4
    __asm__ volatile("movb $-2,%0" : "=m"(*(unsigned char *)input));
#elif CASE == 5
    __asm__ volatile("movw $-2,%0" : "=m"(*(unsigned short *)input));
#elif CASE == 6
    __asm__ volatile("movl $-2,%0" : "=m"(*(unsigned int *)input));
#elif CASE == 7
    __asm__ volatile("movq $-2147483648,%0" : "=m"(input->value));
#elif CASE == 8
    __asm__ volatile("movq %1,%0" : "=m"(input->next) : "r"(input));
#elif CASE == 9
    u64 value = input->value;
    __asm__ volatile("movl %k0,%%gs:__preempt_count" : : "r"(value) : "memory");
    return value;
#elif CASE == 10
    __asm__ volatile("movb $1,%%gs:__preempt_count" : : : "memory");
#elif CASE == 11
    __asm__ volatile("movw $1,%%gs:__preempt_count" : : : "memory");
#elif CASE == 12
    volatile u64 local;
    __asm__ volatile("movq %1,%0" : "=m"(local) : "r"(input->value));
    return local;
#elif CASE == 13
    struct kops_value *volatile local;
    __asm__ volatile("movq %1,%0" : "=m"(local) : "r"(input));
    return local->value;
#elif CASE == 14
    __asm__ volatile("movq $1,(%0)" : : "r"(input) : "memory");
    return input;
#elif CASE == 15
    __asm__ volatile("movq $1,(%0)" : : "r"(&kops_readonly) : "memory");
#elif CASE == 16
    __asm__ volatile("movq $1,16(%0)" : : "r"(input) : "memory");
#elif CASE == 17
    __asm__ volatile("movl %k0,%%fs:__preempt_count" : : "r"(input->value) : "memory");
#elif CASE == 18
    __asm__ volatile("movl $1,%%gs:jiffies_64" : : : "memory");
#else
    __asm__ volatile("movq $1,%0; nop" : "=m"(input->value));
#endif
#if CASE != 14
    return input->value;
#endif
}
