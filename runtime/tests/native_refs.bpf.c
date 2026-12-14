// SPDX-License-Identifier: GPL-2.0-only
/* Load-only checks for reference ownership on native call results. */
#include <linux/types.h>
#include <bpf/bpf_helpers.h>

#pragma clang attribute push(__attribute__((preserve_access_index)), apply_to = record)
struct inode;
struct file;
struct dentry { struct inode *d_inode; };
struct path { struct dentry *dentry; };
struct fs_struct { struct path root; };
struct mm_struct { struct file *exe_file; };
struct task_struct {
	struct fs_struct *fs;
	struct mm_struct *mm;
};
#pragma clang attribute pop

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
	dput(dget_parent(d));
#endif
}
#endif

SEC("syscall") int native_refs(void *ctx)
{
	struct task_struct *task = bpf_get_current_task_btf();

#ifdef FILE_REF
	struct mm_struct *mm = task->mm;
	struct file *file;

	if (!mm || !(file = mm->exe_file))
		return 0;
	fput(get_file(file));
#else
	struct fs_struct *fs = task->fs;
	struct dentry *d;

	if (!fs || !(d = fs->root.dentry))
		return 0;
#ifdef INODE
	struct inode *inode = d->d_inode;

	if (!inode)
		return 0;
	inode = igrab(inode);
	if (inode)
		iput(inode);
#elif defined(NESTED)
	child(d);
#elif defined(UNMATCHED)
	dput(d);
#else
	struct dentry *parent = dget_parent(d);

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
