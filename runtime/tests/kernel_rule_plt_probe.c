/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
/* The same direct-call probe builds on stock, current and PLT kernels.
 * All rule and entry operations use the existing userspace controller. */
#include <linux/module.h>
#include <linux/fs.h>
#include <linux/miscdevice.h>
#include <linux/perf_event.h>
#include <linux/completion.h>
#include <linux/timer.h>
#include <linux/delay.h>
#include <linux/uaccess.h>
#include "kernel_rule_fixture.h"
#define BODY __attribute__((__noinline__,optnone)) __visible
struct l6_object;
#include "kernel_rule_plt_fixture.h"
static long command(struct file *file, unsigned number, unsigned long argument)
{
 if (number < L6_PLT_CALL || number > L6_PLT_OTHER_CODE) return -EINVAL;
 return l6_plt_command(NULL, number, argument);
}
static const struct file_operations l6_files = {.owner=THIS_MODULE,.unlocked_ioctl=command,
#ifdef CONFIG_IO_URING
 .uring_cmd=l6_uring_command,
#endif
};
static struct miscdevice device = {.minor=MISC_DYNAMIC_MINOR,.name="l6-rules",.fops=&l6_files};
static int __init start(void) { return misc_register(&device); }
static void __exit finish(void) { misc_deregister(&device); }
module_init(start);module_exit(finish);
MODULE_LICENSE("GPL");
