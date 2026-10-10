// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: RCU lifetime does not make a parent field constant. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/completion.h>
#include <linux/hrtimer.h>
#include <linux/rcupdate.h>
#include <linux/slab.h>
#include <linux/ktime.h>

#define ROUNDS 32
#define WAIT_NS (2ULL * NSEC_PER_SEC)
struct parent {
 unsigned int generation;
 u64 value;
 struct rcu_head rcu;
 struct completion retired;
 unsigned int callback_inside;
};
struct observation {
 unsigned int first, saved, fresh, same, retired_inside;
 unsigned int hard, irq, state_changed, timeout, cpu;
 u64 saved_value, fresh_value, hold_ns;
};
static struct parent __rcu *parent_field;
static struct parent *old_parent, *new_parent;
static struct task_struct *reader_task, *writer_task;
static struct hrtimer timer;
static DECLARE_COMPLETION(reader_start);
static DECLARE_COMPLETION(writer_start);
static DECLARE_COMPLETION(reader_ready);
static DECLARE_COMPLETION(reader_done);
static DECLARE_COMPLETION(writer_done);
static DECLARE_COMPLETION(timer_done);
static struct observation result;
static unsigned int context, nested, replace, stopping, published, inside;
static unsigned int writer_timeout;
static u64 queued_ns, retired_ns;

static void retire(struct rcu_head *head)
{
 struct parent *p = container_of(head, struct parent, rcu);
 p->callback_inside = READ_ONCE(inside);
 WRITE_ONCE(p->generation, 0);
 retired_ns = ktime_get_ns();
 complete(&p->retired);
}

static void read_parent(void)
{
 struct parent *saved, *fresh;
 unsigned int initial_preempt = preempt_count();
 bool initial_irq = irqs_disabled();
 u64 begin = ktime_get_ns();

 result.hard = in_hardirq() ? 1 : 0;
 result.irq = initial_irq;
 result.cpu = raw_smp_processor_id();
 rcu_read_lock();
 WRITE_ONCE(inside, 1);
 if (nested)
  rcu_read_lock();
 saved = rcu_dereference(parent_field);
 result.first = READ_ONCE(saved->generation);
 if (nested)
  rcu_read_unlock(); /* The outer scope continues to protect saved. */
 complete(&reader_ready);
 while (!smp_load_acquire(&published)) {
  if (ktime_get_ns() - begin > WAIT_NS) {
   result.timeout = 1;
   break;
  }
  cpu_relax();
 }
 fresh = rcu_dereference(parent_field);
 result.saved = READ_ONCE(saved->generation);
 result.fresh = READ_ONCE(fresh->generation);
 result.saved_value = READ_ONCE(saved->value);
 result.fresh_value = READ_ONCE(fresh->value);
 result.same = saved == fresh;
 result.retired_inside = completion_done(&saved->retired);
 result.hold_ns = ktime_get_ns() - begin;
 WRITE_ONCE(inside, 0);
 rcu_read_unlock();
 result.state_changed = initial_irq != irqs_disabled() ||
                        initial_preempt != preempt_count();
}

static enum hrtimer_restart tick(struct hrtimer *unused)
{
 read_parent();
 complete(&timer_done);
 return HRTIMER_NORESTART;
}

static int reader(void *unused)
{
 for (;;) {
  wait_for_completion(&reader_start);
  if (READ_ONCE(stopping))
   return 0;
  if (context) {
   hrtimer_start(&timer, ns_to_ktime(100000), HRTIMER_MODE_REL_PINNED_HARD);
   wait_for_completion(&timer_done);
  } else {
   read_parent();
  }
  complete(&reader_done);
 }
}

static int writer(void *unused)
{
 for (;;) {
  wait_for_completion(&writer_start);
  if (READ_ONCE(stopping))
   return 0;
  if (!wait_for_completion_timeout(&reader_ready, 3 * HZ)) {
   writer_timeout = 1;
  } else if (replace) {
   rcu_assign_pointer(parent_field, new_parent);
   queued_ns = ktime_get_ns();
   call_rcu(&old_parent->rcu, retire);
  }
  smp_store_release(&published, 1);
  complete(&writer_done);
 }
}

