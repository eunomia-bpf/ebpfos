// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Load-only checks for reference ownership on native call results. */
#include <linux/types.h>
#include <bpf/bpf_helpers.h>

struct inode {};
struct file {};
struct dentry {};

extern struct dentry *dget_parent(struct dentry *) __ksym;
extern void dput(struct dentry *) __ksym;
extern struct inode *igrab(struct inode *) __ksym;
extern void iput(struct inode *) __ksym;
extern struct file *get_file(struct file *) __ksym;
extern void fput(struct file *) __ksym;

#ifdef NESTED
static __noinline void child(struct dentry *object)
{
#ifdef LEAK
	dget_parent(object);
#else
	struct dentry *parent = dget_parent(object);

	if (parent)
		dput(parent);
#endif
}
#endif

/* These unbound entries require a trusted object from their caller.
 * Test the body under that precondition without publishing the entry.
 */
#ifdef FILE_REF
typedef struct file object_t;
#elif defined(INODE)
typedef struct inode object_t;
#else
typedef struct dentry object_t;
#endif

SEC("component.s/native_refs")
__attribute__((btf_decl_tag("bpf:stack-args:0:0:0:8")))
int native_refs(object_t *object __arg_trusted, __u64 skip)
{
#ifdef FILE_REF
	struct file *file = get_file(object);

	if (file)
		fput(file);
#elif defined(INODE)
	struct inode *inode = igrab(object);

	if (inode)
		iput(inode);
#else
#ifdef NESTED
	child(object);
#elif defined(UNMATCHED)
	dput(object);
#else
	typeof(&dget_parent) get = dget_parent;
	struct dentry *parent;

#ifdef INDIRECT_GET
	asm volatile("" : "+r"(get));
#endif
	parent = get(object);
	if (!parent)
		return 0;
#ifdef CONDITIONAL
	if (skip)
		return 0;
#endif
#ifdef WRONG_FAMILY
	iput((struct inode *)parent);
#elif defined(TWO)
	struct dentry *second = dget_parent(object);

#ifdef REVERSE
	if (second)
		dput(second);
#ifndef PARTIAL
	dput(parent);
#endif
#else
	dput(parent);
#ifndef PARTIAL
	if (second)
		dput(second);
#endif
#endif
#elif !defined(LEAK)
	typeof(&dput) put = dput;

#ifdef INDIRECT_PUT
	asm volatile("" : "+r"(put));
#endif
#ifdef WRONG_OBJECT
	put(object);
#else
	put(parent);
#endif
#ifdef DOUBLE_PUT
	dput(parent);
#endif
#endif
#endif
#endif
	return 0;
}

char LICENSE[] SEC("license") = "GPL";
