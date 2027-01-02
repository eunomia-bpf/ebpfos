// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Native differential oracle only; no hook or extra call in compiled code. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/uaccess.h>
#ifdef EBPFOS_ARRAY_ORACLE
#include "array_native_fields.h"
#define native_object pgd_t
#define native_field array_native_field
#else
#include "flexible_native_fields.h"
#define native_object struct mm_struct
#define native_field flexible_native_field
#endif
struct observation { unsigned long address, input, result; };
static long observe(struct file *file, unsigned int command, unsigned long argument)
{
 struct observation value;
 if (command != 1) return -ENOTTY;
 if (copy_from_user(&value, (void __user *)argument, sizeof(value))) return -EFAULT;
 value.result = native_field((native_object *)value.address, value.input);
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
