void percpu_counter_add_batch(struct percpu_counter *fbc, s64 amount, s32 batch)
{
	s64 count, next;
	unsigned long flags;

	count = this_cpu_read(*fbc->counters);
	do {
		next = count + amount;
		/* Express the same retained signed-abs threshold as two bounds.
		 * abs(S64_MIN) retains its negative bit pattern in this build. */
		if (unlikely(next != S64_MIN &&
			     (next >= (s64)batch || next <= -(s64)batch))) {
			raw_spin_lock_irqsave(&fbc->lock, flags);
			count = __this_cpu_read(*fbc->counters);
			fbc->count += count + amount;
			__this_cpu_sub(*fbc->counters, count);
			raw_spin_unlock_irqrestore(&fbc->lock, flags);
			return;
		}
	} while (!this_cpu_try_cmpxchg(*fbc->counters, &count, next));
}
