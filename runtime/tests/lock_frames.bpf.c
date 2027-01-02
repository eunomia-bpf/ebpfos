// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Load-only controls for lock ownership across static subprograms. */
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>

#ifdef SPIN
struct bpf_spin_lock guard __hidden SEC(".data.guard");
#define LOCK() bpf_spin_lock(&guard)
#ifdef DIFFERENT
struct bpf_spin_lock other __hidden SEC(".data.other");
#define UNLOCK() bpf_spin_unlock(&other)
#else
#define UNLOCK() bpf_spin_unlock(&guard)
#endif
#define ENTRY "tc"
#else
extern void console_lock(void) __ksym;
extern void console_unlock(void) __ksym;
#define LOCK() console_lock()
#define UNLOCK() console_unlock()
#define ENTRY "syscall"
#endif

static __noinline int leaf(int value)
{
#ifdef TAKE
	UNLOCK();
#elif defined(REPLACE)
	UNLOCK();
	LOCK();
#elif defined(LEAVE)
	LOCK();
#elif defined(LOCAL)
	LOCK();
	UNLOCK();
#endif
	asm volatile("" : "+r"(value));
	return value & 1;
}

#ifdef MIDDLE
static __noinline int middle(int value)
{
	LOCK();
	return leaf(value);
}
#endif

SEC(ENTRY) int lock_entry(void *ctx)
{
#ifdef MIDDLE
	return middle(1);
#else
	int result;

#if !defined(LOCAL) && !defined(LEAVE)
	LOCK();
#endif
	result = leaf(1);
#if !defined(LOCAL) && !defined(TAKE)
	UNLOCK();
#endif
	return result;
#endif
}

char LICENSE[] SEC("license") = "GPL";