static int __init start(void)
{
 unsigned int round, cases = 0, failures = 0;
 int err = 0;
 if (!cpu_online(0) || !cpu_online(1))
  return -ENODEV;
 hrtimer_setup(&timer, tick, CLOCK_MONOTONIC, HRTIMER_MODE_REL_PINNED_HARD);
 reader_task = kthread_create(reader, NULL, "px3-parent-reader");
 if (IS_ERR(reader_task))
  return PTR_ERR(reader_task);
 writer_task = kthread_create(writer, NULL, "px3-parent-writer");
 if (IS_ERR(writer_task)) {
  err = PTR_ERR(writer_task);
  writer_task = NULL;
  goto stop;
 }
 kthread_bind(reader_task, 0);
 kthread_bind(writer_task, 1);
 wake_up_process(reader_task);
 wake_up_process(writer_task);
 for (context = 0; context < 2; ++context)
  for (nested = 0; nested < 2; ++nested)
   for (replace = 0; replace < 2; ++replace)
    for (round = 0; round < ROUNDS; ++round) {
     unsigned int bad;
     old_parent = kzalloc(sizeof(*old_parent), GFP_KERNEL);
     new_parent = kzalloc(sizeof(*new_parent), GFP_KERNEL);
     if (!old_parent || !new_parent) {
      kfree(old_parent);
      kfree(new_parent);
      err = -ENOMEM;
      goto stop;
     }
     old_parent->generation = 1;
     old_parent->value = 0x1111111100000000ULL | round;
     new_parent->generation = 2;
     new_parent->value = 0x2222222200000000ULL | round;
     init_completion(&old_parent->retired);
     memset(&result, 0, sizeof(result));
     published = inside = writer_timeout = 0;
     queued_ns = retired_ns = 0;
     rcu_assign_pointer(parent_field, old_parent);
     complete(&writer_start);
     complete(&reader_start);
     wait_for_completion(&reader_done);
     wait_for_completion(&writer_done);
     rcu_assign_pointer(parent_field, NULL);
     if (!replace) {
      queued_ns = ktime_get_ns();
      call_rcu(&old_parent->rcu, retire);
     }
     wait_for_completion(&old_parent->retired);
     bad = result.first != 1 || result.saved != 1 ||
           result.fresh != (replace ? 2 : 1) || result.same != !replace ||
           result.saved_value != (0x1111111100000000ULL | round) ||
           result.fresh_value != ((replace ? 0x2222222200000000ULL :
                                            0x1111111100000000ULL) | round) ||
           result.hard != context || result.irq != context || result.cpu != 0 ||
           result.retired_inside || old_parent->callback_inside ||
           result.state_changed || result.timeout || writer_timeout;
     pr_info("PX3_PARENT_CASE context=%u nested=%u replace=%u round=%u first=%u saved=%u fresh=%u same=%u saved_value=%llu fresh_value=%llu retired_inside=%u callback_inside=%u hard=%u irq=%u cpu=%u state_changed=%u reader_timeout=%u writer_timeout=%u hold_ns=%llu grace_ns=%llu bad=%u\n",
             context, nested, replace, round, result.first, result.saved,
             result.fresh, result.same, result.saved_value, result.fresh_value,
             result.retired_inside, old_parent->callback_inside, result.hard,
             result.irq, result.cpu, result.state_changed, result.timeout,
             writer_timeout, result.hold_ns, retired_ns - queued_ns, bad);
     ++cases;
     failures += bad;
     kfree(old_parent);
     kfree(new_parent);
    }
stop:
 WRITE_ONCE(stopping, 1);
 complete(&reader_start);
 complete(&writer_start);
 kthread_stop(reader_task);
 if (writer_task)
  kthread_stop(writer_task);
 hrtimer_cancel(&timer);
 rcu_barrier();
 pr_info("PX3_PARENT_RESULT cases=%u replacements=%u hard_timers=%u failures=%u error=%d\n",
         cases, cases / 2, cases / 2, failures, err);
 return err ? err : failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
