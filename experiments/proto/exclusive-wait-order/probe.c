// SPDX-License-Identifier: GPL-2.0
/* Native Linux diagnostic: callback replacement and exclusive wait order. */
#include <linux/module.h>
#include <linux/wait.h>
#include <linux/kthread.h>
#include <linux/sched/task.h>
#include <linux/completion.h>
#include <linux/ktime.h>

#define WAITERS 3
#define REPEATS 8
enum policy { UNCHANGED, READD_TAIL, REBIND_LINKED };
struct sleeper {
	wait_queue_entry_t entry;
	struct completion prepared, finished;
	struct task_struct *task;
	atomic_t old_calls, new_calls;
	unsigned int id, resumes, consumed;
};
static struct sleeper sleepers[WAITERS];
static wait_queue_head_t queue;
static atomic_t tokens;

static noinline int old_wake(wait_queue_entry_t *entry, unsigned int mode,
			    int flags, void *key)
{
	struct sleeper *s = container_of(entry, struct sleeper, entry);
	atomic_inc(&s->old_calls);
	return default_wake_function(entry, mode, flags, key);
}
static noinline int new_wake(wait_queue_entry_t *entry, unsigned int mode,
			    int flags, void *key)
{
	struct sleeper *s = container_of(entry, struct sleeper, entry);
	atomic_inc(&s->new_calls);
	return default_wake_function(entry, mode, flags, key);
}
static int consume_one(void *arg)
{
	struct sleeper *s = arg;
	init_waitqueue_func_entry(&s->entry, old_wake);
	INIT_LIST_HEAD(&s->entry.entry);
	s->entry.private = current;
	for (;;) {
		prepare_to_wait_exclusive(&queue, &s->entry, TASK_UNINTERRUPTIBLE);
		if (kthread_should_stop()) break;
		if (atomic_dec_if_positive(&tokens) >= 0) {
			++s->consumed;
			break;
		}
		complete(&s->prepared);
		schedule();
		++s->resumes;
	}
	finish_wait(&queue, &s->entry);
	complete_all(&s->finished);
	return 0;
}
static bool descheduled(struct sleeper *s)
{
	return READ_ONCE(s->task->__state) == TASK_UNINTERRUPTIBLE &&
	       !READ_ONCE(s->task->on_cpu);
}
static int run_case(unsigned int index, enum policy policy)
{
	unsigned int i, n = 0, order[WAITERS] = {99, 99, 99};
	unsigned int old_first = 0, new_first = 0, consumed_first = 0;
	unsigned int winner = policy == READD_TAIL ? 1 : 0;
	unsigned long flags;
	wait_queue_entry_t *entry;
	u64 deadline, begin, update_ns = 0, wake_to_finish_ns = 0;
	int woken = 0, err = 0;
	init_waitqueue_head(&queue);
	atomic_set(&tokens, 0);
	memset(sleepers, 0, sizeof(sleepers));
	/* Sequential enrollment plus observing each task off CPU gives a known
	 * initial order. A completion alone precedes schedule() and is insufficient. */
	for (i = 0; i < WAITERS; ++i) {
		struct sleeper *s = &sleepers[i];
		s->id = i;
		init_completion(&s->prepared);
		init_completion(&s->finished);
		atomic_set(&s->old_calls, 0);
		atomic_set(&s->new_calls, 0);
		s->task = kthread_create(consume_one, s, "px1-exclusive-%u", i);
		if (IS_ERR(s->task)) {
			err = PTR_ERR(s->task); s->task = NULL; goto out;
		}
		get_task_struct(s->task);
		wake_up_process(s->task);
		if (!wait_for_completion_timeout(&s->prepared, msecs_to_jiffies(2000))) {
			err = -ETIMEDOUT; goto out;
		}
		deadline = ktime_get_ns() + 2000000000ULL;
		while (!descheduled(s)) {
			if (ktime_get_ns() >= deadline) { err = -ETIMEDOUT; goto out; }
			cond_resched();
		}
	}
	if (policy != UNCHANGED) {
		begin = ktime_get_ns();
		/* Hold the lock across removal and insertion: no wakeup gap is
		 * needed to expose this separate change in resource ownership. */
		spin_lock_irqsave(&queue.lock, flags);
		sleepers[0].entry.func = new_wake;
		if (policy == READD_TAIL) {
			list_del_init(&sleepers[0].entry.entry);
			__add_wait_queue_entry_tail(&queue, &sleepers[0].entry);
		}
		spin_unlock_irqrestore(&queue.lock, flags);
		update_ns = ktime_get_ns() - begin;
	}
	spin_lock_irqsave(&queue.lock, flags);
	list_for_each_entry(entry, &queue.head, entry) {
		struct sleeper *s = container_of(entry, struct sleeper, entry);
		if (n < WAITERS) order[n] = s->id;
		++n;
		if (!(entry->flags & WQ_FLAG_EXCLUSIVE)) err = -EINVAL;
	}
	spin_unlock_irqrestore(&queue.lock, flags);
	if (n != WAITERS || order[0] != winner ||
	    order[1] != (policy == READD_TAIL ? 2 : 1) ||
	    order[2] != (policy == READD_TAIL ? 0 : 2)) err = -EINVAL;
	if (err) goto out;
	begin = ktime_get_ns();
	atomic_set(&tokens, 1);
	woken = wake_up(&queue);
	if (!wait_for_completion_timeout(&sleepers[winner].finished,
					 msecs_to_jiffies(2000))) {
		err = -ETIMEDOUT; goto out;
	}
	wake_to_finish_ns = ktime_get_ns() - begin;
	for (i = 0; i < WAITERS; ++i) {
		struct sleeper *s = &sleepers[i];
		unsigned int expected = i == winner;
		old_first += atomic_read(&s->old_calls);
		new_first += atomic_read(&s->new_calls);
		consumed_first += READ_ONCE(s->consumed);
		if (READ_ONCE(s->resumes) != expected ||
		    READ_ONCE(s->consumed) != expected ||
		    atomic_read(&s->old_calls) + atomic_read(&s->new_calls) != expected ||
		    (!expected && !descheduled(s))) err = -EINVAL;
	}
	if (woken != 1 || atomic_read(&tokens) || consumed_first != 1 ||
	    new_first != (policy == REBIND_LINKED) ||
	    old_first != (policy != REBIND_LINKED)) err = -EINVAL;
	/* Release exactly the two remaining sleepers and join all three. */
	atomic_set(&tokens, WAITERS - 1);
	wake_up_all(&queue);
	for (i = 0; i < WAITERS; ++i) {
		struct sleeper *s = &sleepers[i];
		if (!wait_for_completion_timeout(&s->finished, msecs_to_jiffies(2000))) {
			err = -ETIMEDOUT; goto out;
		}
		kthread_stop_put(s->task);
		s->task = NULL;
		if (s->consumed != 1 || s->resumes != 1 ||
		    atomic_read(&s->old_calls) + atomic_read(&s->new_calls) != 1) err = -EINVAL;
	}
	if (atomic_read(&tokens) || waitqueue_active(&queue)) err = -EINVAL;
	pr_info("PX1_EXCLUSIVE index=%u policy=%u order0=%u order1=%u order2=%u winner=%u woken=%d old_first=%u new_first=%u consumed_first=%u total_consumed=%u queue_active=%u update_ns=%llu wake_to_finish_ns=%llu error=%d\n",
		index, policy, order[0], order[1], order[2], winner, woken,
		old_first, new_first, consumed_first,
		sleepers[0].consumed + sleepers[1].consumed + sleepers[2].consumed,
		waitqueue_active(&queue), update_ns, wake_to_finish_ns, err);
out:
	atomic_set(&tokens, WAITERS);
	wake_up_all(&queue);
	for (i = 0; i < WAITERS; ++i) {
		if (sleepers[i].task) kthread_stop_put(sleepers[i].task);
		sleepers[i].task = NULL;
		sleepers[i].entry.func = NULL;
		sleepers[i].entry.private = NULL;
	}
	return err;
}
static int __init start(void)
{
	unsigned int index, cases = 0;
	int err = 0;
	if (!IS_ENABLED(CONFIG_SMP)) return -ENODEV;
	for (index = 0; index < REPEATS * 3; ++index) {
		err = run_case(index, index / REPEATS);
		if (err) break;
		++cases;
	}
	pr_info("PX1_RESULT cases=%u expected_cases=%u reordered_cases=%u queue_active=%u error=%d\n",
		cases, REPEATS * 3, cases >= 2 * REPEATS ? REPEATS : 0,
		waitqueue_active(&queue), err);
	return err;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("PX1 native exclusive waiter order under callback replacement");
