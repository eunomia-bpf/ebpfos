// SPDX-License-Identifier: GPL-2.0
/* Native kernel diagnostic only; no compiler/product changes. */
#include <linux/module.h>
#include <linux/timer.h>
#include <linux/kthread.h>
#include <linux/sched/task.h>
#include <linux/completion.h>
#include <linux/ktime.h>
#include <linux/cpumask.h>

struct sample {
 struct timer_list timer;
 struct completion entered, release_request, first_done, future_done;
 atomic_t entries, active;
 bool released, api_returned, timed_out;
 unsigned int tag, before_tag, after_tag, future_tag, callback_cpu;
 unsigned int fn_at_release, callback_pending, returned_at_release;
 int callback_rearm_rc;
 u64 hold_ns, finish_ns;
};
static struct sample s;

static void timer_entry(struct timer_list *timer)
{
 unsigned int ordinal = atomic_inc_return(&s.entries);
 unsigned int saved_tag = READ_ONCE(s.tag);
 u64 start, deadline;
 atomic_inc(&s.active);
 if (ordinal == 1) {
  s.before_tag = saved_tag;
  s.callback_cpu = raw_smp_processor_id();
  start = ktime_get_ns();
  deadline = start + 300000000ULL;
  complete(&s.entered);
  /* A timer softirq cannot sleep. Another CPU releases this bounded hold. */
  while (!READ_ONCE(s.released)) {
   if (ktime_get_ns() >= deadline) {
    WRITE_ONCE(s.timed_out, true);
    break;
   }
   cpu_relax();
  }
  s.hold_ns = ktime_get_ns() - start;
  s.fn_at_release = !!READ_ONCE(timer->function);
  s.callback_rearm_rc = mod_timer(timer, jiffies + msecs_to_jiffies(200));
  /* A concurrent sync deletion can remove this arm before this read. */
  s.callback_pending = timer_pending(timer);
  s.after_tag = READ_ONCE(s.tag);
  atomic_dec(&s.active);
  s.finish_ns = ktime_get_ns();
  complete(&s.first_done);
 } else {
  s.future_tag = saved_tag;
  atomic_dec(&s.active);
  complete(&s.future_done);
 }
}

static int releaser(void *unused)
{
 u64 deadline;
 wait_for_completion(&s.release_request);
 deadline = ktime_get_ns() + 10000000ULL;
 while (ktime_get_ns() < deadline) {
  cpu_relax();
  cond_resched();
 }
 s.returned_at_release = READ_ONCE(s.api_returned);
 WRITE_ONCE(s.released, true);
 return 0;
}

