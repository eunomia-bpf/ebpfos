// SPDX-License-Identifier: GPL-2.0-only
/* Load-only component entries with two independently supplied mutexes. */
#include <linux/types.h>
#include <bpf/bpf_helpers.h>

struct mutex {};
extern void mutex_lock(struct mutex *) __ksym;
extern void mutex_lock_io(struct mutex *) __ksym;
extern void mutex_unlock(struct mutex *) __ksym;

static __always_inline void call_mutex(void (*fn)(struct mutex *), struct mutex *lock)
{
#ifdef INDIRECT
	/* Keep the resolved kernel symbol in a register through the call. */
	asm volatile("" : "+r"(fn));
#endif
	fn(lock);
}

SEC("component.s/mutex_pairs")
__attribute__((btf_decl_tag("bpf:stack-args:0:0:0:8")))
int mutex_pairs(struct mutex *first __arg_trusted, struct mutex *second __arg_trusted)
{
#ifdef IO
	call_mutex(mutex_lock_io, first);
#else
	call_mutex(mutex_lock, first);
#endif
#ifdef DIFFERENT
	call_mutex(mutex_unlock, second);
#elif !defined(LEAK)
	call_mutex(mutex_unlock, first);
#endif
	return 0;
}

char LICENSE[] SEC("license") = "GPL";
