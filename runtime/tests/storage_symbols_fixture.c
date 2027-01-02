// SPDX-License-Identifier: GPL-2.0-only OR MIT
#ifdef __KERNEL__
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/uaccess.h>
#include <linux/percpu.h>
#endif
#include "storage_symbols_body.h"
#ifdef __KERNEL__
struct sample { unsigned long input, offset, result, address; };
static long observe(struct file *file, unsigned int command, unsigned long argument)
{
 struct sample value;
 if (command != 1) return -ENOTTY;
 if (copy_from_user(&value, (void __user *)argument, sizeof(value))) return -EFAULT;
 preempt_disable();
 value.offset = __my_cpu_offset;
 storage_global = value.input + 17;
 storage_file = value.input * 3 + 23;
 storage_section = value.input * 7 + 31;
 this_cpu_write(storage_cpu, value.input * 11 + 37);
 value.result = storage_read(value.input, value.offset);
 value.address = (unsigned long)&storage_global;
 preempt_enable();
 return copy_to_user((void __user *)argument, &value, sizeof(value)) ? -EFAULT : 0;
}
static const struct file_operations operations = {.owner=THIS_MODULE,.unlocked_ioctl=observe};
static struct miscdevice device = {.minor=MISC_DYNAMIC_MINOR,.name="storage_symbols",.fops=&operations,.mode=0600};
static int __init start(void) { return misc_register(&device); }
static void __exit stop(void) { misc_deregister(&device); }
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Original-storage differential control");
#endif
