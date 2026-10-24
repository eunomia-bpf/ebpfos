// SPDX-License-Identifier: GPL-2.0-only
/* Test owner for Linux's real noop_llseek callback and open-time resolver. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/file.h>
#include <linux/workqueue.h>
#include <linux/ebpfos_file_view.h>
struct call { struct work_struct work; struct file *file; loff_t result; bool fresh; };
static void callback(struct work_struct *work)
{
 struct call *call = container_of(work, struct call, work);
 struct file *file = call->fresh ? filp_open("/dev/rt_object", O_RDONLY, 0) : call->file;
 call->result = IS_ERR(file) ? PTR_ERR(file) : file->f_op->llseek(file, 0, SEEK_SET);
 if (call->fresh && !IS_ERR(file)) fput(file);
}
static long invoke(struct file *file, unsigned int command, unsigned long argument)
{
 struct call call = { .file = file, .fresh = command == 1 };
 if (command > 1) return -EINVAL;
 INIT_WORK(&call.work, callback);schedule_work(&call.work);flush_work(&call.work);
 return call.result;
}
static int open_file(struct inode *inode, struct file *file)
{ return ebpfos_file_view_open(file); }
static const struct file_operations file_operations = {
 .owner = THIS_MODULE, .open = open_file, .llseek = noop_llseek, .fsync = noop_fsync, .unlocked_ioctl = invoke,
};
static struct miscdevice device = {
 .minor = MISC_DYNAMIC_MINOR, .name = "rt_object", .fops = &file_operations, .mode = 0600,
};
static int __init start(void) { return misc_register(&device); }
static void __exit stop(void) { misc_deregister(&device); }
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Open-time file callback binding test");
