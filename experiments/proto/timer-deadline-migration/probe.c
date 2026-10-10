// SPDX-License-Identifier: GPL-2.0
/* Native Linux diagnostic: pending high-resolution timer state transfer. */
#include <linux/module.h>
#include <linux/hrtimer.h>
#include <linux/completion.h>
#include <linux/delay.h>
#include <linux/ktime.h>

#define REPEATS 8
#define TIMEOUT_MS 200
enum policy { UNCHANGED, RESET_TIMEOUT, KEEP_FUTURE, KEEP_OVERDUE, DROP_OVERDUE };
struct old_object {
	struct hrtimer timer;
	u32 id;
	u64 value;
};
struct new_object {
	u64 value;
	u32 added;
	struct hrtimer timer;
	u32 id;
};
static struct old_object old;
static struct new_object replacement;
static DECLARE_COMPLETION(finished);
static atomic_t old_calls, new_calls, bad_fields;
static u32 expected_id;
static u64 expected_value, fired_ns;

static noinline enum hrtimer_restart old_expiry(struct hrtimer *timer)
{
	struct old_object *o = container_of(timer, struct old_object, timer);
	atomic_inc(&old_calls);
	if (o->id != expected_id || o->value != expected_value) atomic_inc(&bad_fields);
	WRITE_ONCE(fired_ns, ktime_get_ns());
	complete_all(&finished);
	return HRTIMER_NORESTART;
}
static noinline enum hrtimer_restart new_expiry(struct hrtimer *timer)
{
	struct new_object *o = container_of(timer, struct new_object, timer);
	atomic_inc(&new_calls);
	if (o->id != expected_id || o->value != expected_value || o->added != 17)
		atomic_inc(&bad_fields);
	WRITE_ONCE(fired_ns, ktime_get_ns());
	complete_all(&finished);
	return HRTIMER_NORESTART;
}
static int run_case(unsigned int index, enum policy policy)
{
	ktime_t original_deadline, saved_deadline, target;
	u64 begin = 0, cancel_ns = 0, rearm_ns = 0, switch_ns = 0;
	u64 observation_ns = 0, expiry_ns;
	s64 deadline_shift_ns, lateness_ns, expiry_after_rearm_ns = 0;
	unsigned int observed_calls = 0, repaired = 0, overdue_at_rearm = 0;
	int removed = 0, err = 0;
	reinit_completion(&finished);
	atomic_set(&old_calls, 0); atomic_set(&new_calls, 0); atomic_set(&bad_fields, 0);
	WRITE_ONCE(fired_ns, 0);
	expected_id = index + 1;
	expected_value = 0x1234567800000000ULL + index;
	memset(&old, 0, sizeof(old));
	memset(&replacement, 0, sizeof(replacement));
	old.id = expected_id; old.value = expected_value;
	hrtimer_setup(&old.timer, old_expiry, CLOCK_MONOTONIC, HRTIMER_MODE_ABS);
	hrtimer_setup(&replacement.timer, new_expiry, CLOCK_MONOTONIC, HRTIMER_MODE_ABS);
	original_deadline = ktime_add_ms(ktime_get(), TIMEOUT_MS);
	target = original_deadline;
	hrtimer_start(&old.timer, original_deadline, HRTIMER_MODE_ABS);
	if (policy != UNCHANGED) {
		msleep(30);
		saved_deadline = hrtimer_get_expires(&old.timer);
		begin = ktime_get_ns();
		removed = hrtimer_cancel(&old.timer);
		cancel_ns = ktime_get_ns() - begin;
		if (removed != 1 || atomic_read(&old_calls) ||
		    ktime_compare(saved_deadline, original_deadline)) { err = -EINVAL; goto out; }
		/* Field transfer is deliberately manual: this studies timer state,
		 * not migration generation. The timer's internal links are not copied. */
		replacement.id = old.id;
		replacement.value = old.value;
		replacement.added = 17;
		old.id = 0; old.value = 0;
		old.timer.function = NULL; /* cancel synchronized with any old callback */
		msleep(policy >= KEEP_OVERDUE ? 200 : 20);
		overdue_at_rearm = ktime_compare(ktime_get(), saved_deadline) >= 0;
		if (overdue_at_rearm != (policy >= KEEP_OVERDUE)) { err = -EINVAL; goto out; }
		if (policy == DROP_OVERDUE) {
			u64 observation_begin = ktime_get_ns();
			bool done = wait_for_completion_timeout(&finished, msecs_to_jiffies(20));
			observation_ns = ktime_get_ns() - observation_begin;
			observed_calls = atomic_read(&old_calls) + atomic_read(&new_calls);
			if (done || observed_calls || hrtimer_active(&replacement.timer)) err = -EINVAL;
			/* Repair is explicit and separate from the lost-notification sample. */
			repaired = 1;
		}
		rearm_ns = ktime_get_ns();
		if (policy == RESET_TIMEOUT) {
			hrtimer_start(&replacement.timer, ms_to_ktime(TIMEOUT_MS), HRTIMER_MODE_REL);
			target = hrtimer_get_expires(&replacement.timer);
		} else {
			target = saved_deadline;
			hrtimer_start(&replacement.timer, target, HRTIMER_MODE_ABS);
		}
		switch_ns = ktime_get_ns() - begin;
	}
	if (!wait_for_completion_timeout(&finished, msecs_to_jiffies(2000))) {
		err = -ETIMEDOUT; goto out;
	}
out:
	/* Completion is inside the callback; cancel joins the rest of its return. */
	hrtimer_cancel(&old.timer);
	hrtimer_cancel(&replacement.timer);
	expiry_ns = READ_ONCE(fired_ns);
	deadline_shift_ns = ktime_to_ns(ktime_sub(target, original_deadline));
	lateness_ns = (s64)expiry_ns - ktime_to_ns(original_deadline);
	if (rearm_ns) expiry_after_rearm_ns = (s64)expiry_ns - rearm_ns;
	if (atomic_read(&old_calls) != (policy == UNCHANGED) ||
	    atomic_read(&new_calls) != (policy != UNCHANGED) || atomic_read(&bad_fields) ||
	    !expiry_ns || expiry_ns < ktime_to_ns(target) || hrtimer_active(&old.timer) ||
	    hrtimer_active(&replacement.timer)) err = err ?: -EINVAL;
	if (policy == RESET_TIMEOUT ? deadline_shift_ns <= 0 : deadline_shift_ns != 0)
		err = err ?: -EINVAL;
	old.timer.function = NULL;
	replacement.timer.function = NULL;
	pr_info("PX1_DEADLINE index=%u policy=%u removed=%d overdue=%u observed_calls=%u repaired=%u old_calls=%d new_calls=%d bad_fields=%d cancel_ns=%llu switch_ns=%llu deadline_shift_ns=%lld lateness_ns=%lld expiry_after_rearm_ns=%lld observation_ns=%llu old_active=%u new_active=%u callback_refs=%u error=%d\n",
		index, policy, removed, overdue_at_rearm, observed_calls, repaired,
		atomic_read(&old_calls), atomic_read(&new_calls), atomic_read(&bad_fields),
		cancel_ns, switch_ns, deadline_shift_ns, lateness_ns, expiry_after_rearm_ns,
		observation_ns, hrtimer_active(&old.timer), hrtimer_active(&replacement.timer),
		!!old.timer.function + !!replacement.timer.function, err);
	return err;
}
static int __init start(void)
{
	unsigned int index, cases = 0;
	int err = 0;
	for (index = 0; index < REPEATS * 5; ++index) {
		err = run_case(index, index / REPEATS);
		if (err) break;
		++cases;
	}
	pr_info("PX1_RESULT cases=%u expected_cases=%u error=%d\n", cases, REPEATS * 5, err);
	return err;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("PX1 pending high-resolution timer deadline transfer diagnostic");
