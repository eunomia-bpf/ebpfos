// SPDX-License-Identifier: GPL-2.0-only
/* Load-only component entries with two independently supplied mutexes. */
#include <linux/types.h>
#include <bpf/bpf_helpers.h>

struct mutex {};
extern void mutex_lock(struct mutex *) __ksym;
extern void mutex_lock_io(struct mutex *) __ksym;
extern void mutex_unlock(struct mutex *) __ksym;

SEC("component.s/mutex_pairs")
__attribute__((btf_decl_tag("bpf:stack-args:0:0:0:8")))
int mutex_pairs(struct mutex *first __arg_trusted, struct mutex *second __arg_trusted)
{
#ifdef IO
	mutex_lock_io(first);
#else
	mutex_lock(first);
#endif
#ifdef DIFFERENT
	mutex_unlock(second);
#elif !defined(LEAK)
	mutex_unlock(first);
#endif
	return 0;
}

char LICENSE[] SEC("license") = "GPL";
