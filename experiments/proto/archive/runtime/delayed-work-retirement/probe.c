// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic only. Queue and state remain live through final cancel. */
#include <linux/module.h>
#include <linux/workqueue.h>
#include <linux/completion.h>
#include <linux/ktime.h>

struct sample {
 struct delayed_work delayed;
 struct workqueue_struct *queue;
 struct completion done;
 atomic_t entries, active;
 unsigned int tag, seen_tag;
 unsigned long callback_jiffies;
 u64 callback_ns;
};
static struct sample s;

static void old_body(struct work_struct *work)
{
 atomic_inc(&s.active);
 atomic_inc(&s.entries);
 s.callback_ns = ktime_get_ns();
 s.callback_jiffies = jiffies;
 s.seen_tag = READ_ONCE(s.tag);
 atomic_dec(&s.active);
 complete(&s.done);
}

static int run_case(unsigned int index, unsigned int policy)
{
 unsigned long delay = msecs_to_jiffies(500), expiry, before_jiffies, after_jiffies;
 unsigned int pending_before, timer_before, pending_after, timer_after;
 unsigned int entries_after, active_after, observed, final_entries, final_pending;
 unsigned int final_timer, final_active;
 u64 queued_ns, start, api_ns, observe_ns, destroy_ns, callback_delay_ns;
 long callback_vs_expiry_ticks;
 int api_rc = -1, cleanup_rc, error = 0;
 memset(&s, 0, sizeof(s));
 init_completion(&s.done);
 atomic_set(&s.entries, 0);
 atomic_set(&s.active, 0);
 s.tag = 0x67890000 + index;
 INIT_DELAYED_WORK(&s.delayed, old_body);
 s.queue = alloc_ordered_workqueue("px1-delayed-retire", 0);
 if (!s.queue) return -ENOMEM;
 queued_ns = ktime_get_ns();
 if (!queue_delayed_work(s.queue, &s.delayed, delay)) {
  error = -EINVAL;
  goto cleanup;
 }
 expiry = s.delayed.timer.expires;
 pending_before = delayed_work_pending(&s.delayed);
 timer_before = timer_pending(&s.delayed.timer);
 before_jiffies = jiffies;
 if (!pending_before || !timer_before || atomic_read(&s.entries)) {
  error = -EAGAIN;
  goto cleanup;
 }
 start = ktime_get_ns();
 switch (policy) {
 case 0: flush_workqueue(s.queue); break;
 case 1: api_rc = flush_work(&s.delayed.work); break;
 case 2: api_rc = cancel_delayed_work_sync(&s.delayed); break;
 case 3: api_rc = flush_delayed_work(&s.delayed); break;
 }
 api_ns = ktime_get_ns() - start;
 after_jiffies = jiffies;
 pending_after = delayed_work_pending(&s.delayed);
 timer_after = timer_pending(&s.delayed.timer);
 entries_after = atomic_read(&s.entries);
 active_after = atomic_read(&s.active);
 start = ktime_get_ns();
 observed = !!wait_for_completion_timeout(&s.done, msecs_to_jiffies(650));
 observe_ns = ktime_get_ns() - start;
cleanup:
 /* Required before queue destruction, including in the flush-only controls. */
 cleanup_rc = cancel_delayed_work_sync(&s.delayed);
 final_entries = atomic_read(&s.entries);
 final_pending = delayed_work_pending(&s.delayed);
 final_timer = timer_pending(&s.delayed.timer);
 final_active = atomic_read(&s.active);
 start = ktime_get_ns();
 destroy_workqueue(s.queue);
 destroy_ns = ktime_get_ns() - start;
 if (error) return error;
 callback_delay_ns = observed ? s.callback_ns - queued_ns : 0;
 callback_vs_expiry_ticks = observed ? (long)(s.callback_jiffies - expiry) : 0;
 if (pending_after != (policy < 2) || timer_after != (policy < 2) ||
     entries_after != (policy == 3) || active_after || observed != (policy != 2) ||
     final_entries != observed || final_pending || final_timer || final_active ||
     (observed && s.seen_tag != s.tag) || cleanup_rc ||
     (policy == 1 && api_rc) || (policy == 2 && api_rc != 1)) return -EINVAL;
 pr_info("PX1_ROW index=%u policy=%u tag=%u delay_jiffies=%lu expiry_jiffies=%lu before_jiffies=%lu after_jiffies=%lu pending_before=%u timer_before=%u api_rc=%d api_ns=%llu pending_after=%u timer_after=%u entries_after=%u active_after=%u observed=%u seen_tag=%u callback_delay_ns=%llu callback_vs_expiry_ticks=%ld observe_ns=%llu cleanup_rc=%d final_entries=%u final_pending=%u final_timer=%u final_active=%u destroy_ns=%llu\n",
  index, policy, s.tag, delay, expiry, before_jiffies, after_jiffies,
  pending_before, timer_before, api_rc, api_ns, pending_after, timer_after,
  entries_after, active_after, observed, s.seen_tag, callback_delay_ns,
  callback_vs_expiry_ticks, observe_ns, cleanup_rc, final_entries,
  final_pending, final_timer, final_active, destroy_ns);
 return 0;
}

static int __init probe_init(void)
{
 unsigned int policy, repeat, index = 0;
 int error;
 for (policy = 0; policy < 4; policy++) {
  for (repeat = 0; repeat < 6; repeat++, index++) {
   error = run_case(index, policy);
   if (error) {
    pr_err("PX1_FAIL index=%u policy=%u error=%d\n", index, policy, error);
    return error;
   }
  }
 }
 pr_info("PX1_RESULT cases=%u status=pass\n", index);
 return 0;
}
static void __exit probe_exit(void) {}
module_init(probe_init);
module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Native delayed-work retirement diagnostic");
