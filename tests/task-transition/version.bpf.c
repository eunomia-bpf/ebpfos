// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "native.h"
#ifndef UNIT_VALUE
#define UNIT_VALUE 2
#endif
#ifdef UNIT_HOLD
extern void bpf_test_task_revocation_hold(void) __ksym;
#ifdef UNIT_FAULT
extern int bpf_ebpfos_task_view_revoke(void) __ksym;
#endif
__noinline long unit_sleep(const struct pt_regs *regs)
{
 asm volatile("" : : "r"(regs) : "memory");
 bpf_test_task_revocation_hold();
#ifdef UNIT_FAULT
 int error = bpf_ebpfos_task_view_revoke();
 return error ? error : -34;
#else
 return UNIT_VALUE;
#endif
}
#endif
__noinline long __x64_sys_sched_get_priority_min(const struct pt_regs *regs)
{
 asm volatile("" : : "r"(regs) : "memory");
#ifdef UNIT_HOLD
 return unit_sleep(regs);
#else
 return UNIT_VALUE;
#endif
}
__noinline long __x64_sys_sched_get_priority_max(const struct pt_regs *regs)
{
 asm volatile("" : : "r"(regs) : "memory");
 return UNIT_VALUE + 10;
}
SEC("syscall") int entry(void *context)
{
 volatile struct pt_regs regs = {};
 return __x64_sys_sched_get_priority_min((const struct pt_regs *)&regs) +
  __x64_sys_sched_get_priority_max((const struct pt_regs *)&regs);
}
char LICENSE[] SEC("license") = "GPL";
