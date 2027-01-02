// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Load-only RCU ownership controls. */
#include <linux/types.h>
#include <bpf/bpf_helpers.h>

extern void bpf_rcu_read_lock(void) __ksym;
extern void bpf_rcu_read_unlock(void) __ksym;

static __noinline int leaf(__u32 index, void *ctx)
{
#ifdef CONDITIONAL
	if (bpf_ktime_get_ns() & 1)
		return 0;
#endif
#ifdef LOCAL_PAIR
	/* Return to the inherited depth before the next operation. */
	bpf_rcu_read_lock();
	bpf_rcu_read_unlock();
#endif
#if defined(REPLACE)
	bpf_rcu_read_unlock();
	bpf_rcu_read_lock();
#elif defined(TAKE)
	bpf_rcu_read_unlock();
#elif defined(LEAVE)
	bpf_rcu_read_lock();
#else
	bpf_rcu_read_lock();
	bpf_rcu_read_unlock();
#endif
	asm volatile("" : "+r"(index));
	return index & 1;
}

#ifdef MIDDLE
static __noinline int middle(void)
{
	bpf_rcu_read_lock();
	return leaf(0, 0);
}
#endif

SEC("syscall") int rcu_entry(void *ctx)
{
	int result;

	/* The loop may skip its callback. Keep the caller balanced on that path. */
#if !defined(LEAVE) || defined(CALLBACK)
	bpf_rcu_read_lock();
#endif
#ifdef NESTED
	bpf_rcu_read_lock();
#endif
#ifdef CALLBACK
	result = bpf_loop(1, leaf, 0, 0);
#elif defined(MIDDLE)
	result = middle();
#else
	result = leaf(0, 0);
#endif
#ifdef NESTED
	bpf_rcu_read_unlock();
#endif
#if !defined(TAKE) || defined(MIDDLE)
	bpf_rcu_read_unlock();
#endif
	return result;
}

char LICENSE[] SEC("license") = "GPL";
