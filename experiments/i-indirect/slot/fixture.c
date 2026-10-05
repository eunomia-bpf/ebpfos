// SPDX-License-Identifier: GPL-2.0-only
/* One fixed diagnostic interface to compiler-generated native adapters. */
#include <linux/ebpfos.h>
#include <linux/fs.h>
#include <linux/init.h>
#include <linux/miscdevice.h>
#include <linux/module.h>
#include <linux/uaccess.h>
#include "fixture.h"

/* Symbol macros come from the C++ pass's JSON report. The declarations are
 * fixed for all supported scalar signatures; no Linux body is reproduced. */
extern u32 I_SLOT_PROBE(const void *);
extern u32 I_SLOT_ORACLE(const void *);
extern struct ebpfos_executor_root_slot *I_SLOT_BINDING;
extern u64 I_SLOT_COMPILED, I_SLOT_FALLBACK;

static long i_slot_ioctl(struct file *file, unsigned int cmd, unsigned long arg)
{
    struct i_slot_sample sample = {};
    struct ebpfos_executor_root_slot *slot;

    (void)file;
    switch (cmd) {
    case I_SLOT_BIND:
        slot = ebpfos_executor_root_lookup(I_SLOT_OBJECT);
        if (!slot)
            return -ENOENT;
        smp_store_release(&I_SLOT_BINDING, slot);
        return 0;
    case I_SLOT_CLEAR:
        smp_store_release(&I_SLOT_BINDING, NULL);
        return 0;
    case I_SLOT_SAMPLE:
        if (copy_from_user(&sample, (void __user *)arg, sizeof(sample)))
            return -EFAULT;
        sample.oracle = I_SLOT_ORACLE(sample.words);
        sample.result = I_SLOT_PROBE(sample.words);
        fallthrough;
    case I_SLOT_STATS:
        sample.compiled = READ_ONCE(I_SLOT_COMPILED);
        sample.fallback = READ_ONCE(I_SLOT_FALLBACK);
        return copy_to_user((void __user *)arg, &sample, sizeof(sample)) ? -EFAULT : 0;
    default:
        return -ENOTTY;
    }
}
static const struct file_operations i_slot_ops = {
    .owner = THIS_MODULE, .unlocked_ioctl = i_slot_ioctl,
};
static struct miscdevice i_slot_device = {
    .minor = MISC_DYNAMIC_MINOR, .name = "i-slot", .fops = &i_slot_ops,
};
static int __init i_slot_init(void) { return misc_register(&i_slot_device); }
late_initcall(i_slot_init);
MODULE_LICENSE("GPL");
