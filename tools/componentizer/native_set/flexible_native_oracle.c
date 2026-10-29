// SPDX-License-Identifier: GPL-2.0-only
/* Native differential oracle only; no hook or extra call in compiled code. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/uaccess.h>
#include "flexible_native_fields.h"
struct observation { unsigned long address, input, result; };
static long observe(struct file *file, unsigned int command, unsigned long argument)
{
 struct observation value;
 if (command != 1) return -ENOTTY;
 if (copy_from_user(&value, (void __user *)argument, sizeof(value))) return -EFAULT;
 value.result = flexible_native_field((struct mm_struct *)value.address, value.input);
 return copy_to_user((void __user *)argument, &value, sizeof(value)) ? -EFAULT : 0;
}
static const struct file_operations operations = {
 .owner = THIS_MODULE, .unlocked_ioctl = observe,
};
static struct miscdevice device = {
 .minor = MISC_DYNAMIC_MINOR, .name = "flexible_oracle", .fops = &operations, .mode = 0600,
};
static int __init start(void) { return misc_register(&device); }
static void __exit stop(void) { misc_deregister(&device); }
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Native flexible-allocation differential oracle");
