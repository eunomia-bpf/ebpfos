// SPDX-License-Identifier: GPL-2.0-only
/* Diagnostic driver for the compiler's native binding and bounded entries. */
#include <linux/ebpfos.h>
#include <linux/fs.h>
#include <linux/init.h>
#include <linux/miscdevice.h>
#include <linux/module.h>
#include <linux/uaccess.h>
#include "../../i-indirect/typed-entry/fixture.h"

extern u32 p_caller_pc(u64, u32, u32);

#ifndef P_CALLER_SLOT
#define P_CALLER_SLOT p_caller_slot_placeholder
#define P_CALLER_COMPILED p_caller_compiled_placeholder
#define P_CALLER_FALLBACK p_caller_fallback_placeholder
#define P_CALLER_ORACLE p_caller_pc
#endif
extern struct ebpfos_executor_root_slot *P_CALLER_SLOT;
extern u64 P_CALLER_COMPILED, P_CALLER_FALLBACK;
extern u32 P_CALLER_ORACLE(u64, u32, u32);

/* Both targets execute at this same call site. Comparing return PCs at
 * two different call instructions would not be a differential oracle.
 */
static noinline u32 dispatch(u32 (*target)(u64, u32, u32),
			     struct i_typed_sample *sample)
{
	u32 value = target(sample->words[0], sample->words[1], sample->words[2]);

	barrier_data(value);
	return value;
}

static long p_caller_ioctl(struct file *file, unsigned int cmd, unsigned long arg)
{
	struct i_typed_sample sample = {};
	struct ebpfos_executor_root_slot *slot;
	u32 values[2];
	u32 (*targets[])(u64, u32, u32) = {P_CALLER_ORACLE, p_caller_pc};

	(void)file;
	switch (cmd) {
	case I_TYPED_BIND:
		slot = ebpfos_executor_root_lookup(I_TYPED_OBJECT);
		if (!slot)
			return -ENOENT;
		smp_store_release(&P_CALLER_SLOT, slot);
		return 0;
	case I_TYPED_SAMPLE:
		if (copy_from_user(&sample, (void __user *)arg, sizeof(sample)))
			return -EFAULT;
		for (unsigned i = 0; i < 2; i++)
			values[i] = dispatch(targets[i], &sample);
		sample.oracle = values[0];
		sample.result = values[1];
		fallthrough;
	case I_TYPED_STATS:
		sample.compiled = READ_ONCE(P_CALLER_COMPILED);
		sample.fallback = READ_ONCE(P_CALLER_FALLBACK);
		return copy_to_user((void __user *)arg, &sample, sizeof(sample)) ? -EFAULT : 0;
	default:
		return -ENOTTY;
	}
}

static const struct file_operations p_caller_ops = {
	.owner = THIS_MODULE, .unlocked_ioctl = p_caller_ioctl,
};
static struct miscdevice p_caller_device = {
	.minor = MISC_DYNAMIC_MINOR, .name = "i-typed", .fops = &p_caller_ops,
};
static int __init p_caller_init(void) { return misc_register(&p_caller_device); }
late_initcall(p_caller_init);
MODULE_LICENSE("GPL");
