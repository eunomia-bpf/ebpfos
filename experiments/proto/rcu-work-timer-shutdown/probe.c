// SPDX-License-Identifier: GPL-2.0
/* RCU -> sleeping work -> timer, with native shutdown versus deletion. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/sched/task.h>
#include <linux/rcupdate.h>
#include <linux/workqueue.h>
#include <linux/timer.h>
#include <linux/wait.h>
#include <linux/delay.h>
#include <linux/uaccess.h>
#include <linux/ktime.h>
#define BEGIN 0x8f1
#define HELD 0x8f2
#define STOP_TIMER 0x8f3
#define RELEASE_WORK 0x8f4
#define OBSERVED 0x8f5
#define FINISH 0x8f6
struct snapshot {
 s64 timer_pending, timer_function, work_busy, work_function;
 s64 rcu_calls, work_calls, work_returns, timer_calls;
 s64 state, on_cpu, waiters, task_matches, entry_retained, function_retained, gate_open, observed_ns;
};
struct record {
 s64 index, mode, hold_ms, repeat, early_cancel_result, early_cancel_begin_ns, early_cancel_end_ns;
 s64 initial_arm_result, pre_shutdown_result, pre_shutdown_begin_ns, pre_shutdown_end_ns;
 s64 root_queue_begin_ns, root_queue_end_ns, rcu_begin_ns, rcu_end_ns, rcu_softirq, rcu_in_task, queue_work_result;
 s64 barrier_begin_ns, barrier_end_ns, work_begin_ns, work_end_ns, worker_tid, work_in_task, work_preempt, work_irq_disabled;
 s64 stop_result, stop_begin_ns, stop_end_ns, release_ns, cancel_result, cancel_begin_ns, cancel_end_ns;
 s64 rearm_result, rearm_begin_ns, rearm_end_ns, rearm_pending, rearm_function;
 s64 cleanup_result, cleanup_begin_ns, cleanup_end_ns;
 struct snapshot before_root, parked, held, stopped, after_cancel, observed, cleaned;
};
static struct record r;
static struct timer_list owned_timer;
static struct work_struct owned_work;
static struct rcu_head root;
static struct task_struct *worker_ref;
static atomic_t rcu_calls=ATOMIC_INIT(0), work_calls=ATOMIC_INIT(0), work_returns=ATOMIC_INIT(0), timer_calls=ATOMIC_INIT(0);
static unsigned stage, cases;
static bool gate_open;
static unsigned long saved_entry, saved_function;
static DEFINE_MUTEX(control_lock);
static DECLARE_WAIT_QUEUE_HEAD(work_gate);
static void work_fn(struct work_struct *work)
{
 struct task_struct *task = current;
 get_task_struct(task); WRITE_ONCE(worker_ref, task);
 WRITE_ONCE(r.work_begin_ns, ktime_get_ns()); WRITE_ONCE(r.worker_tid, task_pid_nr(task));
 WRITE_ONCE(r.work_in_task, in_task()); WRITE_ONCE(r.work_preempt, preempt_count()); WRITE_ONCE(r.work_irq_disabled, irqs_disabled());
 atomic_inc(&work_calls); wait_event(work_gate, READ_ONCE(gate_open));
 WRITE_ONCE(r.rearm_begin_ns, ktime_get_ns());
 WRITE_ONCE(r.rearm_result, mod_timer(&owned_timer, jiffies+msecs_to_jiffies(60000)));
 WRITE_ONCE(r.rearm_end_ns, ktime_get_ns());
 WRITE_ONCE(r.rearm_pending, timer_pending(&owned_timer)); WRITE_ONCE(r.rearm_function, !!READ_ONCE(owned_timer.function));
 WRITE_ONCE(r.work_end_ns, ktime_get_ns()); atomic_inc(&work_returns);
}
static void timer_fn(struct timer_list *timer)
{ atomic_inc(&timer_calls); schedule_work(&owned_work); }
static void rcu_fn(struct rcu_head *head)
{
 WRITE_ONCE(r.rcu_begin_ns, ktime_get_ns()); WRITE_ONCE(r.rcu_softirq, in_serving_softirq()); WRITE_ONCE(r.rcu_in_task, in_task());
 atomic_inc(&rcu_calls); WRITE_ONCE(r.queue_work_result, schedule_work(&owned_work)); WRITE_ONCE(r.rcu_end_ns, ktime_get_ns());
}
static void snapshot(struct snapshot *s, bool capture)
{
 struct task_struct *task = READ_ONCE(worker_ref);
 wait_queue_entry_t *entry;
 unsigned long flags;
 memset(s, 0, sizeof(*s));
 s->timer_pending = timer_pending(&owned_timer); s->timer_function = !!READ_ONCE(owned_timer.function);
 s->work_busy = work_busy(&owned_work); s->work_function = READ_ONCE(owned_work.func) == work_fn;
 s->rcu_calls = atomic_read(&rcu_calls); s->work_calls = atomic_read(&work_calls); s->work_returns = atomic_read(&work_returns); s->timer_calls = atomic_read(&timer_calls);
 if (task) { s->state = READ_ONCE(task->__state); s->on_cpu = smp_load_acquire(&task->on_cpu); }
 spin_lock_irqsave(&work_gate.lock, flags);
 list_for_each_entry(entry, &work_gate.head, entry) {
  s->waiters++;
  if (entry->private != task) continue;
  s->task_matches = 1;
  if (capture) { saved_entry = (unsigned long)entry; saved_function = (unsigned long)entry->func; }
  s->entry_retained = (unsigned long)entry == saved_entry; s->function_retained = (unsigned long)entry->func == saved_function;
 }
 spin_unlock_irqrestore(&work_gate.lock, flags);
 s->gate_open = READ_ONCE(gate_open); s->observed_ns = ktime_get_ns();
}
static int await_parked(struct snapshot *s)
{
 u64 deadline = ktime_get_ns()+1000000000ULL;
 for (;;) {
  snapshot(s, true);
  if (s->work_calls == 1 && !s->work_returns && s->state == TASK_UNINTERRUPTIBLE && !s->on_cpu && s->waiters == 1 && s->task_matches) return 0;
  if (ktime_get_ns() >= deadline) return -ETIMEDOUT;
  usleep_range(50,100);
 }
}
static long control_ioctl(struct file *file, unsigned cmd, unsigned long arg)
{
 struct record input;
 int error = 0;
 mutex_lock(&control_lock);
 if (cmd == BEGIN && !stage) {
  if (copy_from_user(&input, (void __user *)arg, sizeof(input))) { error = -EFAULT; goto out; }
  if (input.mode < 0 || input.mode > 2) { error = -EINVAL; goto out; }
  r = input; saved_entry = saved_function = 0; gate_open = false;
  atomic_set(&rcu_calls, 0); atomic_set(&work_calls, 0); atomic_set(&work_returns, 0); atomic_set(&timer_calls, 0);
  INIT_WORK(&owned_work, work_fn); timer_setup(&owned_timer, timer_fn, 0);
  r.initial_arm_result = mod_timer(&owned_timer, jiffies+msecs_to_jiffies(60000));
  r.early_cancel_begin_ns = ktime_get_ns(); r.early_cancel_result = cancel_work_sync(&owned_work); r.early_cancel_end_ns = ktime_get_ns();
  r.pre_shutdown_result = -1; r.stop_result = -1;
  if (r.mode == 2) {
   r.pre_shutdown_begin_ns = ktime_get_ns(); r.pre_shutdown_result = timer_shutdown_sync(&owned_timer); r.pre_shutdown_end_ns = ktime_get_ns();
  }
  snapshot(&r.before_root, false);
  r.root_queue_begin_ns = ktime_get_ns(); call_rcu(&root, rcu_fn); r.root_queue_end_ns = ktime_get_ns();
  r.barrier_begin_ns = ktime_get_ns(); rcu_barrier(); r.barrier_end_ns = ktime_get_ns();
  error = await_parked(&r.parked); if (!error) stage = 1;
 } else if (cmd == HELD && stage == 1) {
  snapshot(&r.held, false); stage = 2;
 } else if (cmd == STOP_TIMER && stage == 2) {
  if (r.mode != 2) {
   r.stop_begin_ns = ktime_get_ns();
   r.stop_result = r.mode == 0 ? timer_delete_sync(&owned_timer) : timer_shutdown_sync(&owned_timer);
   r.stop_end_ns = ktime_get_ns();
  }
  snapshot(&r.stopped, false); stage = 3;
 } else if (cmd == RELEASE_WORK && stage == 3) {
  r.release_ns = ktime_get_ns(); WRITE_ONCE(gate_open, true); wake_up(&work_gate);
  r.cancel_begin_ns = ktime_get_ns(); r.cancel_result = cancel_work_sync(&owned_work); r.cancel_end_ns = ktime_get_ns();
  snapshot(&r.after_cancel, false); stage = 4;
 } else if (cmd == OBSERVED && stage == 4) {
  snapshot(&r.observed, false);
  r.cleanup_begin_ns = ktime_get_ns(); r.cleanup_result = timer_shutdown_sync(&owned_timer); r.cleanup_end_ns = ktime_get_ns();
  snapshot(&r.cleaned, false); stage = 5;
 } else if (cmd == FINISH && stage == 5) {
  put_task_struct(worker_ref); worker_ref = NULL; stage = 0; cases++;
 } else error = -EINVAL;
out:
 if (copy_to_user((void __user *)arg, &r, sizeof(r))) error = -EFAULT;
 mutex_unlock(&control_lock); return error;
}
static int control_release(struct inode *inode, struct file *file)
{
 mutex_lock(&control_lock);
 timer_shutdown_sync(&owned_timer); rcu_barrier(); WRITE_ONCE(gate_open, true); wake_up(&work_gate); cancel_work_sync(&owned_work);
 if (worker_ref) { put_task_struct(worker_ref); worker_ref = NULL; }
 stage = 0; mutex_unlock(&control_lock); return 0;
}
static const struct file_operations control_ops = { .owner=THIS_MODULE, .unlocked_ioctl=control_ioctl, .release=control_release };
static struct miscdevice controller = { .minor=MISC_DYNAMIC_MINOR, .name="px1shutdown", .fops=&control_ops };
static int __init probe_init(void)
{ INIT_WORK(&owned_work, work_fn); timer_setup(&owned_timer, timer_fn, 0); return misc_register(&controller); }
static void __exit probe_exit(void)
{
 misc_deregister(&controller); timer_shutdown_sync(&owned_timer); rcu_barrier(); cancel_work_sync(&owned_work);
 pr_info("PX1_RESULT cases=%u status=%s\n", cases, cases == 24 ? "pass" : "incomplete");
}
module_init(probe_init); module_exit(probe_exit); MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Native RCU, sleeping work and timer shutdown closure");
