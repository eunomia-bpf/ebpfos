/* SPDX-License-Identifier: GPL-2.0 */
/* Adapt the first-enqueue part of the upstream expired-user-timer change
 * (bd5956166d20, b40c927345a9) to this image's boolean start interface.
 * Existing active-timer/rearm cases keep the original implementation.
 * No timer layout, clock policy, slack, affinity or callback is changed.
 */
void hrtimer_sleeper_start_expires(struct hrtimer_sleeper *sl,
				 enum hrtimer_mode mode)
{
	struct hrtimer *timer = &sl->timer;
	struct hrtimer_clock_base *base;
	unsigned long flags;
	ktime_t soft, hard, expiry;
	bool queued = true;

	if (IS_ENABLED(CONFIG_PREEMPT_RT) && timer->is_hard)
		mode |= HRTIMER_MODE_HARD;

	soft = hrtimer_get_softexpires(timer);
	hard = hrtimer_get_expires(timer);
	debug_hrtimer_assert_init(timer);
	base = lock_hrtimer_base(timer, &flags);
	if (__hrtimer_start_range_ns(timer, soft, ktime_to_ns(ktime_sub(hard, soft)),
				     mode, base)) {
		/* This is the point at which the original start interface asks
		 * its caller to reprogram the device. The base lock still owns
		 * the freshly enqueued timer, including any migrated base.
		 */
		base = timer->base;
		expiry = ktime_sub(hrtimer_get_softexpires(timer), base->offset);
		if (expiry < base->cpu_base->expires_next && expiry <= ktime_get()) {
			debug_hrtimer_deactivate(timer);
			__remove_hrtimer(timer, base, HRTIMER_STATE_INACTIVE, false);
			queued = false;
		} else {
			hrtimer_reprogram(timer, true);
		}
	}
	unlock_hrtimer_base(timer, &flags);

	/* As upstream does, complete outside the lock without a callback.
	 * The existing do_nanosleep task test then omits schedule().
	 */
	if (!queued) {
		sl->task = NULL;
		__set_current_state(TASK_RUNNING);
	}
}

/* Publish this caller too: frozen Native inlines the old sleeper start. */
static int __sched do_nanosleep(struct hrtimer_sleeper *t, enum hrtimer_mode mode)
{
	struct restart_block *restart;

	do {
		set_current_state(TASK_INTERRUPTIBLE|TASK_FREEZABLE);
		hrtimer_sleeper_start_expires(t, mode);

		if (likely(t->task))
			schedule();

		hrtimer_cancel(&t->timer);
		mode = HRTIMER_MODE_ABS;

	} while (t->task && !signal_pending(current));

	__set_current_state(TASK_RUNNING);

	if (!t->task)
		return 0;

	restart = &current->restart_block;
	if (restart->nanosleep.type != TT_NONE) {
		ktime_t rem = hrtimer_expires_remaining(&t->timer);
		struct timespec64 rmt;

		if (rem <= 0)
			return 0;
		rmt = ktime_to_timespec64(rem);

		return nanosleep_copyout(restart, &rmt);
	}
	return -ERESTART_RESTARTBLOCK;
}

long hrtimer_nanosleep(ktime_t rqtp, const enum hrtimer_mode mode,
		      const clockid_t clockid)
{
	struct restart_block *restart;
	struct hrtimer_sleeper t;
	int ret;

	hrtimer_setup_sleeper_on_stack(&t, clockid, mode);
	hrtimer_set_expires_range_ns(&t.timer, rqtp, current->timer_slack_ns);
	ret = do_nanosleep(&t, mode);
	if (ret != -ERESTART_RESTARTBLOCK)
		goto out;

	if (mode == HRTIMER_MODE_ABS) {
		ret = -ERESTARTNOHAND;
		goto out;
	}

	restart = &current->restart_block;
	restart->nanosleep.clockid = t.timer.base->clockid;
	restart->nanosleep.expires = hrtimer_get_expires(&t.timer);
	set_restart_fn(restart, hrtimer_nanosleep_restart);
out:
	destroy_hrtimer_on_stack(&t.timer);
	return ret;
}
