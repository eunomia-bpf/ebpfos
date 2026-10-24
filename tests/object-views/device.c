// SPDX-License-Identifier: GPL-2.0-only
/* Test owner for Linux's real noop_llseek callback and open-time resolver. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/file.h>
#include <linux/workqueue.h>
#include <linux/ebpfos_file_view.h>
#include "commands.h"
static DECLARE_WAIT_QUEUE_HEAD(held_wait);
static atomic_t entered = ATOMIC_INIT(0), released = ATOMIC_INIT(0);
struct call { struct work_struct work; struct file *file; loff_t result; bool fresh, hold; };
static void callback(struct work_struct *work)
{
 struct call *call = container_of(work, struct call, work);
 struct file *file = call->fresh ? filp_open("/dev/rt_object", O_RDONLY, 0) : call->file;
 if (IS_ERR(file)) call->result = PTR_ERR(file);
 else {
  loff_t (*target)(struct file *, loff_t, int) = file->f_op->llseek;
  if (call->hold) {
   atomic_set(&entered, 1);
   if (!wait_event_timeout(held_wait, atomic_read(&released), 10 * HZ)) {
    call->result = -ETIMEDOUT;return;
   }
  }
  call->result = target(file, 0, SEEK_SET);
 }
 if (call->fresh && !IS_ERR(file)) fput(file);
}
static long invoke(struct file *file, unsigned int command, unsigned long argument)
{
 struct call call = { .file = file, .fresh = command == RT_OBJECT_FRESH, .hold = command == RT_OBJECT_HOLD };
 if (command == RT_OBJECT_ENTERED) return atomic_read(&entered);
 if (command == RT_OBJECT_RELEASE) { atomic_set(&released, 1);wake_up_all(&held_wait);return 0; }
 if (command == RT_OBJECT_FAULT) return -EFAULT; /* Explicit test fault, not a compiler guard. */
 if (command == RT_OBJECT_CLEAR_TASK) return ebpfos_object_view_select(-1);
 if (command != RT_OBJECT_WORK && command != RT_OBJECT_FRESH && command != RT_OBJECT_HOLD) return -EINVAL;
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
