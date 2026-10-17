// SPDX-License-Identifier: GPL-2.0
/* Native final fput queues a finite chain of ordinary RCU callbacks. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/pid.h>
#include <linux/sched/task.h>
#include <linux/sched/signal.h>
#include <linux/rcupdate.h>
#include <linux/delay.h>
#include <linux/uaccess.h>
#include <linux/ktime.h>
#define BEGIN 0x8e1
#define ATTACH 0x8e2
#define JOINED 0x8e3
#define GRACE 0x8e4
#define HELD 0x8e5
#define DRAIN 0x8e6
#define FINISH 0x8e7
#define MAX_DEPTH 4
#define MAX_BARRIERS 6
struct snapshot { s64 state, on_cpu, enqueued, started, finished, observed_ns; };
struct event { s64 queued_ns, begin_ns, end_ns, cpu, softirq, in_task, preempt, irq_disabled, payload, payload_ok; };
struct barrier { s64 begin_ns, end_ns, before_enqueued, after_finished; };
struct record {
 s64 index, depth, hold_ms, repeat, tid, opened_tid, opens;
 s64 release_begin_ns, release_end_ns, release_tid, release_mm_null, release_pf_exiting;
 s64 gp_begin_ns, gp_end_ns, dead_polls, barriers, errors;
 struct snapshot joined, dead, after_gp, held, after_barrier, drained;
 struct event events[MAX_DEPTH];
 struct barrier waits[MAX_BARRIERS];
};
struct node { struct rcu_head head; unsigned id; u64 payload; };
static struct node nodes[MAX_DEPTH];
static struct record r;
static struct task_struct *worker;
static unsigned stage, cases;
static atomic_t enqueued = ATOMIC_INIT(0), started = ATOMIC_INIT(0), finished = ATOMIC_INIT(0), errors = ATOMIC_INIT(0);
static DEFINE_MUTEX(control_lock);
static void callback(struct rcu_head *head);
static void queue_node(unsigned id)
{
 nodes[id].id = id; nodes[id].payload = (r.index+1)*256+id;
 WRITE_ONCE(r.events[id].queued_ns, ktime_get_ns());
 call_rcu(&nodes[id].head, callback);
 atomic_inc(&enqueued);
}
static void callback(struct rcu_head *head)
{
 struct node *n = container_of(head, struct node, head);
 struct event *e = &r.events[n->id];
 WRITE_ONCE(e->begin_ns, ktime_get_ns()); WRITE_ONCE(e->cpu, raw_smp_processor_id());
 WRITE_ONCE(e->softirq, in_serving_softirq()); WRITE_ONCE(e->in_task, in_task());
 WRITE_ONCE(e->preempt, preempt_count()); WRITE_ONCE(e->irq_disabled, irqs_disabled());
 WRITE_ONCE(e->payload, n->payload); WRITE_ONCE(e->payload_ok, n->payload == (r.index+1)*256+n->id);
 if (!e->payload_ok) atomic_inc(&errors);
 atomic_inc(&started);
 if (n->id+1 < r.depth) queue_node(n->id+1);
 WRITE_ONCE(e->end_ns, ktime_get_ns()); atomic_inc(&finished);
}
static void snapshot(struct snapshot *s)
{
 s->state = READ_ONCE(worker->__state);
 s->on_cpu = smp_load_acquire(&worker->on_cpu);
 s->enqueued = atomic_read(&enqueued); s->started = atomic_read(&started); s->finished = atomic_read(&finished);
 s->observed_ns = ktime_get_ns();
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
 WRITE_ONCE(r.release_begin_ns, ktime_get_ns()); WRITE_ONCE(r.release_tid, task_pid_nr(current));
 WRITE_ONCE(r.release_mm_null, !current->mm); WRITE_ONCE(r.release_pf_exiting, !!(current->flags & PF_EXITING));
 queue_node(0); WRITE_ONCE(r.release_end_ns, ktime_get_ns()); return 0;
}
static int drain_barrier(void)
{
 struct barrier *b;
 if (r.barriers == MAX_BARRIERS) return -EOVERFLOW;
 b = &r.waits[r.barriers++]; b->before_enqueued = atomic_read(&enqueued);
 b->begin_ns = ktime_get_ns(); rcu_barrier(); b->end_ns = ktime_get_ns();
 b->after_finished = atomic_read(&finished); return 0;
}
static long control_ioctl(struct file *file, unsigned cmd, unsigned long arg)
{
 struct record input;
 int error = 0;
 mutex_lock(&control_lock);
 if (cmd == BEGIN && !stage) {
  if (copy_from_user(&input, (void __user *)arg, sizeof(input))) { error = -EFAULT; goto out; }
  if (input.depth != 1 && input.depth != 2 && input.depth != 4) { error = -EINVAL; goto out; }
  r = input; memset(nodes, 0, sizeof(nodes));
  atomic_set(&enqueued, 0); atomic_set(&started, 0); atomic_set(&finished, 0); atomic_set(&errors, 0); stage = 1;
 } else if (cmd == ATTACH && stage == 1) {
  struct pid *pid;
  if (copy_from_user(&input, (void __user *)arg, sizeof(input))) { error = -EFAULT; goto out; }
  r.tid = input.tid;
  if (r.tid != r.opened_tid || r.opens != 1) { error = -EINVAL; goto out; }
  pid = find_get_pid(r.tid); worker = get_pid_task(pid, PIDTYPE_PID); put_pid(pid);
  if (!worker) { error = -ESRCH; goto out; }
  stage = 2;
 } else if (cmd == JOINED && stage == 2) {
  u64 deadline = ktime_get_ns()+1000000000ULL;
  snapshot(&r.joined);
  for (;;) {
   snapshot(&r.dead); r.dead_polls++;
   if (r.dead.state == TASK_DEAD && !r.dead.on_cpu) break;
   if (ktime_get_ns() >= deadline) { error = -ETIMEDOUT; goto out; }
   usleep_range(20,40);
  }
  stage = 3;
 } else if (cmd == GRACE && stage == 3) {
  r.gp_begin_ns = ktime_get_ns(); synchronize_rcu(); r.gp_end_ns = ktime_get_ns(); snapshot(&r.after_gp); stage = 4;
 } else if (cmd == HELD && stage == 4) {
  snapshot(&r.held); stage = 5;
 } else if (cmd == DRAIN && stage == 5) {
  error = drain_barrier(); if (error) goto out;
  snapshot(&r.after_barrier);
  while (atomic_read(&finished) != r.depth) { error = drain_barrier(); if (error) goto out; }
  /* The last marker precedes its C return: drain once more after it is observed. */
  error = drain_barrier(); if (error) goto out;
  snapshot(&r.drained); r.errors = atomic_read(&errors); stage = 6;
 } else if (cmd == FINISH && stage == 6) {
  put_task_struct(worker); worker = NULL; stage = 0; cases++;
 } else error = -EINVAL;