static int run_case(unsigned int index, unsigned int policy)
{
 struct task_struct *task;
 u64 start, api_end, api_ns, producer_ns, observe_ns;
 unsigned int active_after, pending_after, fn_after, before_late;
 unsigned int pending_late, fn_late, future, final_entries;
 int api_rc, late_rc, error = 0;
 bool sync = policy & 1, shutdown = policy >= 2;
 memset(&s, 0, sizeof(s));
 init_completion(&s.entered);
 init_completion(&s.release_request);
 init_completion(&s.first_done);
 init_completion(&s.future_done);
 atomic_set(&s.entries, 0);
 atomic_set(&s.active, 0);
 s.tag = 0x12340000 + index;
 timer_setup(&s.timer, timer_entry, 0);
 task = kthread_create(releaser, NULL, "px1-timer-release");
 if (IS_ERR(task)) return PTR_ERR(task);
 /* Keep a reference even if the short-lived task exits before stop. */
 get_task_struct(task);
 kthread_bind(task, 2);
 wake_up_process(task);
 s.timer.expires = jiffies + 1;
 add_timer_on(&s.timer, 0);
 if (!wait_for_completion_timeout(&s.entered, msecs_to_jiffies(1000))) {
  error = -ETIMEDOUT;
  goto cleanup;
 }
 if (sync) complete(&s.release_request);
 start = ktime_get_ns();
 if (shutdown)
  api_rc = sync ? timer_shutdown_sync(&s.timer) : timer_shutdown(&s.timer);
 else
  api_rc = sync ? timer_delete_sync(&s.timer) : timer_delete(&s.timer);
 api_end = ktime_get_ns();
 api_ns = api_end - start;
 WRITE_ONCE(s.api_returned, true);
 active_after = atomic_read(&s.active);
 pending_after = timer_pending(&s.timer);
 fn_after = !!READ_ONCE(s.timer.function);
 if (!sync) complete(&s.release_request);
 if (!wait_for_completion_timeout(&s.first_done, msecs_to_jiffies(1000))) {
  error = -ETIMEDOUT;
  goto cleanup;
 }
 before_late = atomic_read(&s.active);
 /* A later producer runs after the removal API and first body completed. */
 start = ktime_get_ns();
 late_rc = mod_timer(&s.timer, jiffies + msecs_to_jiffies(200));
 producer_ns = ktime_get_ns() - start;
 pending_late = timer_pending(&s.timer);
 fn_late = !!READ_ONCE(s.timer.function);
 start = ktime_get_ns();
 future = !!wait_for_completion_timeout(&s.future_done, msecs_to_jiffies(250));
 observe_ns = ktime_get_ns() - start;
cleanup:
 WRITE_ONCE(s.released, true);
 complete_all(&s.release_request);
 timer_shutdown_sync(&s.timer);
 kthread_stop_put(task);
 if (error) return error;
 final_entries = atomic_read(&s.entries);
 if (s.timed_out || s.callback_cpu != 0 || s.before_tag != s.tag ||
     s.after_tag != s.tag || (future && s.future_tag != s.tag) ||
     before_late || atomic_read(&s.active) || timer_pending(&s.timer) ||
     READ_ONCE(s.timer.function) || active_after != !sync || pending_after ||
     fn_after != !shutdown || fn_late != !shutdown ||
     s.returned_at_release != !sync || final_entries != 1 + future)
  error = -EINVAL;
 pr_info("PX1_SHUTDOWN index=%u policy=%u api_rc=%d callback_cpu=%u active_after_api=%u pending_after_api=%u function_after_api=%u api_returned_at_release=%u callback_function_at_release=%u callback_rearm_rc=%d callback_pending_after_rearm=%u active_before_late_arm=%u late_rearm_rc=%d pending_after_late_arm=%u function_after_late_arm=%u future_callbacks=%u first_before_tag=%u first_after_tag=%u future_tag=%u callback_hold_ns=%llu api_ns=%llu callback_finish_after_api_ns=%lld producer_arm_ns=%llu observation_ns=%llu final_entries=%u final_active=%d final_pending=%u final_function=%u error=%d\n",
  index, policy, api_rc, s.callback_cpu, active_after, pending_after, fn_after,
  s.returned_at_release, s.fn_at_release, s.callback_rearm_rc, s.callback_pending,
  before_late, late_rc, pending_late, fn_late, future, s.before_tag, s.after_tag,
  s.future_tag, s.hold_ns, api_ns, (s64)s.finish_ns - (s64)api_end,
  producer_ns, observe_ns, final_entries, atomic_read(&s.active),
  timer_pending(&s.timer), !!READ_ONCE(s.timer.function), error);
 return error;
}

static int __init start(void)
{
 cpumask_t original;
 unsigned int index, cases = 0;
 int error;
 if (num_online_cpus() < 3 || !cpu_online(0) || !cpu_online(1) || !cpu_online(2))
  return -ENODEV;
 cpumask_copy(&original, current->cpus_ptr);
 error = set_cpus_allowed_ptr(current, cpumask_of(1));
 if (error) return error;
 for (index = 0; index < 24; ++index) {
  error = run_case(index, index / 6);
  if (error) break;
  ++cases;
 }
 if (set_cpus_allowed_ptr(current, &original) && !error) error = -EINVAL;
 pr_info("PX1_RESULT cases=%u expected_cases=24 final_active=%d final_pending=%u final_function=%u error=%d\n",
  cases, atomic_read(&s.active), timer_pending(&s.timer), !!READ_ONCE(s.timer.function), error);
 return error;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("PX1 native timer shutdown and rearm diagnostic");
