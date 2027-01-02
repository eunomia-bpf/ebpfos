// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* The tracepoint argument is trusted. Acquiring a reference does not
 * grant general permission to pass the result to another kernel call.
 */
#include <linux/types.h>
#include <bpf/bpf_helpers.h>

struct dentry;
struct inode;
extern struct inode *igrab(struct inode *) __ksym;
extern void dput(struct dentry *) __ksym;
extern void iput(struct inode *) __ksym;

SEC("tp_btf/writeback_dirty_inode")
int native_result_args(__u64 *ctx)
{
	struct inode *held = igrab((struct inode *)ctx[0]);

#ifndef NULLABLE
	if (!held)
		return 0;
#endif
#ifdef REUSE
	igrab(held);
#elif defined(WRONG_TYPE)
	dput((struct dentry *)held);
#else
	iput(held);
#endif
	return 0;
}

char LICENSE[] SEC("license") = "GPL";
