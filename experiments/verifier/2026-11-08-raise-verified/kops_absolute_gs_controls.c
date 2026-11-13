// SPDX-License-Identifier: GPL-2.0-only
/* Normal-load controls; these CPU bookkeeping fields are not modified here. */
#include "kops_fixture.h"
typedef unsigned long long u64;
KOPS_ENTRY u64 kops_control(u64 input)
{
#if CASE == 0
    __asm__ volatile("incl %%gs:__preempt_count" : : : "memory", "cc");
#elif CASE == 1
    __asm__ volatile("decl %%gs:__preempt_count" : : : "memory", "cc");
#elif CASE == 2
    __asm__ volatile("incq %%gs:this_cpu_off" : : : "memory", "cc");
#elif CASE == 3
    __asm__ volatile("decq %%gs:this_cpu_off" : : : "memory", "cc");
#elif CASE == 4
    __asm__ volatile(".pushsection .smp_locks,\"a\"\n.balign 4\n.long 1f-.\n.popsection\n1: lock; addl $1, %%gs:__preempt_count" : : : "memory", "cc");
#elif CASE == 5
    __asm__ volatile("orb $1, %%gs:__preempt_count" : : : "memory", "cc");
#elif CASE == 6
    unsigned int value = input;
    __asm__ volatile("lock; xaddl %0, %%gs:__preempt_count" : "+r"(value) : : "memory", "cc");
    return value;
#elif CASE == 7
    _Bool condition;
    __asm__ volatile("incl %%gs:__preempt_count" : "=r"(condition) : : "memory", "cc");
    return condition;
#elif CASE == 8
    __asm__ volatile("btsq %0, %%gs:this_cpu_off" : : "r"(input & 63) : "memory", "cc");
#elif CASE == 9
    _Bool condition;
    __asm__ volatile("btl $7, %%gs:__preempt_count" : "=r"(condition) : : "memory", "cc");
    return condition;
#elif CASE == 10
    __asm__ volatile("incl __preempt_count" : : : "memory", "cc");
#elif CASE == 11
    __asm__ volatile("incl %%fs:__preempt_count" : : : "memory", "cc");
#elif CASE == 12
    __asm__ volatile("incq %%gs:jiffies_64" : : : "memory", "cc");
#elif CASE == 13
    __asm__ volatile("incl %%gs:__preempt_count" : : : "memory", "cc");
    __asm__ volatile(".globl __preempt_count\n__preempt_count:\nnop" : : : "memory");
#elif CASE == 14
    __asm__ volatile("incl %%gs:__preempt_count+2147483647" : : : "memory", "cc");
#elif CASE == 16
    unsigned int value;
    __asm__ volatile("movl %%gs:__preempt_count, %0" : "=r"(value));
    __asm__ volatile("incl %%gs:__preempt_count" : : : "memory", "cc");
    return value;
#elif CASE == 17
    unsigned int value = 1;
    __asm__ volatile("lock; xaddl %0, %%gs:__preempt_count" : "+r"(value) : : "memory", "cc");
    __asm__ volatile("subl $1, %%gs:__preempt_count" : : : "memory", "cc");
    return value;
#else
    __asm__ volatile("btsq %0, %%gs:this_cpu_off" : : "r"(input) : "memory", "cc");
#endif
    return input + 7;
}
