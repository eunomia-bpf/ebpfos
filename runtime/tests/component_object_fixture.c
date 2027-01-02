// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/module.h>
#include <linux/fs.h>
#include <linux/miscdevice.h>
#define BODY __attribute__((__noinline__,optnone)) __visible
BODY loff_t rt_component_seek(struct file *file, loff_t offset, int whence) {return offset+10;}
BODY long rt_component_ioctl(struct file *file, unsigned int number, unsigned long argument) {return number+20;}
static const struct file_operations rt_component_file_ops = {
 .owner=THIS_MODULE,.llseek=rt_component_seek,.unlocked_ioctl=rt_component_ioctl,
};
static struct miscdevice device = {.minor=MISC_DYNAMIC_MINOR,.name="rt-component",.fops=&rt_component_file_ops};
static int __init start(void) {return misc_register(&device);}
static void __exit finish(void) {misc_deregister(&device);}
module_init(start);module_exit(finish);
MODULE_LICENSE("GPL");
