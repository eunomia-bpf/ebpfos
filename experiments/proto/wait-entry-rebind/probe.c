// SPDX-License-Identifier: GPL-2.0
/* Native Linux wait-queue callback replacement diagnostic. */
#include <linux/module.h>
#include <linux/wait.h>
#include <linux/kthread.h>
#include <linux/sched/task.h>
#include <linux/completion.h>
#include <linux/ktime.h>

static wait_queue_head_t queue;
static wait_queue_entry_t waiter;
static DECLARE_COMPLETION(prepared);
static DECLARE_COMPLETION(finished);
static bool ready;
static atomic_t old_calls, new_calls;
static unsigned int resumes;
enum policy { DETACH_WITHOUT_RECHECK, DETACH_AND_RECHECK, REBIND_LINKED };

static noinline int old_wake(wait_queue_entry_t *entry, unsigned int mode,
                            int flags, void *key)
{
 atomic_inc(&old_calls);
 return default_wake_function(entry, mode, flags, key);
}
static noinline int new_wake(wait_queue_entry_t *entry, unsigned int mode,
                            int flags, void *key)
{
 atomic_inc(&new_calls);
 return default_wake_function(entry, mode, flags, key);
}
static int sleep_until_ready(void *unused)
{
 init_waitqueue_func_entry(&waiter, old_wake);
 INIT_LIST_HEAD(&waiter.entry);
 waiter.private = current;
 for (;;) {
  prepare_to_wait(&queue, &waiter, TASK_UNINTERRUPTIBLE);
  if (smp_load_acquire(&ready) || kthread_should_stop()) break;
  complete(&prepared);
  schedule();
  ++resumes;
 }
 finish_wait(&queue, &waiter);
 complete(&finished);
 return 0;
}
static int run_case(unsigned int index, enum policy policy)
{
 struct task_struct *sleeper;
 unsigned long flags;
 u64 begin, deadline, rebind_ns = 0, wake_ns, observation_ns = 0;
 bool stalled = false, repaired = false;
 unsigned int old_at_observation, new_at_observation;
 int err = 0;
 init_waitqueue_head(&queue);
 reinit_completion(&prepared);
 reinit_completion(&finished);
 WRITE_ONCE(ready, false);
 atomic_set(&old_calls, 0); atomic_set(&new_calls, 0);
 resumes = 0;
 sleeper = kthread_create(sleep_until_ready, NULL, "px1-wait-entry");
 if (IS_ERR(sleeper)) return PTR_ERR(sleeper);
 get_task_struct(sleeper);
 wake_up_process(sleeper);
 if (!wait_for_completion_timeout(&prepared, msecs_to_jiffies(2000))) {
  err = -ETIMEDOUT; goto out;
 }
 /* This SMP diagnostic observes the task actually descheduled in its wait,
  * rather than assuming completion means schedule() has already run. */
 deadline = ktime_get_ns() + 2000000000ULL;
 while (READ_ONCE(sleeper->__state) != TASK_UNINTERRUPTIBLE ||
        READ_ONCE(sleeper->on_cpu)) {
  if (ktime_get_ns() >= deadline) { err = -ETIMEDOUT; goto out; }
  cond_resched();
 }
 if (policy == REBIND_LINKED) {
  begin = ktime_get_ns();
  spin_lock_irqsave(&queue.lock, flags);
  waiter.func = new_wake;
  spin_unlock_irqrestore(&queue.lock, flags);
  rebind_ns = ktime_get_ns() - begin;
  begin = ktime_get_ns();
  smp_store_release(&ready, true);
  wake_up_all(&queue);
 } else {
  /* list_del_init preserves the lifecycle expected by finish_wait if the
   * task is woken during this gap. Membership is tested on the queue. */
  spin_lock_irqsave(&queue.lock, flags);
  list_del_init(&waiter.entry);
  spin_unlock_irqrestore(&queue.lock, flags);
  begin = ktime_get_ns();
  smp_store_release(&ready, true);
  wake_up_all(&queue); /* Controlled notification while no entry is linked. */
  spin_lock_irqsave(&queue.lock, flags);
  waiter.func = new_wake;
  spin_unlock_irqrestore(&queue.lock, flags);
  add_wait_queue(&queue, &waiter);
  if (policy == DETACH_AND_RECHECK && smp_load_acquire(&ready)) wake_up_all(&queue);
 }
 wake_ns = begin;
 if (policy == DETACH_WITHOUT_RECHECK) {
  const u64 observation_begin = ktime_get_ns();
  bool done = wait_for_completion_timeout(&finished, msecs_to_jiffies(20)) != 0;
  observation_ns = ktime_get_ns() - observation_begin;
  stalled = !done && smp_load_acquire(&ready) &&
            READ_ONCE(sleeper->__state) == TASK_UNINTERRUPTIBLE &&
            !READ_ONCE(sleeper->on_cpu) && waitqueue_active(&queue);
  old_at_observation = atomic_read(&old_calls);
  new_at_observation = atomic_read(&new_calls);
  if (!stalled || old_at_observation || new_at_observation || resumes) err = -EINVAL;
  /* Explicitly repair the negative case; distinguish this from its result. */
  wake_up_all(&queue);
  repaired = true;
 } else {
  old_at_observation = atomic_read(&old_calls);
  new_at_observation = atomic_read(&new_calls);
 }
 if (!wait_for_completion_timeout(&finished, msecs_to_jiffies(2000))) {
  err = -ETIMEDOUT; goto out;
 }
 wake_ns = ktime_get_ns() - wake_ns;
 kthread_stop_put(sleeper);
 sleeper = NULL;
 if (atomic_read(&old_calls) || atomic_read(&new_calls) != 1 || resumes != 1 ||
     waitqueue_active(&queue)) err = -EINVAL;
 pr_info("PX1_WAIT index=%u policy=%u ready=%u stalled=%u repaired=%u old_at_observation=%u new_at_observation=%u old_calls=%d new_calls=%d resumes=%u queue_active=%u rebind_ns=%llu wake_to_join_ns=%llu observation_ns=%llu error=%d\n",
  index, policy, smp_load_acquire(&ready), stalled, repaired, old_at_observation,
  new_at_observation, atomic_read(&old_calls), atomic_read(&new_calls), resumes,
  waitqueue_active(&queue), rebind_ns, wake_ns, observation_ns, err);
out:
 if (sleeper) {
  smp_store_release(&ready, true);
  wake_up_all(&queue);
  kthread_stop_put(sleeper);
 }
 /* The task has finished its queue lifecycle before releasing these fields. */
 waiter.func = NULL;
 waiter.private = NULL;
 return err;
}
static int __init start(void)
{
 unsigned int index, cases = 0;
 int err = 0;
 if (!IS_ENABLED(CONFIG_SMP)) return -ENODEV;
 for (index = 0; index < 17; ++index) {
  err = run_case(index, index == 0 ? DETACH_WITHOUT_RECHECK :
                       index <= 8 ? DETACH_AND_RECHECK : REBIND_LINKED);
  if (err) break;
  ++cases;
 }
 pr_info("PX1_RESULT cases=%u expected_stall=%u successful_rebinds=%u queue_active=%u callback_ref=%u task_ref=%u error=%d\n",
  cases, cases > 0, cases > 0 ? cases - 1 : 0, waitqueue_active(&queue),
  !!waiter.func, !!waiter.private, err);
 return err;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("PX1 native sleeping waiter and callback rebinding diagnostic");
