// SPDX-License-Identifier: GPL-2.0
/* Test-only native syscall-entry oracle and task-context copy comparison. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/tracepoint.h>
#include <linux/sched.h>
#include <linux/interrupt.h>
#include <linux/mutex.h>
#include <linux/uaccess.h>
#include <linux/rcupdate.h>
#include "abi.h"
static DEFINE_MUTEX(lock);
static struct tracepoint *entry;
static struct px3_state state;
static const u64 payload[2] = {0xa7a6a5a4a3a2a1a0ULL, 0xafaeadacabaaa9a8ULL};
static u64 identity(void) { return ((u64)task_tgid_vnr(current) << 32) | task_pid_vnr(current); }
static void syscall_entry(void *unused, struct pt_regs *regs, long id)
{
 unsigned int pc;
 int rcu, pf;
 bool irq;
 if (id != 186 || !READ_ONCE(state.armed) || identity() != state.task) return;
 WRITE_ONCE(state.armed, 0);
 pc = preempt_count(); rcu = rcu_preempt_depth(); pf = current->pagefault_disabled; irq = irqs_disabled();
 state.irq_disabled = irq; state.interrupt = in_interrupt() != 0;
 state.status = copy_to_user_nofault((void __user *)(unsigned long)state.address, payload, sizeof(payload));
 state.changed_state = pc != preempt_count() || rcu != rcu_preempt_depth() ||
                       pf != current->pagefault_disabled || irq != irqs_disabled();
 state.calls++;
}
static void find_entry(struct tracepoint *tp, void *unused)
{
 if (!strcmp(tp->name, "sys_enter")) entry = tp;
}
static long invoke(struct file *file, unsigned int cmd, unsigned long arg)
{
 struct px3_state request;
 long err = 0;
 if (cmd != PX3_ARM && cmd != PX3_READ && cmd != PX3_COPY) return -EINVAL;
 if (cmd != PX3_READ && copy_from_user(&request, (void __user *)arg, sizeof(request))) return -EFAULT;
 mutex_lock(&lock);
 if (cmd == PX3_ARM) {
  state = (struct px3_state){.address = request.address, .task = identity(), .uncopied = ~0U};
  WRITE_ONCE(state.armed, 1);
 } else if (cmd == PX3_READ) {
  request = state;
  if (copy_to_user((void __user *)arg, &request, sizeof(request))) err = -EFAULT;
 } else {
  unsigned long left;
  request = (struct px3_state){.address = request.address, .task = identity(), .calls = 1};
  left = copy_to_user((void __user *)(unsigned long)request.address, payload, sizeof(payload));
  request.uncopied = left; request.status = left ? -EFAULT : 0;
  if (copy_to_user((void __user *)arg, &request, sizeof(request))) err = -EFAULT;
 }
 mutex_unlock(&lock);
 return err;
}
static const struct file_operations operations = {.owner = THIS_MODULE, .unlocked_ioctl = invoke};
static struct miscdevice device = {.minor = MISC_DYNAMIC_MINOR, .name = "px3-user-stores", .fops = &operations};
static int __init start(void)
{
 int err;
 for_each_kernel_tracepoint(find_entry, NULL);
 if (!entry) return -ENOENT;
 err = tracepoint_probe_register(entry, syscall_entry, NULL);
 if (err) return err;
 err = misc_register(&device);
 if (err) { tracepoint_probe_unregister(entry, syscall_entry, NULL); tracepoint_synchronize_unregister(); }
 return err;
}
static void __exit stop(void)
{
 misc_deregister(&device); tracepoint_probe_unregister(entry, syscall_entry, NULL); tracepoint_synchronize_unregister();
}
module_init(start); module_exit(stop); MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: user store effects at real syscall entry");
