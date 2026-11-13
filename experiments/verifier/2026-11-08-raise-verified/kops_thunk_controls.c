// SPDX-License-Identifier: GPL-2.0-only
#include "kops_fixture.h"
typedef unsigned long long u64;
#if CASE == 8 || CASE == 9
register u64 kops_stack_pointer __asm__("rsp");
#endif
KOPS_ENTRY u64 kops_control(u64 input)
{
#if CASE == 0
    __asm__ volatile("call preempt_schedule_thunk" : : : "memory", "cc");
#elif CASE == 1
    __asm__ volatile("call preempt_schedule_notrace_thunk" : : : "memory", "cc");
#elif CASE == 2
    __asm__ volatile("call preempt_schedule" : : : "memory", "cc");
#elif CASE == 3
    __asm__ volatile("call preempt_schedule_thunk+1" : : : "memory", "cc");
#elif CASE == 4
    __asm__ volatile("call preempt_schedule_thunk; nop" : : : "memory", "cc");
#elif CASE == 5
    __asm__ volatile("call preempt_schedule_thunk" : : : "memory", "cc");
    __asm__ volatile(".globl preempt_schedule_thunk\npreempt_schedule_thunk:\nnop" : : : "memory");
#elif CASE == 6
    u64 result;
    __asm__ volatile("call preempt_schedule_thunk" : "=r"(result) : : "memory", "cc");
    return result;
#elif CASE == 7
    __asm__ volatile("call preempt_schedule_thunk" : : : "memory", "cc");
    return *(volatile u64 *)input;
#elif CASE == 8
    __asm__ volatile("call preempt_schedule_thunk" : "+r"(kops_stack_pointer) : : "memory", "cc");
#else
    __asm__ volatile("call preempt_schedule" : "+r"(kops_stack_pointer) : : "memory", "cc");
#endif
    return input + 7;
}
