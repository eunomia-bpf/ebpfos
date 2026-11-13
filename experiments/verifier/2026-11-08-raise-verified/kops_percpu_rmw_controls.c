// SPDX-License-Identifier: GPL-2.0-only
#include "kops_fixture.h"
typedef unsigned long long u64;
struct __percpu_layout {};
extern struct __percpu_layout __percpu_area __attribute__((section(".ksyms")));
struct kops_value { u64 value; };
#if CASE == 7
KOPS_ENTRY u64 kops_control(struct kops_value *input)
{
    __asm__ volatile("incq %%gs:(%0)" : : "r"(input) : "memory", "cc");
    return 0;
}
#else
KOPS_ENTRY u64 kops_control(u64 input)
{
    char *base=(char *)&__percpu_area;
#if CASE == 0
    base += KOPS_OFFSET;
    __asm__ volatile("incq %%gs:(%0)" : : "r"(base) : "memory", "cc");
#elif CASE == 1
    base += KOPS_OFFSET;
    __asm__ volatile("decq %%gs:(%0)" : : "r"(base) : "memory", "cc");
#elif CASE == 2
    base += KOPS_CPU;
    __asm__ volatile("incl %%gs:(%0)" : : "r"(base) : "memory", "cc");
#elif CASE == 3
    base += KOPS_CPU;
    __asm__ volatile("lock; decl %%gs:(%0)" : : "r"(base) : "memory", "cc");
#elif CASE == 4
    base += KOPS_CPU;
    __asm__ volatile("orb $1, %%gs:(%0)" : : "r"(base) : "memory", "cc");
#elif CASE == 5
    base += KOPS_CPU;
    __asm__ volatile("andb $-2, %%gs:(%0)" : : "r"(base) : "memory", "cc");
#elif CASE == 6
    __asm__ volatile("incq %%gs:(%0)" : : "r"(input) : "memory", "cc");
#elif CASE == 8
    base += KOPS_OFFSET;
    __asm__ volatile("incq %%fs:(%0)" : : "r"(base) : "memory", "cc");
#else
    __asm__ volatile("incq %%gs:(%0,%1,8)" : : "r"(base), "r"(input) : "memory", "cc");
#endif
    return input + 7;
}
#endif
