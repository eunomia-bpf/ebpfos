// SPDX-License-Identifier: GPL-2.0
/* A sleeping work body consumes a pipe prefix before successor cancellation. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/file.h>
#include <linux/sched/task.h>
#include <linux/kthread.h>
#include <linux/rcupdate.h>
#include <linux/workqueue.h>
#include <linux/timer.h>
#include <linux/wait.h>
#include <linux/completion.h>
#include <linux/delay.h>
#include <linux/uaccess.h>
#include <linux/ktime.h>
#define BEGIN 0x901
#define HELD 0x902
#define START_DRAIN 0x903
#define DRAIN_HELD 0x904
#define RELEASE_WORK 0x905
#define OBSERVED 0x906
#define FINISH 0x907
struct snapshot {
 s64 timer_pending, timer_function, work_busy, work_function, rcu_calls, timer_calls, work_calls, work_returns;
 s64 state, on_cpu, waiters, task_matches, entry_retained, function_retained, gate_open;
 s64 drain_state, drain_on_cpu, drain_done, observed_ns, consumed_bytes, read_calls, content_errors;
};
struct event { s64 begin_ns, end_ns, tid, in_task, preempt, irq_disabled, rearm_result, rearm_pending, prefix_result, prefix_ns, suffix_result, suffix_ns; };
struct record {
 s64 index, mode, hold_ms, repeat, read_fd, width;
 s64 root_queue_ns, rcu_begin_ns, rcu_end_ns, root_work_result, barrier_begin_ns, barrier_end_ns;
 s64 arm_begin_ns, arm_end_ns, arm_result, timer_begin_ns, timer_end_ns, timer_work_result, timer_softirq, timer_in_task;
 s64 stop_begin_ns, stop_end_ns, stop_result, drain_begin_ns, drain_end_ns, drain_result;
 s64 release_ns, join_begin_ns, join_end_ns, join_result, overlap_errors;
 struct event events[2];
 struct snapshot parked, queued, held, stopped, draining, drain_held, joined, observed;
};
static struct record r, input_record;
static struct timer_list owned_timer;
static struct work_struct owned_work;
static struct rcu_head root;
static struct file *pipe_reader;
static atomic_t consumed_bytes=ATOMIC_INIT(0), read_calls=ATOMIC_INIT(0), content_errors=ATOMIC_INIT(0);
static struct task_struct *worker_ref, *drain_task;
static atomic_t rcu_calls=ATOMIC_INIT(0), timer_calls=ATOMIC_INIT(0), work_calls=ATOMIC_INIT(0), work_returns=ATOMIC_INIT(0), active=ATOMIC_INIT(0), overlap_errors=ATOMIC_INIT(0);
static unsigned stage, cases;
static bool gate_open;
static unsigned long saved_entry, saved_function;
static DEFINE_MUTEX(control_lock);
static DECLARE_WAIT_QUEUE_HEAD(work_gate);
static DECLARE_COMPLETION(drain_done);
static s64 consume_chunk(unsigned chunk)
{
 char bytes[64]; unsigned i;
 s64 n = kernel_read(pipe_reader, bytes, r.width, NULL);
 atomic_inc(&read_calls);
 if (n > 0) atomic_add(n, &consumed_bytes);
 if (n != r.width) atomic_inc(&content_errors);
 for (i = 0; i < (n > 0 ? n : 0); i++)
  if (bytes[i] != 'A'+chunk) atomic_inc(&content_errors);
 return n;
}
static void work_fn(struct work_struct *work)
{
 unsigned id = atomic_inc_return(&work_calls)-1;
 struct event *e;
 if (id >= 2) { atomic_inc(&overlap_errors); atomic_inc(&work_returns); return; }
 if (atomic_inc_return(&active) != 1) atomic_inc(&overlap_errors);
 e = &r.events[id]; WRITE_ONCE(e->begin_ns, ktime_get_ns()); WRITE_ONCE(e->tid, task_pid_nr(current));
 WRITE_ONCE(e->in_task, in_task()); WRITE_ONCE(e->preempt, preempt_count()); WRITE_ONCE(e->irq_disabled, irqs_disabled());
 WRITE_ONCE(e->prefix_result, consume_chunk(id*2)); WRITE_ONCE(e->prefix_ns, ktime_get_ns());
 if (!id) {
  get_task_struct(current); WRITE_ONCE(worker_ref, current);
  wait_event(work_gate, READ_ONCE(gate_open));
 }
 WRITE_ONCE(e->suffix_result, consume_chunk(id*2+1)); WRITE_ONCE(e->suffix_ns, ktime_get_ns());
 WRITE_ONCE(e->rearm_result, mod_timer(&owned_timer, jiffies+msecs_to_jiffies(60000)));
 WRITE_ONCE(e->rearm_pending, timer_pending(&owned_timer)); WRITE_ONCE(e->end_ns, ktime_get_ns());
 atomic_dec(&active); atomic_inc(&work_returns);
}
static void timer_fn(struct timer_list *timer)
{
 WRITE_ONCE(r.timer_begin_ns, ktime_get_ns()); WRITE_ONCE(r.timer_softirq, in_serving_softirq()); WRITE_ONCE(r.timer_in_task, in_task());
 atomic_inc(&timer_calls); WRITE_ONCE(r.timer_work_result, schedule_work(&owned_work)); WRITE_ONCE(r.timer_end_ns, ktime_get_ns());
}
static void rcu_fn(struct rcu_head *head)
{
 WRITE_ONCE(r.rcu_begin_ns, ktime_get_ns()); atomic_inc(&rcu_calls);
 WRITE_ONCE(r.root_work_result, schedule_work(&owned_work)); WRITE_ONCE(r.rcu_end_ns, ktime_get_ns());
}
static int drain_fn(void *unused)
{
 WRITE_ONCE(r.drain_begin_ns, ktime_get_ns());
 WRITE_ONCE(r.drain_result, r.mode == 0 ? cancel_work_sync(&owned_work) : flush_work(&owned_work));
 WRITE_ONCE(r.drain_end_ns, ktime_get_ns()); complete_all(&drain_done); return 0;
}
static void snapshot(struct snapshot *s, bool capture)
{
 struct task_struct *task = READ_ONCE(worker_ref);
 wait_queue_entry_t *entry;
 unsigned long flags;
 memset(s, 0, sizeof(*s));
 s->timer_pending = timer_pending(&owned_timer); s->timer_function = !!READ_ONCE(owned_timer.function);
 s->work_busy = work_busy(&owned_work); s->work_function = READ_ONCE(owned_work.func) == work_fn;
 s->rcu_calls = atomic_read(&rcu_calls); s->timer_calls = atomic_read(&timer_calls); s->work_calls = atomic_read(&work_calls); s->work_returns = atomic_read(&work_returns);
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
 s->gate_open = READ_ONCE(gate_open);
 if (drain_task) { s->drain_state = READ_ONCE(drain_task->__state); s->drain_on_cpu = smp_load_acquire(&drain_task->on_cpu); }
 s->consumed_bytes = atomic_read(&consumed_bytes); s->read_calls = atomic_read(&read_calls); s->content_errors = atomic_read(&content_errors);
 s->drain_done = completion_done(&drain_done); s->observed_ns = ktime_get_ns();
}
static int await_state(struct snapshot *s, unsigned busy, unsigned timers, bool draining)
{
 u64 deadline = ktime_get_ns()+1000000000ULL;
 for (;;) {
  snapshot(s, !timers);
  if (s->work_calls == 1 && !s->work_returns && s->state == TASK_UNINTERRUPTIBLE && !s->on_cpu && s->waiters == 1 && s->task_matches &&
      s->work_busy == busy && s->timer_calls == timers && (!timers || READ_ONCE(r.timer_end_ns)) &&
      (!draining || (READ_ONCE(r.drain_begin_ns) && !s->drain_done && s->drain_state == TASK_UNINTERRUPTIBLE && !s->drain_on_cpu))) return 0;
  if (ktime_get_ns() >= deadline) return -ETIMEDOUT;
  usleep_range(50,100);
 }
}
static long control_ioctl(struct file *file, unsigned cmd, unsigned long arg)
{
 int error = 0;
 mutex_lock(&control_lock);
 if (cmd == BEGIN && !stage) {
  if (copy_from_user(&input_record, (void __user *)arg, sizeof(input_record))) { error = -EFAULT; goto out; }
  if (input_record.mode < 0 || input_record.mode > 1 || input_record.width < 1 || input_record.width > 64) { error = -EINVAL; goto out; }
  pipe_reader = fget(input_record.read_fd); if (!pipe_reader) { error = -EBADF; goto out; }
  atomic_set(&consumed_bytes, 0); atomic_set(&read_calls, 0); atomic_set(&content_errors, 0);
  r = input_record; saved_entry = saved_function = 0; gate_open = false; reinit_completion(&drain_done);
  atomic_set(&rcu_calls, 0); atomic_set(&timer_calls, 0); atomic_set(&work_calls, 0); atomic_set(&work_returns, 0); atomic_set(&active, 0); atomic_set(&overlap_errors, 0);
  INIT_WORK(&owned_work, work_fn); timer_setup(&owned_timer, timer_fn, 0);
  r.root_queue_ns = ktime_get_ns(); call_rcu(&root, rcu_fn);
  r.barrier_begin_ns = ktime_get_ns(); rcu_barrier(); r.barrier_end_ns = ktime_get_ns();
  error = await_state(&r.parked, 2, 0, false); if (error) goto out;
  r.arm_begin_ns = ktime_get_ns(); r.arm_result = mod_timer(&owned_timer, jiffies+1); r.arm_end_ns = ktime_get_ns();
  error = await_state(&r.queued, 3, 1, false); if (!error) stage = 1;
 } else if (cmd == HELD && stage == 1) {
  snapshot(&r.held, false); stage = 2;
 } else if (cmd == START_DRAIN && stage == 2) {
  r.stop_begin_ns = ktime_get_ns(); r.stop_result = timer_shutdown_sync(&owned_timer); r.stop_end_ns = ktime_get_ns(); snapshot(&r.stopped, false);
  drain_task = kthread_create(drain_fn, NULL, "px1-work-drain");
  if (IS_ERR(drain_task)) { error = PTR_ERR(drain_task); drain_task = NULL; goto out; }
  get_task_struct(drain_task); wake_up_process(drain_task);
  error = await_state(&r.draining, r.mode == 0 ? 2 : 3, 1, true); if (!error) stage = 3;
 } else if (cmd == DRAIN_HELD && stage == 3) {
  snapshot(&r.drain_held, false); stage = 4;
 } else if (cmd == RELEASE_WORK && stage == 4) {
  r.release_ns = ktime_get_ns(); WRITE_ONCE(gate_open, true); wake_up(&work_gate); r.join_begin_ns = ktime_get_ns();
  if (!wait_for_completion_timeout(&drain_done, msecs_to_jiffies(1000))) { error = -ETIMEDOUT; goto out; }
  r.join_result = kthread_stop(drain_task); r.join_end_ns = ktime_get_ns(); snapshot(&r.joined, false);
  r.overlap_errors = atomic_read(&overlap_errors); stage = 5;
 } else if (cmd == OBSERVED && stage == 5) {
  snapshot(&r.observed, false); stage = 6;
 } else if (cmd == FINISH && stage == 6) {
  fput(pipe_reader); pipe_reader = NULL;
  put_task_struct(worker_ref); worker_ref = NULL; put_task_struct(drain_task); drain_task = NULL; stage = 0; cases++;
 } else error = -EINVAL;
out:
 if (copy_to_user((void __user *)arg, &r, sizeof(r))) error = -EFAULT;
 mutex_unlock(&control_lock); return error;
}
static int control_release(struct inode *inode, struct file *file)
{
 mutex_lock(&control_lock); timer_shutdown_sync(&owned_timer); rcu_barrier(); WRITE_ONCE(gate_open, true); wake_up(&work_gate);
 if (drain_task) { kthread_stop(drain_task); put_task_struct(drain_task); drain_task = NULL; }
 cancel_work_sync(&owned_work); if (worker_ref) { put_task_struct(worker_ref); worker_ref = NULL; }
 if (pipe_reader) { fput(pipe_reader); pipe_reader = NULL; }
 stage = 0; mutex_unlock(&control_lock); return 0;
}
static const struct file_operations control_ops = { .owner=THIS_MODULE, .unlocked_ioctl=control_ioctl, .release=control_release };
static struct miscdevice controller = { .minor=MISC_DYNAMIC_MINOR, .name="px1prefixcancel", .fops=&control_ops };
static int __init probe_init(void)
{ INIT_WORK(&owned_work, work_fn); timer_setup(&owned_timer, timer_fn, 0); return misc_register(&controller); }
static void __exit probe_exit(void)
{
 misc_deregister(&controller); timer_shutdown_sync(&owned_timer); rcu_barrier(); cancel_work_sync(&owned_work);
 pr_info("PX1_RESULT cases=%u status=%s\n", cases, cases == 24 ? "pass" : "incomplete");
}
module_init(probe_init); module_exit(probe_exit); MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Pipe prefix consumption survives successor cancellation");
