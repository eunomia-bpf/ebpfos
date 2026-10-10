// SPDX-License-Identifier: GPL-2.0
/* Native request retention and workqueue scheduling diagnostic. */
#include <linux/module.h>
#include <linux/workqueue.h>
#include <linux/kthread.h>
#include <linux/sched/task.h>
#include <linux/completion.h>
#include <linux/spinlock.h>
#include <linux/slab.h>
#include <linux/ktime.h>

#define PRODUCERS 4
#define PER_PRODUCER 1024
#define PER_PHASE (PRODUCERS * PER_PRODUCER)
#define REQUESTS (2 * PER_PHASE)
struct request { struct list_head link; unsigned int id; u64 value; };
struct producer {
 unsigned int phase, id, queued, stored;
 struct completion done;
 struct task_struct *task;
};
static struct request *requests;
static unsigned int *seen;
static LIST_HEAD(pending);
static DEFINE_SPINLOCK(pending_lock);
static struct workqueue_struct *queue;
static struct work_struct work, blocker;
static DECLARE_COMPLETION(blocker_entered);
static DECLARE_COMPLETION(release_blocker);
static bool keep_requests;
static void (*entry)(void);
static unsigned int old_calls, new_calls, bad_values;

static u64 value_for(unsigned int id) { return 0x123400000000ULL + 17ULL * id; }
static void consume(void)
{
 unsigned int n;
 for (n = 0; n < REQUESTS; ++n) {
  struct request *request;
  unsigned long flags;
  spin_lock_irqsave(&pending_lock, flags);
  if (list_empty(&pending)) {
   spin_unlock_irqrestore(&pending_lock, flags);
   break;
  }
  request = list_first_entry(&pending, struct request, link);
  list_del_init(&request->link);
  spin_unlock_irqrestore(&pending_lock, flags);
  if (request->id >= REQUESTS) { ++bad_values; continue; }
  ++seen[request->id];
  if (request->value != value_for(request->id)) ++bad_values;
 }
}
static noinline void old_body(void) { ++old_calls; consume(); }
static noinline void new_body(void) { ++new_calls; consume(); }
static void work_entry(struct work_struct *unused)
{
 void (*saved)(void) = READ_ONCE(entry);
 saved();
}
static void hold_queue(struct work_struct *unused)
{
 complete(&blocker_entered);
 wait_for_completion(&release_blocker);
}
static int produce(void *arg)
{
 struct producer *producer = arg;
 unsigned int i;
 for (i = 0; i < PER_PRODUCER; ++i) {
  const unsigned int id = producer->phase * PER_PHASE + producer->id * PER_PRODUCER + i;
  struct request *request = &requests[id];
  unsigned long flags;
  bool queued;
  request->id = id;
  request->value = value_for(id);
  spin_lock_irqsave(&pending_lock, flags);
  if (keep_requests) list_add_tail(&request->link, &pending);
  queued = queue_work(queue, &work);
  /* Negative policy mistakes a scheduling result for request storage. */
  if (!keep_requests && queued) list_add_tail(&request->link, &pending);
  spin_unlock_irqrestore(&pending_lock, flags);
  producer->queued += queued;
  producer->stored += keep_requests || queued;
  cond_resched();
 }
 complete(&producer->done);
 return 0;
}
static int run_producers(unsigned int phase, unsigned int *queued, unsigned int *stored)
{
 struct producer producers[PRODUCERS] = { };
 unsigned int i;
 int err = 0;
 for (i = 0; i < PRODUCERS; ++i) {
  struct producer *producer = &producers[i];
  producer->phase = phase;
  producer->id = i;
  init_completion(&producer->done);
  producer->task = kthread_create(produce, producer, "px1-request-%u", i);
  if (IS_ERR(producer->task)) {
   err = PTR_ERR(producer->task);
   producer->task = NULL;
   break;
  }
  get_task_struct(producer->task);
  wake_up_process(producer->task);
 }
 for (i = 0; i < PRODUCERS; ++i) {
  if (!producers[i].task) continue;
  if (!wait_for_completion_timeout(&producers[i].done, msecs_to_jiffies(3000)))
   err = -ETIMEDOUT;
  kthread_stop_put(producers[i].task);
  *queued += producers[i].queued;
  *stored += producers[i].stored;
 }
 return err;
}
static int run_case(unsigned int index, bool retain)
{
 u64 phase_ns[2], begin, disable_ns = 0, resume_ns = 0;
 unsigned int queued[2] = { }, stored[2] = { };
 unsigned int i, delivered = 0, missing = 0, duplicates = 0;
 bool cancelled = false;
 int err = 0;
 keep_requests = retain;
 old_calls = new_calls = bad_values = 0;
 INIT_LIST_HEAD(&pending);
 requests = kcalloc(REQUESTS, sizeof(*requests), GFP_KERNEL);
 seen = kcalloc(REQUESTS, sizeof(*seen), GFP_KERNEL);
 if (!requests || !seen) { err = -ENOMEM; goto free; }
 queue = alloc_ordered_workqueue("px1-requests", 0);
 if (!queue) { err = -ENOMEM; goto free; }
 reinit_completion(&blocker_entered);
 reinit_completion(&release_blocker);
 INIT_WORK(&work, work_entry);
 INIT_WORK(&blocker, hold_queue);
 WRITE_ONCE(entry, old_body);
 if (!queue_work(queue, &blocker) ||
     !wait_for_completion_timeout(&blocker_entered, msecs_to_jiffies(2000)) ||
     !queue_work(queue, &work)) { err = -ETIMEDOUT; goto out; }
 begin = ktime_get_ns();
 err = run_producers(0, &queued[0], &stored[0]);
 phase_ns[0] = ktime_get_ns() - begin;
 if (err) goto out;
 begin = ktime_get_ns();
 cancelled = disable_work_sync(&work);
 disable_ns = ktime_get_ns() - begin;
 if (!cancelled || old_calls || work_busy(&work)) { err = -EINVAL; goto out; }
 begin = ktime_get_ns();
 err = run_producers(1, &queued[1], &stored[1]);
 phase_ns[1] = ktime_get_ns() - begin;
 if (err) goto out;
 /* All producers are joined and the target work item is disabled and idle. */
 begin = ktime_get_ns();
 WRITE_ONCE(entry, new_body);
 if (!enable_work(&work) || !queue_work(queue, &work)) { err = -EINVAL; goto out; }
 complete(&release_blocker);
 flush_workqueue(queue);
 resume_ns = ktime_get_ns() - begin;
 for (i = 0; i < REQUESTS; ++i) {
  delivered += seen[i];
  missing += seen[i] == 0;
  duplicates += seen[i] > 0 ? seen[i] - 1 : 0;
 }
 if (queued[0] || queued[1] || old_calls || new_calls != 1 || bad_values ||
     duplicates || work_busy(&work) || !list_empty(&pending)) err = -EINVAL;
 if (retain) {
  if (stored[0] != PER_PHASE || stored[1] != PER_PHASE || missing || delivered != REQUESTS)
   err = -EINVAL;
 } else if (stored[0] || stored[1] || delivered || missing != REQUESTS) {
  err = -EINVAL;
 }
 pr_info("PX1_REQUEST index=%u retain=%u requests_per_phase=%u pending_true=%u pending_false=%u disabled_true=%u disabled_false=%u pending_stored=%u disabled_stored=%u cancelled_seed=%u old_calls=%u new_calls=%u delivered=%u missing=%u duplicates=%u bad_values=%u pending_phase_ns=%llu disabled_phase_ns=%llu disable_ns=%llu resume_ns=%llu error=%d\n",
  index, retain, PER_PHASE, queued[0], PER_PHASE - queued[0], queued[1],
  PER_PHASE - queued[1], stored[0], stored[1], cancelled, old_calls, new_calls,
  delivered, missing, duplicates, bad_values, phase_ns[0], phase_ns[1],
  disable_ns, resume_ns, err);
out:
 complete_all(&release_blocker);
 disable_work_sync(&work);
 flush_work(&blocker);
 WRITE_ONCE(entry, NULL);
 work.func = NULL;
 blocker.func = NULL;
 destroy_workqueue(queue);
 queue = NULL;
 INIT_LIST_HEAD(&pending);
free:
 kfree(requests); requests = NULL;
 kfree(seen); seen = NULL;
 return err;
}
static int __init start(void)
{
 unsigned int index, cases = 0;
 int err = 0;
 for (index = 0; index < 5; ++index) {
  err = run_case(index, index != 0);
  if (err) break;
  ++cases;
 }
 pr_info("PX1_RESULT cases=%u negative_controls=%u retained_cases=%u entry_ref=%u work_code_ref=%u blocker_code_ref=%u queue_ref=%u request_ref=%u error=%d\n",
  cases, cases > 0, cases > 0 ? cases - 1 : 0, !!READ_ONCE(entry),
  !!work.func, !!blocker.func, !!queue, !!requests, err);
 return err;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("PX1 native coalesced enqueue and retained request diagnostic");