out:
 if (copy_to_user((void __user *)arg, &r, sizeof(r))) error = -EFAULT;
 mutex_unlock(&control_lock); return error;
}
static int control_release(struct inode *inode, struct file *file)
{
 unsigned i;
 mutex_lock(&control_lock);
 if (worker) {
  /* The successful client closes only after FINISH; retain task on error until exit. */
  while (READ_ONCE(worker->__state) != TASK_DEAD || smp_load_acquire(&worker->on_cpu)) usleep_range(50,100);
  put_task_struct(worker); worker = NULL;
 }
 for (i=0; i<MAX_DEPTH+1; i++) rcu_barrier();
 stage = 0; mutex_unlock(&control_lock); return 0;
}
static const struct file_operations control_ops = { .owner=THIS_MODULE, .unlocked_ioctl=control_ioctl, .release=control_release };
static const struct file_operations exit_ops = { .owner=THIS_MODULE, .open=exit_open, .release=exit_release };
static struct miscdevice controller = { .minor=MISC_DYNAMIC_MINOR, .name="px1rcuexit", .fops=&control_ops };
static struct miscdevice exitfile = { .minor=MISC_DYNAMIC_MINOR, .name="px1rcufile", .fops=&exit_ops };
static int __init probe_init(void)
{
 int error = misc_register(&controller);
 if (error) return error;
 error = misc_register(&exitfile); if (error) misc_deregister(&controller); return error;
}
static void __exit probe_exit(void)
{
 rcu_barrier(); misc_deregister(&exitfile); misc_deregister(&controller);
 pr_info("PX1_RESULT cases=%u status=%s\n", cases, cases == 36 ? "pass" : "incomplete");
}
module_init(probe_init); module_exit(probe_exit); MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Native exit queues RCU descendants: task death, grace and callback barriers");
