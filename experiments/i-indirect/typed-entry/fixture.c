// SPDX-License-Identifier: GPL-2.0-only
/* Diagnostic calls use the actual PELT prototype; no Linux body is copied. */
#include <linux/ebpfos.h>
#include <linux/fs.h>
#include <linux/init.h>
#include <linux/miscdevice.h>
#include <linux/module.h>
#include <linux/uaccess.h>
#include "fixture.h"

/* Symbol names come from the C++ pass JSON. This is a test fixture. */
extern u32 I_TYPED_PROBE(u64, u32, u32);
extern u32 I_TYPED_ORACLE(u64, u32, u32);
extern struct ebpfos_executor_root_slot *I_TYPED_BINDING;
extern u64 I_TYPED_COMPILED, I_TYPED_FALLBACK;

static long i_typed_ioctl(struct file *file, unsigned int cmd, unsigned long arg)
{
    struct i_typed_sample sample = {};
    struct ebpfos_executor_root_slot *slot;

    (void)file;
    switch (cmd) {
    case I_TYPED_BIND:
        slot = ebpfos_executor_root_lookup(I_TYPED_OBJECT);
        if (!slot)
            return -ENOENT;
        smp_store_release(&I_TYPED_BINDING, slot);
        return 0;
    case I_TYPED_CLEAR:
        smp_store_release(&I_TYPED_BINDING, NULL);
        return 0;
    case I_TYPED_SAMPLE:
        if (copy_from_user(&sample, (void __user *)arg, sizeof(sample)))
            return -EFAULT;
        sample.oracle = I_TYPED_ORACLE(sample.words[0], sample.words[1], sample.words[2]);
        sample.result = I_TYPED_PROBE(sample.words[0], sample.words[1], sample.words[2]);
        fallthrough;
    case I_TYPED_STATS:
        sample.compiled = READ_ONCE(I_TYPED_COMPILED);
        sample.fallback = READ_ONCE(I_TYPED_FALLBACK);
        return copy_to_user((void __user *)arg, &sample, sizeof(sample)) ? -EFAULT : 0;
    default:
        return -ENOTTY;
    }
}
static const struct file_operations i_typed_ops = {
    .owner = THIS_MODULE, .unlocked_ioctl = i_typed_ioctl,
};
static struct miscdevice i_typed_device = {
    .minor = MISC_DYNAMIC_MINOR, .name = "i-typed", .fops = &i_typed_ops,
};
static int __init i_typed_init(void) { return misc_register(&i_typed_device); }
late_initcall(i_typed_init);
MODULE_LICENSE("GPL");
