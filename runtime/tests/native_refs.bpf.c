// SPDX-License-Identifier: GPL-2.0-only
/* Load-only checks for reference ownership on native call results. */
#include <linux/types.h>
#include <bpf/bpf_helpers.h>

struct inode;
struct file;
struct dentry;

extern struct dentry *dget_parent(struct dentry *) __ksym;
extern void dput(struct dentry *) __ksym;
extern struct inode *igrab(struct inode *) __ksym;
extern void iput(struct inode *) __ksym;
extern struct file *get_file(struct file *) __ksym;
extern void fput(struct file *) __ksym;

#ifdef NESTED
static __noinline void child(struct dentry *d)
{
#ifdef LEAK
	dget_parent(d);
#else
	struct dentry *parent = dget_parent(d);

	if (parent)
		dput(parent);
#endif
}
#endif

/* Start from the kernel's typed arguments. Walking current->fs or
 * current->mm would yield an untrusted pointer before the first call.
 */
#ifdef FILE_REF
SEC("tp_btf/file_check_and_advance_wb_err")
#elif defined(INODE)
SEC("tp_btf/writeback_dirty_inode")
#else
SEC("tp_btf/ext4_unlink_exit")
#endif
int native_refs(__u64 *ctx)
{
#ifdef FILE_REF
	struct file *file = get_file((struct file *)ctx[0]);

	if (file)
		fput(file);
#elif defined(INODE)
	struct inode *inode = igrab((struct inode *)ctx[0]);

	if (inode)
		iput(inode);
#else
	struct dentry *d = (struct dentry *)ctx[0];

#ifdef NESTED
	child(d);
#elif defined(UNMATCHED)
	dput(d);
#else
	struct dentry *parent = dget_parent(d);

	if (!parent)
		return 0;
#ifdef CONDITIONAL
	if (bpf_get_prandom_u32() & 1)
		return 0;
#endif
#ifdef WRONG_OBJECT
	dput(d);
#elif defined(WRONG_FAMILY)
	iput((struct inode *)parent);
#elif defined(TWO)
	struct dentry *second = dget_parent(d);

	dput(parent);
#ifndef PARTIAL
	if (second)
		dput(second);
#endif
#elif !defined(LEAK)
	dput(parent);
#ifdef DOUBLE_PUT
	dput(parent);
#endif
#endif
#endif
#endif
	return 0;
}

char LICENSE[] SEC("license") = "GPL";
