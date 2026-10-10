// SPDX-License-Identifier: GPL-2.0
/* Native Linux work-item reopening diagnostic. */
#include <linux/module.h>
#include <linux/workqueue.h>
#include <linux/kthread.h>
#include <linux/sched/task.h>
#include <linux/completion.h>
#include <linux/spinlock.h>
#include <linux/ktime.h>

#define REQUESTS 64
struct request { struct list_head link; unsigned int id; u64 value; };
static struct request requests[REQUESTS];
static unsigned int seen[REQUESTS];
static LIST_HEAD(pending);
static DEFINE_SPINLOCK(pending_lock);
static struct workqueue_struct *queue;
static struct work_struct work, blocker;
static DECLARE_COMPLETION(blocker_entered);
static DECLARE_COMPLETION(release_blocker);
static DECLARE_COMPLETION(produce_now);
static DECLARE_COMPLETION(producer_done);
static void (*entry)(void);
static unsigned int old_calls, new_calls, enqueue_true, bad_values;
enum policy { CHECK_THEN_ENABLE, ENABLE_THEN_CHECK, REOPEN_WITH_PRODUCER_LOCK };

static u64 value_for(unsigned int id) { return 0x567800000000ULL + 19ULL * id; }
static void consume(void)
{
 unsigned int i;
 for (i = 0; i < REQUESTS; ++i) {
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
static int produce(void *unused)
{
 unsigned int i;
 wait_for_completion(&produce_now);
 for (i = 0; i < REQUESTS; ++i) {
  unsigned long flags;
  requests[i].id = i;
  requests[i].value = value_for(i);
  spin_lock_irqsave(&pending_lock, flags);
  list_add_tail(&requests[i].link, &pending);
  enqueue_true += queue_work(queue, &work);
  spin_unlock_irqrestore(&pending_lock, flags);
 }
 complete(&producer_done);
 return 0;
}
static bool await(struct completion *done)
{
 return wait_for_completion_timeout(done, msecs_to_jiffies(2000)) != 0;
}
static bool source_empty(void)
{
 unsigned long flags;
 bool empty;
 spin_lock_irqsave(&pending_lock, flags);
 empty = list_empty(&pending);
 spin_unlock_irqrestore(&pending_lock, flags);
 return empty;
}
static int run_case(unsigned int index, enum policy policy, bool arrive_before)
{
 struct task_struct *producer = NULL;
 unsigned long flags;
 u64 begin, reopen_ns = 0, delivery_ns = 0;
 unsigned int i, delivered = 0, missing = 0, duplicates = 0, retained = 0, busy;
 bool empty = true, runtime_queued = false, enabled = false;
 int err = 0;
 memset(seen, 0, sizeof(seen));
 old_calls = new_calls = enqueue_true = bad_values = 0;
 INIT_LIST_HEAD(&pending);
 reinit_completion(&blocker_entered);
 reinit_completion(&release_blocker);
 reinit_completion(&produce_now);
 reinit_completion(&producer_done);
 INIT_WORK(&work, work_entry);
 INIT_WORK(&blocker, hold_queue);
 queue = alloc_ordered_workqueue("px1-reopen", 0);
 if (!queue) return -ENOMEM;
 WRITE_ONCE(entry, old_body);
 disable_work_sync(&work);
 if (!queue_work(queue, &blocker) || !await(&blocker_entered)) {
  err = -ETIMEDOUT; goto out;
 }
 producer = kthread_create(produce, NULL, "px1-reopen-arrival");
 if (IS_ERR(producer)) { err = PTR_ERR(producer); producer = NULL; goto out; }
 get_task_struct(producer);
 wake_up_process(producer);
 WRITE_ONCE(entry, new_body);
 if (policy == REOPEN_WITH_PRODUCER_LOCK) {
  if (arrive_before) {
   complete(&produce_now);
   if (!await(&producer_done)) { err = -ETIMEDOUT; goto out; }
  }
  begin = ktime_get_ns();
  spin_lock_irqsave(&pending_lock, flags);
  enabled = enable_work(&work);
  empty = list_empty(&pending);
  if (!empty) runtime_queued = queue_work(queue, &work);
  spin_unlock_irqrestore(&pending_lock, flags);
  reopen_ns = ktime_get_ns() - begin;
  if (!arrive_before) {
   complete(&produce_now);
   if (!await(&producer_done)) { err = -ETIMEDOUT; goto out; }
  }
 } else {
  if (policy == ENABLE_THEN_CHECK) enabled = enable_work(&work);
  empty = source_empty();
  /* Deterministically place requests after the last empty check. */
  complete(&produce_now);
  if (!await(&producer_done)) { err = -ETIMEDOUT; goto out; }
  begin = ktime_get_ns();
  if (policy == CHECK_THEN_ENABLE) enabled = enable_work(&work);
  if (!empty) runtime_queued = queue_work(queue, &work);
  reopen_ns = ktime_get_ns() - begin;
 }
 if (!enabled) { err = -EINVAL; goto out; }
 kthread_stop_put(producer);
 producer = NULL;
 begin = ktime_get_ns();
 complete(&release_blocker);
 flush_workqueue(queue);
 delivery_ns = ktime_get_ns() - begin;
 busy = work_busy(&work);
 for (i = 0; i < REQUESTS; ++i) {
  delivered += seen[i];
  missing += seen[i] == 0;
  duplicates += seen[i] > 0 ? seen[i] - 1 : 0;
 }
 {
  struct request *request;
  list_for_each_entry(request, &pending, link) ++retained;
 }
 if (old_calls || bad_values || duplicates || busy) err = -EINVAL;
 if (policy == CHECK_THEN_ENABLE) {
  if (!empty || runtime_queued || enqueue_true || new_calls || delivered ||
      missing != REQUESTS || retained != REQUESTS) err = -EINVAL;
 } else {
  if (new_calls != 1 || delivered != REQUESTS || missing || retained ||
      runtime_queued != (policy == REOPEN_WITH_PRODUCER_LOCK && arrive_before) ||
      enqueue_true != (runtime_queued ? 0 : 1)) err = -EINVAL;
 }
 pr_info("PX1_REOPEN index=%u policy=%u arrive_before=%u observed_empty=%u producer_true=%u producer_false=%u runtime_queued=%u old_calls=%u new_calls=%u delivered=%u missing=%u duplicates=%u bad_values=%u retained=%u busy=%u reopen_ns=%llu delivery_ns=%llu error=%d\n",
  index, policy, arrive_before, empty, enqueue_true, REQUESTS - enqueue_true,
  runtime_queued, old_calls, new_calls, delivered, missing, duplicates,
  bad_values, retained, busy, reopen_ns, delivery_ns, err);
out:
 complete_all(&produce_now);
 if (producer) kthread_stop_put(producer);
 complete_all(&release_blocker);
 disable_work_sync(&work);
 flush_work(&blocker);
 WRITE_ONCE(entry, NULL);
 work.func = NULL; blocker.func = NULL;
 destroy_workqueue(queue);
 queue = NULL;
 INIT_LIST_HEAD(&pending);
 return err;
}
static int __init start(void)
{
 unsigned int index, cases = 0;
 int err = 0;
 for (index = 0; index < 13; ++index) {
  enum policy policy = index == 0 ? CHECK_THEN_ENABLE :
                       index <= 4 ? ENABLE_THEN_CHECK : REOPEN_WITH_PRODUCER_LOCK;
  err = run_case(index, policy, index > 4 && (index & 1));
  if (err) break;
  ++cases;
 }
 pr_info("PX1_RESULT cases=%u negative_controls=%u successful_reopens=%u entry_ref=%u work_code_ref=%u blocker_code_ref=%u queue_ref=%u source_pending=%u error=%d\n",
  cases, cases > 0, cases > 0 ? cases - 1 : 0, !!READ_ONCE(entry),
  !!work.func, !!blocker.func, !!queue, !list_empty(&pending), err);
 return err;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("PX1 native work reopening and retained-request race diagnostic");
