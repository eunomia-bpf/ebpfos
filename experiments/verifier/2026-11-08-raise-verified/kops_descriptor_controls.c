// SPDX-License-Identifier: GPL-2.0-only
#include "kops_fixture.h"
typedef unsigned long long u64;
struct kops_descriptor { unsigned short limit; u64 base; } __attribute__((packed));
#if CASE == 12
static const struct kops_descriptor kops_readonly_descriptor = { 7, 123 };
#endif
#if CASE == 0 || CASE == 1 || CASE == 12
KOPS_ENTRY u64 kops_control(const struct kops_descriptor *input)
#elif CASE >= 4 && CASE <= 8
KOPS_ENTRY u64 kops_control(u64 input)
#else
KOPS_ENTRY u64 kops_control(struct kops_descriptor *input)
#endif
{
#if CASE <= 3 || CASE >= 9
    if (!input)
        return 0;
#endif
#if CASE == 0
    __asm__ volatile("lgdt %0" : : "m"(*input));
#elif CASE == 1
    __asm__ volatile("lidt %0" : : "m"(*input));
#elif CASE == 2
    __asm__ volatile("sgdt %0" : "=m"(*input));
#elif CASE == 3
    __asm__ volatile("sidt %0" : "=m"(*input));
#elif CASE >= 4 && CASE <= 7
    struct kops_descriptor local;
#if CASE == 4
    __asm__ volatile("sgdt %0" : "=m"(local));
#elif CASE == 5
    __asm__ volatile("sidt %0" : "=m"(local));
#else
    local.limit = input;
    local.base = input;
#if CASE == 6
    __asm__ volatile("lgdt %0" : : "m"(local));
#else
    __asm__ volatile("lidt %0" : : "m"(local));
#endif
#endif
    return local.base + local.limit;
#elif CASE == 8
    __asm__ volatile("lgdt (%0)" : : "r"(input));
    return input;
#elif CASE == 9
    __asm__ volatile("sidt 1(%0)" : : "r"(input) : "memory");
#elif CASE == 10
    __asm__ volatile("lidt %%fs:%0" : : "m"(*input));
#elif CASE == 11
    __asm__ volatile("sgdt %0; nop" : "=m"(*input));
#elif CASE == 12
    __asm__ volatile("sgdt (%0)" : : "r"(&kops_readonly_descriptor) : "memory");
#else
    __asm__ volatile("lidt %%gs:%0" : : "m"(*input));
#endif
    return 7;
}
