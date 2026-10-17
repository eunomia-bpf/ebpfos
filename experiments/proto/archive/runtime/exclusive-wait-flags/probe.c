// SPDX-License-Identifier: GPL-2.0
/* Native Linux diagnostic: rebuilt wait entries and exclusive wake budgets. */
#include <linux/module.h>
#include <linux/wait.h>
#include <linux/kthread.h>
#include <linux/sched/task.h>
#include <linux/completion.h>
#include <linux/ktime.h>

#define WAITERS 3
#define REPEATS 8
enum policy { UNCHANGED, DEFAULT_FLAGS, PRESERVE_FLAGS };
struct sleeper;
struct registration {
	wait_queue_entry_t wait;
	struct sleeper *owner;
};
struct sleeper {
	struct registration old, replacement, *active;
	struct completion prepared, finished;
	struct task_struct *task;
	atomic_t old_calls, new_calls, successes;
	unsigned int id, resumes;
};
static struct sleeper sleepers[WAITERS];
static wait_queue_head_t queue;
static bool ready;

static int wake_counted(wait_queue_entry_t *entry, unsigned int mode,
			int flags, void *key, bool is_new)
{
	struct registration *r = container_of(entry, struct registration, wait);
	struct sleeper *s = r->owner;
	int ret;
	atomic_inc(is_new ? &s->new_calls : &s->old_calls);
	ret = default_wake_function(entry, mode, flags, key);
	if (ret) atomic_inc(&s->successes);
	return ret;
}
static noinline int old_wake(wait_queue_entry_t *entry, unsigned int mode,
			    int flags, void *key)
{
	return wake_counted(entry, mode, flags, key, false);
}
static noinline int new_wake(wait_queue_entry_t *entry, unsigned int mode,
			    int flags, void *key)
{
	return wake_counted(entry, mode, flags, key, true);
}
static void init_registration(struct registration *r, struct sleeper *s,
			      wait_queue_func_t func)
{
	r->owner = s;
	init_waitqueue_func_entry(&r->wait, func);
	INIT_LIST_HEAD(&r->wait.entry);
	r->wait.private = s->task;
}
static int sleep_until_ready(void *arg)
{
	struct sleeper *s = arg;
	struct registration *r;
	for (;;) {
		r = smp_load_acquire(&s->active);
		prepare_to_wait_exclusive(&queue, &r->wait, TASK_UNINTERRUPTIBLE);
		if (smp_load_acquire(&ready) || kthread_should_stop()) break;
		complete(&s->prepared);
		schedule();
		++s->resumes;
	}
	/* Replacement transfers queue membership, not this task's frame. */
	r = smp_load_acquire(&s->active);
	finish_wait(&queue, &r->wait);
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
	unsigned int first_count = policy == DEFAULT_FLAGS ? 2 : 1;
	unsigned int old_first = 0, new_first = 0, success_first = 0, finished_first = 0;
	unsigned int entry_flags, old_detached, total_resumes = 0;
	unsigned long irq_flags;
	wait_queue_entry_t *entry;
	u64 deadline, begin, update_ns = 0, wake_to_finish_ns = 0;
	int budget_used = 0, err = 0;
	init_waitqueue_head(&queue);
	WRITE_ONCE(ready, false);
	memset(sleepers, 0, sizeof(sleepers));
	for (i = 0; i < WAITERS; ++i) {
		struct sleeper *s = &sleepers[i];
		s->id = i;
		init_completion(&s->prepared);
		init_completion(&s->finished);
		atomic_set(&s->old_calls, 0);
		atomic_set(&s->new_calls, 0);
		atomic_set(&s->successes, 0);
		s->task = kthread_create(sleep_until_ready, s, "px1-wait-flags-%u", i);
		if (IS_ERR(s->task)) {
			err = PTR_ERR(s->task); s->task = NULL; goto out;
		}
		get_task_struct(s->task);
		init_registration(&s->old, s, old_wake);
		smp_store_release(&s->active, &s->old);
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
		struct sleeper *s = &sleepers[0];
		init_registration(&s->replacement, s, new_wake);
		begin = ktime_get_ns();
		spin_lock_irqsave(&queue.lock, irq_flags);
		if (policy == PRESERVE_FLAGS)
			s->replacement.wait.flags = s->old.wait.flags;
		/* Preserve position and eliminate any notification gap. The only
		 * policy difference is the retained flags of the new registration. */
		list_replace_init(&s->old.wait.entry, &s->replacement.wait.entry);
		smp_store_release(&s->active, &s->replacement);
		s->old.wait.func = NULL;
		s->old.wait.private = NULL;
		spin_unlock_irqrestore(&queue.lock, irq_flags);
		update_ns = ktime_get_ns() - begin;
	}
	spin_lock_irqsave(&queue.lock, irq_flags);
	list_for_each_entry(entry, &queue.head, entry) {
		struct registration *r = container_of(entry, struct registration, wait);
		if (n < WAITERS) order[n] = r->owner->id;
		++n;
	}
	entry_flags = sleepers[0].active->wait.flags;
	old_detached = list_empty(&sleepers[0].old.wait.entry);
	spin_unlock_irqrestore(&queue.lock, irq_flags);
	if (n != WAITERS || order[0] != 0 || order[1] != 1 || order[2] != 2 ||
	    !!(entry_flags & WQ_FLAG_EXCLUSIVE) != (policy != DEFAULT_FLAGS) ||
	    old_detached != (policy != UNCHANGED)) { err = -EINVAL; goto out; }
	begin = ktime_get_ns();
	smp_store_release(&ready, true);
	budget_used = wake_up(&queue);
	for (i = 0; i < first_count; ++i) {
		if (!wait_for_completion_timeout(&sleepers[i].finished, msecs_to_jiffies(2000))) {
			err = -ETIMEDOUT; goto out;
		}
	}
	wake_to_finish_ns = ktime_get_ns() - begin;
	for (i = 0; i < WAITERS; ++i) {
		struct sleeper *s = &sleepers[i];
		unsigned int expected = i < first_count;
		old_first += atomic_read(&s->old_calls);
		new_first += atomic_read(&s->new_calls);
		success_first += atomic_read(&s->successes);
		finished_first += completion_done(&s->finished);
		if (READ_ONCE(s->resumes) != expected ||
		    atomic_read(&s->successes) != expected ||
		    atomic_read(&s->old_calls) + atomic_read(&s->new_calls) != expected ||
		    (!expected && !descheduled(s))) err = -EINVAL;
	}
	if (budget_used != 1 || success_first != first_count || finished_first != first_count ||
	    new_first != (policy != UNCHANGED) || old_first != (policy != PRESERVE_FLAGS))
		err = -EINVAL;
	wake_up_all(&queue);
	for (i = 0; i < WAITERS; ++i) {
		struct sleeper *s = &sleepers[i];
		if (!wait_for_completion_timeout(&s->finished, msecs_to_jiffies(2000))) {
			err = -ETIMEDOUT; goto out;
		}
		kthread_stop_put(s->task);
		s->task = NULL;
		total_resumes += s->resumes;
		if (s->resumes != 1 || atomic_read(&s->successes) != 1 ||
		    atomic_read(&s->new_calls) != (i == 0 && policy != UNCHANGED) ||
		    atomic_read(&s->old_calls) != (i != 0 || policy == UNCHANGED)) err = -EINVAL;
	}
	if (waitqueue_active(&queue)) err = -EINVAL;
	pr_info("PX1_FLAGS index=%u policy=%u order0=%u order1=%u order2=%u entry_flags=%u old_detached=%u budget_used=%d old_first=%u new_first=%u success_first=%u finished_first=%u total_resumes=%u queue_active=%u update_ns=%llu wake_to_finish_ns=%llu error=%d\n",
		index, policy, order[0], order[1], order[2], entry_flags, old_detached,
		budget_used, old_first, new_first, success_first, finished_first,
		total_resumes, waitqueue_active(&queue), update_ns, wake_to_finish_ns, err);
out:
	smp_store_release(&ready, true);
	wake_up_all(&queue);
	for (i = 0; i < WAITERS; ++i) {
		struct sleeper *s = &sleepers[i];
		if (s->task) kthread_stop_put(s->task);
		s->task = NULL;
		s->old.wait.func = s->replacement.wait.func = NULL;
		s->old.wait.private = s->replacement.wait.private = NULL;
		s->active = NULL;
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
	pr_info("PX1_RESULT cases=%u expected_cases=%u extra_wake_cases=%u queue_active=%u error=%d\n",
		cases, REPEATS * 3, cases >= 2 * REPEATS ? REPEATS : 0,
		waitqueue_active(&queue), err);
	return err;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("PX1 native exclusive wake budget after wait entry rebuilding");
