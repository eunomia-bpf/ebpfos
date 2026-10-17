// SPDX-License-Identifier: GPL-2.0-only
/* Publication-only regressions for the real task-view boundary. Synthetic
 * exports are never selected or invoked through a native entry. */
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#ifndef RT_TASK_CASE
#define RT_TASK_CASE 0
#endif
#if RT_TASK_CASE >= 3
struct task_struct { int pid; };
extern struct task_struct *find_task_by_vpid(int pid) __ksym;
extern void bpf_rcu_read_lock(void) __ksym;
extern void bpf_rcu_read_unlock(void) __ksym;
static __noinline unsigned long lookup(unsigned long input)
{
 return find_task_by_vpid(input & 63) != 0;
}
#endif
#if RT_TASK_CASE == 5
static long callback(__u32 index,void *context) { return lookup(index); }
#endif
#if RT_TASK_CASE == 1
#define REQUIREMENT __attribute__((btf_decl_tag("arg:max:63")))
#else
#define REQUIREMENT
#endif
const volatile unsigned long fixture_input=1;
__noinline unsigned long __x64_sys_sched_get_priority_max(unsigned long input REQUIREMENT)
{
#if RT_TASK_CASE == 2
 return input + bpf_ktime_get_ns();
#elif RT_TASK_CASE == 3
 return find_task_by_vpid(input & 63) != 0;
#elif RT_TASK_CASE == 4
 return lookup(input);
#elif RT_TASK_CASE == 5
 return bpf_loop(2,callback,0,input);
#elif RT_TASK_CASE == 6
 unsigned long result;
 bpf_rcu_read_lock();result=lookup(input);bpf_rcu_read_unlock();
 return result;
#else
 return (input*17+3) ^ (input>>2);
#endif
}
SEC("syscall") int control_loader(void *context)
{
 return __x64_sys_sched_get_priority_max(fixture_input & 63);
}
char LICENSE[] SEC("license")="GPL";
