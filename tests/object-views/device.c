// SPDX-License-Identifier: GPL-2.0-only
/* Test owner for Linux's real noop_llseek callback and open-time resolver. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/file.h>
#include <linux/workqueue.h>
#include <linux/completion.h>
#include <linux/hrtimer.h>
#include <linux/interrupt.h>
#include <linux/major.h>
#include <linux/uaccess.h>
#include <linux/ebpfos_file_view.h>
#include "commands.h"
static DECLARE_WAIT_QUEUE_HEAD(held_wait);
static atomic_t entered = ATOMIC_INIT(0), released = ATOMIC_INIT(0);
struct call { struct work_struct work; struct file *file; loff_t result; bool fresh, hold; };
/* Observe real memory-device operations without adding an indirection to
 * their dispatch. These two null_lseek versions do not sleep; arbitrary
 * file operations must never be called from the timer interrupt. */
struct context_call {
 struct work_struct work;
 struct hrtimer timer;
 struct completion done;
 struct file *held, *fresh;
 struct rt_object_context result;
 int error;
};
static void context_samples(struct context_call *call, bool interrupt)
{
 loff_t (*held_target)(struct file *, loff_t, int) = READ_ONCE(call->held->f_op->llseek);
 loff_t (*fresh_target)(struct file *, loff_t, int) = READ_ONCE(call->fresh->f_op->llseek);
 loff_t held = held_target(call->held, 0, SEEK_SET);
 loff_t fresh = fresh_target(call->fresh, 0, SEEK_SET);
 unsigned int i;
 for (i = 1; i < call->result.calls; ++i) {
  call->result.errors += held_target(call->held, 0, SEEK_SET) != held;
  call->result.errors += fresh_target(call->fresh, 0, SEEK_SET) != fresh;
 }
 if (interrupt) {call->result.interrupt_held = held;call->result.interrupt_fresh = fresh;call->result.interrupt_private = held_target != fresh_target;}
 else {call->result.worker_held = held;call->result.worker_fresh = fresh;call->result.worker_private = held_target != fresh_target;}
}
static enum hrtimer_restart context_interrupt(struct hrtimer *timer)
{
 struct context_call *call = container_of(timer, struct context_call, timer);
 call->result.interrupt_hard = !!in_hardirq();
 context_samples(call, true);
 complete(&call->done);
 return HRTIMER_NORESTART;
}
static void context_worker(struct work_struct *work)
{
 struct context_call *call = container_of(work, struct context_call, work);
 call->result.worker_kernel = !!(current->flags & PF_KTHREAD) && !current->mm;
 call->result.worker_pid = task_pid_nr(current);
 call->fresh = filp_open("/dev/zero", O_RDONLY, 0);
 if (IS_ERR(call->fresh)) {call->error = PTR_ERR(call->fresh);call->fresh = NULL;return;}
 context_samples(call, false);
}
static long observe_context(unsigned long argument)
{
 struct context_call call = {};
 if (copy_from_user(&call.result, (void __user *)argument, sizeof(call.result))) return -EFAULT;
 if (!call.result.calls || call.result.calls > 1024) return -EINVAL;
 call.held = fget(call.result.descriptor);
 if (!call.held) return -EBADF;
 if (!S_ISCHR(file_inode(call.held)->i_mode) || file_inode(call.held)->i_rdev != MKDEV(MEM_MAJOR, 5)) {fput(call.held);return -EINVAL;}
 call.result.worker_kernel = call.result.interrupt_hard = call.result.errors = 0;
 call.result.caller_pid = task_pid_nr(current);
 init_completion(&call.done);
 INIT_WORK(&call.work, context_worker);
 schedule_work(&call.work);flush_work(&call.work);
 if (!call.error) {
  hrtimer_setup(&call.timer, context_interrupt, CLOCK_MONOTONIC, HRTIMER_MODE_REL_HARD);
  hrtimer_start(&call.timer, ns_to_ktime(1000000), HRTIMER_MODE_REL_HARD);
  if (!wait_for_completion_timeout(&call.done, HZ)) call.error = -ETIMEDOUT;
  hrtimer_cancel(&call.timer);
 }
 if (call.fresh) fput(call.fresh);
 fput(call.held);
 if (call.error) return call.error;
 return copy_to_user((void __user *)argument, &call.result, sizeof(call.result)) ? -EFAULT : 0;
}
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
 if (command == RT_OBJECT_CONTEXT) return observe_context(argument);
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
