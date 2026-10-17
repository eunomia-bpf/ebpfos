// SPDX-License-Identifier: GPL-2.0
/* Real native final fput during thread exit, with a private release pause. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/pid.h>
#include <linux/sched/task.h>
#include <linux/sched/signal.h>
#include <linux/wait.h>
#include <linux/rcupdate.h>
#include <linux/delay.h>
#include <linux/uaccess.h>
#include <linux/ktime.h>
#define BEGIN 0x8d1
#define ATTACH 0x8d2
#define JOINED 0x8d3
#define FIRST_GP 0x8d4
#define HELD 0x8d5
#define RELEASE 0x8d6
#define FINISH 0x8d7
struct snapshot {
 s64 state, on_cpu, nvcsw, calls, returns, callback_begin_ns, callback_end_ns;
 s64 callback_tid, in_task, mm_null, pf_exiting, rcu_depth, gate_open;
 s64 waiters, task_matches, entry_retained, function_retained, observed_ns;
};
struct record {
 s64 index, paused, hold_ms, repeat, tid, opened_tid, opens, add_task_ref;
 s64 first_gp_begin_ns, first_gp_end_ns, release_ns, dead_begin_ns, dead_end_ns, dead_polls;
 s64 second_gp_begin_ns, second_gp_end_ns;
 struct snapshot attached, joined, before_gp, after_gp, held, dead, after_second_gp;
};
static struct record r;
static struct task_struct *worker;
static unsigned stage, cases;
static unsigned long saved_entry, saved_function;
static s64 calls, returns, callback_begin_ns, callback_end_ns, callback_tid;
static s64 callback_in_task, callback_mm_null, callback_pf_exiting, callback_rcu_depth;
static bool gate_open;
static DEFINE_MUTEX(control_lock);
static DECLARE_WAIT_QUEUE_HEAD(release_wait);
static void snapshot(struct snapshot *s, bool capture)
{
 wait_queue_entry_t *entry;
 unsigned long flags;
 memset(s, 0, sizeof(*s));
 /* Observe irrevocable TASK_DEAD before acquiring finish_task's on_cpu release. */
 s->state = READ_ONCE(worker->__state);
 s->on_cpu = smp_load_acquire(&worker->on_cpu); s->nvcsw = READ_ONCE(worker->nvcsw);
 s->calls = READ_ONCE(calls); s->returns = READ_ONCE(returns);
 s->callback_begin_ns = READ_ONCE(callback_begin_ns); s->callback_end_ns = READ_ONCE(callback_end_ns);
 s->callback_tid = READ_ONCE(callback_tid); s->in_task = READ_ONCE(callback_in_task);
 s->mm_null = READ_ONCE(callback_mm_null); s->pf_exiting = READ_ONCE(callback_pf_exiting);
 s->rcu_depth = READ_ONCE(callback_rcu_depth); s->gate_open = READ_ONCE(gate_open);
 spin_lock_irqsave(&release_wait.lock, flags);
 list_for_each_entry(entry, &release_wait.head, entry) {
  s->waiters++;
  if (entry->private != worker) continue;
  s->task_matches = 1;
  if (capture) { saved_entry = (unsigned long)entry; saved_function = (unsigned long)entry->func; }
  s->entry_retained = (unsigned long)entry == saved_entry;
  s->function_retained = (unsigned long)entry->func == saved_function;
 }
 spin_unlock_irqrestore(&release_wait.lock, flags);
 s->observed_ns = ktime_get_ns();
}
static int await_paused(struct snapshot *s, bool capture)
{
 u64 deadline = ktime_get_ns()+1000000000ULL;
 for (;;) {
  snapshot(s, capture);
  if (s->calls == 1 && !s->returns && s->waiters == 1 && s->task_matches && s->state == TASK_UNINTERRUPTIBLE && !s->on_cpu) return 0;
  if (ktime_get_ns() >= deadline) return -ETIMEDOUT;
  usleep_range(50,100);
 }
}
static int exit_open(struct inode *inode, struct file *file)
{
 int error = 0;
 mutex_lock(&control_lock);
 if (stage != 1 || r.opens) error = -EBUSY;
 else { r.opens++; r.opened_tid = task_pid_nr(current); }
 mutex_unlock(&control_lock); return error;
}
static int exit_release(struct inode *inode, struct file *file)
{
 WRITE_ONCE(callback_tid, task_pid_nr(current));
 WRITE_ONCE(callback_in_task, in_task()); WRITE_ONCE(callback_mm_null, !current->mm);
 WRITE_ONCE(callback_pf_exiting, !!(current->flags & PF_EXITING));
#ifdef CONFIG_PREEMPT_RCU
 WRITE_ONCE(callback_rcu_depth, READ_ONCE(current->rcu_read_lock_nesting));
#else
 WRITE_ONCE(callback_rcu_depth, -1);
#endif
 WRITE_ONCE(callback_begin_ns, ktime_get_ns()); WRITE_ONCE(calls, 1);
 if (r.paused) wait_event(release_wait, READ_ONCE(gate_open));
 WRITE_ONCE(callback_end_ns, ktime_get_ns()); WRITE_ONCE(returns, 1);
 return 0;
}
static void open_gate(void)
{ WRITE_ONCE(gate_open, true); wake_up(&release_wait); }
static long control_ioctl(struct file *file, unsigned cmd, unsigned long arg)
{
 struct record input;
 int error = 0;
 mutex_lock(&control_lock);
 if (cmd == BEGIN) {
  if (stage) { error = -EBUSY; goto out; }
  if (copy_from_user(&input, (void __user *)arg, sizeof(input))) { error = -EFAULT; goto out; }
  r = input; calls = returns = callback_begin_ns = callback_end_ns = callback_tid = 0;
  callback_in_task = callback_mm_null = callback_pf_exiting = callback_rcu_depth = 0;
  saved_entry = saved_function = 0; gate_open = false; stage = 1;
 } else if (cmd == ATTACH && stage == 1) {
  struct pid *pid;
  if (copy_from_user(&input, (void __user *)arg, sizeof(input))) { error = -EFAULT; goto out; }
  r.tid = input.tid;
  if (r.tid != r.opened_tid || r.opens != 1) { error = -EINVAL; goto out; }
  pid = find_get_pid(r.tid); worker = get_pid_task(pid, PIDTYPE_PID); put_pid(pid);
  if (!worker) { error = -ESRCH; goto out; }
  r.add_task_ref = 1; snapshot(&r.attached, false); stage = 2;
 } else if (cmd == JOINED && stage == 2) {
  snapshot(&r.joined, false); stage = 3;
 } else if (cmd == FIRST_GP && stage == 3) {
  if (r.paused) error = await_paused(&r.before_gp, true);
  else snapshot(&r.before_gp, false);
  if (!error) {
   r.first_gp_begin_ns = ktime_get_ns(); synchronize_rcu(); r.first_gp_end_ns = ktime_get_ns();
   snapshot(&r.after_gp, false); stage = 4;
  }
 } else if (cmd == HELD && stage == 4) {
  if (r.paused) error = await_paused(&r.held, false);
  else snapshot(&r.held, false);
  if (!error) stage = 5;
 } else if (cmd == RELEASE && stage == 5) {
  u64 deadline;
  r.release_ns = ktime_get_ns(); open_gate();
  r.dead_begin_ns = ktime_get_ns(); deadline = r.dead_begin_ns+1000000000ULL;
  for (;;) {
   snapshot(&r.dead, false); r.dead_polls++;
   if (r.dead.state == TASK_DEAD && !r.dead.on_cpu) break;
   if (ktime_get_ns() >= deadline) { error = -ETIMEDOUT; goto out; }
   usleep_range(20,40);
  }
  r.dead_end_ns = ktime_get_ns();
  r.second_gp_begin_ns = ktime_get_ns(); synchronize_rcu(); r.second_gp_end_ns = ktime_get_ns();
  snapshot(&r.after_second_gp, false); stage = 6;
 } else if (cmd == FINISH && stage == 6) {
  put_task_struct(worker); worker = NULL; cases++; stage = 0;
 } else error = -EINVAL;
out:
 if (copy_to_user((void __user *)arg, &r, sizeof(r))) error = -EFAULT;
 mutex_unlock(&control_lock); return error;
}
static int control_release(struct inode *inode, struct file *file)
{
 mutex_lock(&control_lock); open_gate();
 if (worker) { put_task_struct(worker); worker = NULL; }
 stage = 0; mutex_unlock(&control_lock); return 0;
}
static const struct file_operations control_ops = { .owner = THIS_MODULE, .unlocked_ioctl = control_ioctl, .release = control_release };
static const struct file_operations exit_ops = { .owner = THIS_MODULE, .open = exit_open, .release = exit_release };
static struct miscdevice control_device = { .minor = MISC_DYNAMIC_MINOR, .name = "px1joinexit", .fops = &control_ops };
static struct miscdevice exit_device = { .minor = MISC_DYNAMIC_MINOR, .name = "px1exitfile", .fops = &exit_ops };
static int __init probe_init(void)
{
 int error = misc_register(&control_device);
 if (error) return error;
 error = misc_register(&exit_device);
 if (error) misc_deregister(&control_device);
 return error;
}
static void __exit probe_exit(void)
{
 misc_deregister(&exit_device); misc_deregister(&control_device);
 pr_info("PX1_RESULT cases=%u status=%s\n", cases, cases == 24 ? "pass" : "incomplete");
}
module_init(probe_init); module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("User thread join and ordinary RCU versus a paused native exit file release");
