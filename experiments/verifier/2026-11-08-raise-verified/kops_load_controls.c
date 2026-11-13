// SPDX-License-Identifier: GPL-2.0-only
#include "kops_fixture.h"
typedef unsigned long long u64;
struct kops_value { u64 value; struct kops_value *next; };
#if CASE == 22
static const struct kops_value kops_readonly = { 7, 0 };
#endif
#if CASE >= 12 && CASE <= 14
KOPS_ENTRY u64 kops_control(u64 input)
{
    u64 value;
#if CASE == 12
    __asm__ volatile("movb %%gs:hardirq_stack_inuse,%b0" : "=r"(value));
#elif CASE == 13
    __asm__ volatile("movw %%gs:__softirq_pending,%w0" : "=r"(value));
#else
    __asm__ volatile("movq (%1),%0" : "=r"(value) : "r"(input));
#endif
    return value;
}
#else
KOPS_ENTRY u64 kops_control(struct kops_value *input)
{
    if (!input)
        return 0;
#if CASE == 0 || CASE == 8 || CASE == 19
    unsigned char value;
#elif CASE == 1 || CASE == 9 || CASE == 21
    unsigned short value;
#elif CASE == 2 || CASE == 4
    unsigned int value;
#else
    u64 value;
#endif
#if CASE == 0 || CASE == 12 || CASE == 19
    __asm__ volatile("movb %1,%b0" : "=r"(value) : "m"(*(unsigned char *)input));
#elif CASE == 1 || CASE == 13
    __asm__ volatile("movw %1,%w0" : "=r"(value) : "m"(*(unsigned short *)input));
#elif CASE == 2
    __asm__ volatile("movl %1,%k0" : "=r"(value) : "m"(*(unsigned int *)input));
#elif CASE == 3
    __asm__ volatile("movq %1,%0" : "=r"(value) : "m"(input->value));
#elif CASE == 4
    __asm__ volatile("movzbl %1,%k0" : "=r"(value) : "m"(*(unsigned char *)input));
#elif CASE == 5
    __asm__ volatile("movzwq %1,%0" : "=r"(value) : "m"(*(unsigned short *)input));
#elif CASE == 6
    volatile u64 local = input->value;
    __asm__ volatile("movq %1,%0" : "=r"(value) : "m"(local));
#elif CASE == 7
    struct kops_value *volatile local = input;
    struct kops_value *pointer;
    __asm__ volatile("movq %1,%0" : "=r"(pointer) : "m"(local));
    return pointer->value;
#elif CASE == 8
    __asm__ volatile("movb %%gs:hardirq_stack_inuse,%b0" : "=r"(value));
#elif CASE == 9
    __asm__ volatile("movw %%gs:__softirq_pending,%w0" : "=r"(value));
#elif CASE == 10
    value = input->value;
    __asm__ volatile("movb %1,%b0" : "+r"(value) : "m"(*(unsigned char *)input));
#elif CASE == 11
    value = input->value;
    __asm__ volatile("movw %%gs:__softirq_pending,%w0" : "+r"(value));
#elif CASE == 15
    __asm__ volatile("movq 16(%1),%0" : "=r"(value) : "r"(input));
#elif CASE == 16
    __asm__ volatile("movq %%fs:this_cpu_off,%0" : "=r"(value));
#elif CASE == 17
    __asm__ volatile("movb %%gs:jiffies_64,%b0" : "=r"(value));
#elif CASE == 18
    __asm__ volatile("movq %1,%0; nop" : "=r"(value) : "m"(input->value));
#elif CASE == 20
    __asm__ volatile("movq (%0),%0" : "+r"(input));
    return (u64)input;
#elif CASE == 21
    __asm__ volatile("movzbw %1,%w0" : "=r"(value) : "m"(*(unsigned char *)input));
#elif CASE == 22
    __asm__ volatile("movq (%1),%0" : "=r"(value) : "r"(&kops_readonly));
#elif CASE == 23
    volatile u64 local;
    __asm__ volatile("movq %1,%0" : "=r"(value) : "m"(local));
#else
    __asm__ volatile("movq %%gs:this_cpu_off,%0" : "=r"(value));
    __asm__ volatile(".globl this_cpu_off\nthis_cpu_off:\nnop" : : : "memory");
#endif
#if CASE == 19
    return *(volatile u64 *)(u64)value;
#else
    return value;
#endif
}
#endif
