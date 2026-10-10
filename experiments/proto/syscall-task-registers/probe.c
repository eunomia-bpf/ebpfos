// SPDX-License-Identifier: GPL-2.0
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/tracepoint.h>
#include <linux/sched.h>
#include <linux/uaccess.h>
#include <linux/mutex.h>
#include <asm/ptrace.h>
#include "abi.h"
static DEFINE_MUTEX(lock);
static struct tracepoint *entry;
static struct px3_state state;
static u64 identity(void) { return ((u64)task_tgid_vnr(current) << 32) | task_pid_vnr(current); }
static void syscall_entry(void *unused, struct pt_regs *regs, long id)
{
 struct px3_frame *f = &state.frame;
 if (id != 186 || !READ_ONCE(state.armed) || identity() != state.task) return;
 WRITE_ONCE(state.armed, 0);
 f->args[0] = regs->di; f->args[1] = regs->si; f->args[2] = regs->dx;
 f->args[3] = regs->r10; f->args[4] = regs->r8; f->args[5] = regs->r9;
 f->orig_ax = regs->orig_ax; f->ax = regs->ax; f->ip = regs->ip; f->sp = regs->sp;
 f->flags = regs->flags; f->cs = regs->cs; f->ss = regs->ss;
 f->same_frame = regs == task_pt_regs(current);
 state.calls++;
}
static void find_entry(struct tracepoint *tp, void *unused) { if (!strcmp(tp->name, "sys_enter")) entry = tp; }
static long invoke(struct file *file, unsigned int cmd, unsigned long arg)
{
 struct px3_state request;
 long err = 0;
 if (cmd != PX3_ARM && cmd != PX3_READ) return -EINVAL;
 if (cmd == PX3_ARM && copy_from_user(&request, (void __user *)arg, sizeof(request))) return -EFAULT;
 mutex_lock(&lock);
 if (cmd == PX3_ARM) {
  state = (struct px3_state){.task = identity()}; WRITE_ONCE(state.armed, 1);
 } else if (copy_to_user((void __user *)arg, &state, sizeof(state))) err = -EFAULT;
 mutex_unlock(&lock); return err;
}
static const struct file_operations operations = {.owner = THIS_MODULE, .unlocked_ioctl = invoke};
static struct miscdevice device = {.minor = MISC_DYNAMIC_MINOR, .name = "px3-task-regs", .fops = &operations};
static int __init start(void)
{
 int err;
 for_each_kernel_tracepoint(find_entry, NULL); if (!entry) return -ENOENT;
 err = tracepoint_probe_register(entry, syscall_entry, NULL); if (err) return err;
 err = misc_register(&device);
 if (err) { tracepoint_probe_unregister(entry, syscall_entry, NULL); tracepoint_synchronize_unregister(); }
 return err;
}
static void __exit stop(void) { misc_deregister(&device); tracepoint_probe_unregister(entry, syscall_entry, NULL); tracepoint_synchronize_unregister(); }
module_init(start); module_exit(stop); MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: saved task-register reads at real syscall entry");
