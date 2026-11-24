int clockevents_program_event(struct clock_event_device *dev, ktime_t expires, bool force)
{
	int64_t delta;
	u64 cycles;

	if (WARN_ON_ONCE(expires < 0))
		return -ETIME;
	dev->next_event = expires;
	if (clockevent_state_shutdown(dev))
		return 0;
	WARN_ONCE(!clockevent_state_oneshot(dev), "Current state: %d\n",
		  clockevent_get_state(dev));
	if (unlikely(dev->features & CLOCK_EVT_FEAT_HRTIMER))
		return dev->set_next_ktime(expires, dev);
	if (likely(clockevent_set_next_coupled(dev, expires)))
		return 0;

	delta = ktime_to_ns(ktime_sub(expires, ktime_get()));
	if (delta <= 0 && !force)
		return -ETIME;
	if (delta > (int64_t)dev->min_delta_ns) {
		delta = min(delta, (int64_t)dev->max_delta_ns);
		cycles = ((u64)delta * dev->mult) >> dev->shift;
		if (!dev->set_next_event((unsigned long)cycles, dev)) {
			dev->next_event_forced = 0;
			return 0;
		}
	}
	if (dev->next_event_forced)
		return 0;
	if (dev->set_next_event(dev->min_delta_ticks, dev) &&
	    (!force || clockevents_program_min_delta(dev)))
		return -ETIME;
	dev->next_event_forced = 1;
	return 0;
}
