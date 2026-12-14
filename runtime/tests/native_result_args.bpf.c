// SPDX-License-Identifier: GPL-2.0-only
/* The tracepoint argument is trusted. Acquiring a reference does not
 * grant general permission to pass the result to another kernel call.
 */
#include <linux/types.h>
#include <bpf/bpf_helpers.h>

struct dentry;
struct inode;
extern struct dentry *dget_parent(struct dentry *) __ksym;
extern void dput(struct dentry *) __ksym;
extern void iput(struct inode *) __ksym;

SEC("tp_btf/ext4_unlink_exit")
int native_result_args(__u64 *ctx)
{
	struct dentry *parent = dget_parent((struct dentry *)ctx[0]);

#ifndef NULLABLE
	if (!parent)
		return 0;
#endif
#ifdef REUSE
	dget_parent(parent);
#elif defined(WRONG_TYPE)
	iput((struct inode *)parent);
#else
	dput(parent);
#endif
	return 0;
}

char LICENSE[] SEC("license") = "GPL";
