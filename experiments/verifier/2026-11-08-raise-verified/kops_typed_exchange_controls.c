// SPDX-License-Identifier: GPL-2.0-only
/* Normal-load controls: never modify the current task's parent in a run.
 * Cases 4/5/8 retain the current pending stored-value checks explicitly;
 * acceptance is not an ownership, value-type or lifetime proof.
 */
#include "kops_fixture.h"
typedef unsigned long long u64;
struct task_struct;
struct __percpu_layout {};
extern struct __percpu_layout __percpu_area __attribute__((section(".ksyms")));
static struct task_struct *(*const current_task_btf)(void) = (void *)158;
KOPS_ENTRY u64 kops_control(u64 input)
{
    struct task_struct *task = current_task_btf();
    struct task_struct *previous = task;
    _Bool condition = 0;
#if CASE == 0 || CASE == 3
    __asm__ volatile("xchgq %0,%c2(%1)" : "+r"(previous)
                     : "r"(task), "i"(KOPS_PARENT) : "memory", "cc");
#elif CASE == 1 || CASE == 6 || CASE == 9
#if CASE == 9
    previous = 0;
#endif
    struct task_struct *replacement = CASE == 1 ? task : 0;
    __asm__ volatile("lock; cmpxchgq %2,%c3(%1)" : "+r"(previous)
                     : "r"(task), "r"(replacement), "i"(KOPS_PARENT) : "memory", "cc");
#elif CASE == 2
    __asm__ volatile("lock; cmpxchgq %3,%c4(%2)" : "=r"(condition), "+r"(previous)
                     : "r"(task), "r"(task), "i"(KOPS_PARENT) : "memory", "cc");
#elif CASE == 4 || CASE == 8
    u64 replacement;
#if CASE == 4
    replacement = 7;
#else
    replacement = (u64)&__percpu_area;
#endif
    __asm__ volatile("lock; cmpxchgq %2,%c3(%1)" : "+r"(previous)
                     : "r"(task), "r"(replacement), "i"(KOPS_PARENT) : "memory", "cc");
#elif CASE == 5
    u64 replacement = 7;
    __asm__ volatile("xchgq %0,%c2(%1)" : "+r"(replacement)
                     : "r"(task), "i"(KOPS_PARENT) : "memory", "cc");
    return replacement;
#elif CASE == 7
    previous = 0;
    __asm__ volatile("xchgq %0,%c2(%1)" : "+r"(previous)
                     : "r"(task), "i"(KOPS_PARENT) : "memory", "cc");
#elif CASE == 10
    __asm__ volatile("lock; xaddq %0,%c2(%1)" : "+r"(previous)
                     : "r"(task), "i"(KOPS_PARENT) : "memory", "cc");
#else
    __asm__ volatile("xchgq %0,(%1)" : "+r"(previous) : "r"(input) : "memory", "cc");
#endif
    if (!previous)
        return condition;
    return *(volatile unsigned int *)((char *)previous + KOPS_PID) + condition;
}
