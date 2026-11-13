// SPDX-License-Identifier: GPL-2.0-only
#include "kops_fixture.h"
typedef unsigned long long u64;
/* An external template handle, matching the compiler's existing empty record
 * shell. Field offsets and capabilities come from resident BTF, not this C type. */
struct __percpu_layout {};
extern struct __percpu_layout __percpu_area __attribute__((section(".ksyms")));
struct kops_value { u64 value; };
#if CASE == 7
KOPS_ENTRY u64 kops_control(struct kops_value *input)
{
    u64 value;
    __asm__ volatile("movq %%gs:(%1), %0" : "=r"(value) : "r"(input));
    return value;
}
#else
KOPS_ENTRY u64 kops_control(u64 input)
{
    const char *base = (const char *)&__percpu_area;
    u64 value;
#if CASE == 0
    unsigned int word;
    base += KOPS_CPU;
    __asm__ volatile("movl %%gs:(%1), %0" : "=r"(word) : "r"(base));
    value=word;
#elif CASE == 1
    base += KOPS_OFFSET;
    __asm__ volatile("movq %%gs:(%1), %0" : "=r"(value) : "r"(base));
#elif CASE == 2
    base += KOPS_BYTE;
    __asm__ volatile("movzbq %%gs:(%1), %0" : "=r"(value) : "r"(base));
#elif CASE == 3
    base += KOPS_WORD;
    __asm__ volatile("movzwq %%gs:(%1), %0" : "=r"(value) : "r"(base));
#elif CASE == 4
    value=(u64)(base+KOPS_OFFSET);
    __asm__ volatile("movq %%gs:(%0), %0" : "+r"(value));
#elif CASE == 5
    u64 second;
    base += KOPS_OFFSET;
    __asm__ volatile("movq %%gs:(%1), %0" : "=r"(value) : "r"(base));
    __asm__ volatile("movq %%gs:(%1), %0" : "=r"(second) : "r"(base));
    value += second;
#elif CASE == 6
    __asm__ volatile("movq %%gs:(%1), %0" : "=r"(value) : "r"(input));
#elif CASE == 8
    base += KOPS_OFFSET;
    __asm__ volatile("movq %%fs:(%1), %0" : "=r"(value) : "r"(base));
#else
    __asm__ volatile("movq %%gs:(%1,%2,8), %0" : "=r"(value) : "r"(base), "r"(input));
#endif
    return value + input;
}
#endif
