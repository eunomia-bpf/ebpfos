// SPDX-License-Identifier: GPL-2.0
/* Native timer/RCU diagnostic, outside the compiler and product path. */
#include <linux/module.h>
#include <linux/timer.h>
#include <linux/kthread.h>
#include <linux/sched/task.h>
#include <linux/completion.h>
#include <linux/rcupdate.h>
#include <linux/ktime.h>
#include <linux/delay.h>
#include <linux/cpumask.h>

struct operations {
 unsigned int (*begin)(void);
 unsigned int (*finish)(void);
};
static noinline unsigned int old_begin(void) { return 1; }
static noinline unsigned int old_finish(void) { return 1; }
static noinline unsigned int new_begin(void) { return 2; }
static noinline unsigned int new_finish(void) { return 2; }
static const struct operations old_ops = { old_begin, old_finish };
static const struct operations new_ops = { new_begin, new_finish };
static const struct operations __rcu *binding;
static struct timer_list timer;
static DECLARE_COMPLETION(entered);
static DECLARE_COMPLETION(published);
static DECLARE_COMPLETION(done);
static bool released, hold_next, reload_midway;
static struct {
 unsigned int first, last, cpu;
 bool timeout;
 u64 elapsed_ns;
} observed;
static atomic_t callbacks_active;

static void timer_entry(struct timer_list *unused)
{
 const struct operations *saved, *last;
 const bool hold = READ_ONCE(hold_next);
 const u64 start = ktime_get_ns(), deadline = start + 250000000ULL;
 atomic_inc(&callbacks_active);
 WRITE_ONCE(hold_next, false);
 rcu_read_lock();
 saved = rcu_dereference(binding);
 observed.first = saved->begin();
 observed.cpu = raw_smp_processor_id();
 observed.timeout = false;
 if (hold) {
  complete(&entered);
  /* Timer softirq cannot sleep: another CPU releases this bounded hold. */
  while (!READ_ONCE(released)) {
   if (ktime_get_ns() >= deadline) { observed.timeout = true; break; }
   cpu_relax();
  }
 }
 last = READ_ONCE(reload_midway) ? rcu_dereference(binding) : saved;
 observed.last = last->finish();
 observed.elapsed_ns = ktime_get_ns() - start;
 rcu_read_unlock();
 atomic_dec(&callbacks_active);
 complete(&done);
}
static int release_after_publish(void *unused)
{
 u64 deadline;
 wait_for_completion(&published);
 /* A sleeping releaser needs another timer to expire while this timer is held. */
 deadline = ktime_get_ns() + 10000000ULL;
 while (ktime_get_ns() < deadline) {
  cpu_relax();
  cond_resched();
 }
 WRITE_ONCE(released, true);
 return 0;
}
static void arm_timer(void)
{
 timer.expires = jiffies + 1;
 add_timer_on(&timer, 0);
}
static int run_case(unsigned int index, bool reload)
{
 struct task_struct *releaser;
 u64 request, rebound, retired, held_ns;
 unsigned int first, last, active, future_first, future_last, cpu;
 int err = 0;
 reinit_completion(&entered);
 reinit_completion(&published);
 reinit_completion(&done);
 WRITE_ONCE(released, false);
 WRITE_ONCE(hold_next, true);
 WRITE_ONCE(reload_midway, reload);
 RCU_INIT_POINTER(binding, &old_ops);
 releaser = kthread_create(release_after_publish, NULL, "px1-timer-release");
 if (IS_ERR(releaser)) return PTR_ERR(releaser);
 /* This short-lived task may exit before the grace-period wait finishes. */
 get_task_struct(releaser);
 kthread_bind(releaser, 2);
 wake_up_process(releaser);
 arm_timer();
 if (!wait_for_completion_timeout(&entered, msecs_to_jiffies(1000))) {
  err = -ETIMEDOUT;
  goto stop;
 }
 request = ktime_get_ns();
 rcu_assign_pointer(binding, &new_ops);
 rebound = ktime_get_ns();
 complete(&published);
 synchronize_rcu();
 retired = ktime_get_ns();
 active = atomic_read(&callbacks_active);
 if (!wait_for_completion_timeout(&done, msecs_to_jiffies(1000))) {
  err = -ETIMEDOUT;
  goto stop;
 }
 timer_delete_sync(&timer);
 first = observed.first; last = observed.last; cpu = observed.cpu;
 held_ns = observed.elapsed_ns;
 if (observed.timeout || first != 1 || last != (reload ? 2 : 1) || active)
  err = -EINVAL;
 /* The registration stays live; its next firing must use the new bundle. */
 reinit_completion(&done);
 WRITE_ONCE(reload_midway, false);
 arm_timer();
 if (!wait_for_completion_timeout(&done, msecs_to_jiffies(1000))) {
  err = -ETIMEDOUT;
  goto stop;
 }
 timer_delete_sync(&timer);
 future_first = observed.first; future_last = observed.last;
 if (observed.timeout || future_first != 2 || future_last != 2) err = -EINVAL;
 pr_info("PX1_REBIND index=%u reload=%u old_first=%u old_last=%u future_first=%u future_last=%u timer_cpu=%u publish_ns=%llu grace_ns=%llu held_ns=%llu active_after_grace=%u error=%d\n",
  index, reload, first, last, future_first, future_last, cpu, rebound-request,
  retired-rebound, held_ns, active, err);
stop:
 WRITE_ONCE(released, true);
 complete_all(&published);
 timer_delete_sync(&timer);
 kthread_stop_put(releaser);
 return err;
}
static int __init start(void)
{
 cpumask_t original;
 unsigned int i, cases = 0;
 int err;
 if (num_online_cpus() < 3 || !cpu_online(0) || !cpu_online(1) || !cpu_online(2))
  return -ENODEV;
 cpumask_copy(&original, current->cpus_ptr);
 err = set_cpus_allowed_ptr(current, cpumask_of(1));
 if (err) return err;
 timer_setup(&timer, timer_entry, 0);
 /* A deliberate mixed-version control followed by eight snapshot cases. */
 for (i = 0; i < 9; ++i) {
  err = run_case(i, i == 0);
  if (err) break;
  ++cases;
 }
 timer_shutdown_sync(&timer);
 RCU_INIT_POINTER(binding, NULL);
 pr_info("PX1_RESULT cases=%u expected_mixed_control=%u snapshot_cases=%u active=%d timer_pending=%u timer_code_ref=%u binding_code_ref=%u error=%d\n",
  cases, cases > 0, cases > 0 ? cases-1 : 0, atomic_read(&callbacks_active),
  timer_pending(&timer), !!timer.function, !!rcu_access_pointer(binding), err);
 if (set_cpus_allowed_ptr(current, &original) && !err) err = -EINVAL;
 return err;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("PX1 native in-flight timer callback rebinding diagnostic");
