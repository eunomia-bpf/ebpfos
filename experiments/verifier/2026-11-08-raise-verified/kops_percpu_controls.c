// SPDX-License-Identifier: GPL-2.0-only
/* Load-only: instruction widths, relocation roots and destination registers. */
#include "kops_fixture.h"
typedef unsigned long long u64;
KOPS_ENTRY u64 kops_control(u64 input)
{
    u64 value;
#if CASE == 0
    __asm__ volatile("movq %%gs:current_task, %0" : "=r"(value));
    /* The pointer output is deliberately unused; the other registers survive. */
    return input + 7;
#elif CASE == 1
    __asm__ volatile("movq %%gs:this_cpu_off, %0" : "=r"(value));
#elif CASE == 2
    __asm__ volatile("movq %%gs:cpu_current_top_of_stack, %0" : "=r"(value));
#elif CASE == 3
    unsigned int word;
    __asm__ volatile("movl %%gs:cpu_number, %0" : "=r"(word));
    value=word;
#elif CASE == 4
    __asm__ volatile("movzwq %%gs:__softirq_pending, %0" : "=r"(value));
#elif CASE == 5
    __asm__ volatile("movzbq %%gs:hardirq_stack_inuse, %0" : "=r"(value));
#elif CASE == 6
    __asm__ volatile("movq %%gs:jiffies, %0" : "=r"(value));
#elif CASE == 7
    __asm__ volatile("movq %%gs:0, %0" : "=r"(value));
#elif CASE == 8
    __asm__ volatile("movq %%gs:this_cpu_off, %0; incq %0" : "=r"(value));
#else
    __asm__ volatile("movq %%fs:this_cpu_off, %0" : "=r"(value));
#endif
    return value + input;
}
