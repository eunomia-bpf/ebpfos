// SPDX-License-Identifier: GPL-2.0-only
/* Load only. No function in this object carries a sleepability tag. */
#include <linux/types.h>
#include <bpf/bpf_helpers.h>

extern void schedule_preempt_disabled(void) __ksym;
extern void bpf_rcu_read_lock(void) __ksym;
extern void bpf_rcu_read_unlock(void) __ksym;

#if !DIRECT
__noinline int b1_leaf(void)
{
#if CLEAN
	return bpf_ktime_get_ns() & 1;
#else
	schedule_preempt_disabled();
	return 0;
#endif
}

__noinline int b1_outer(void)
{
	return b1_leaf();
}
#endif

#if SLEEP
SEC("syscall")
#else
SEC("kprobe/finish_task_switch")
#endif
int b1_entry(void *ctx)
{
#if DIRECT
	schedule_preempt_disabled();
	return 0;
#else
	int result;

#if RCU
	bpf_rcu_read_lock();
#endif
	result = b1_outer();
#if RCU
	bpf_rcu_read_unlock();
#endif
#if SHARED
	/* The CFG walk follows fallthrough first, so it visits the leaf
	 * here before following the call through b1_outer.
	 */
	result += b1_leaf();
#endif
	return result;
#endif
}

char LICENSE[] SEC("license") = "GPL";
