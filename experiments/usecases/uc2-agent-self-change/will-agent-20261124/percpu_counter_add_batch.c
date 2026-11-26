void percpu_counter_add_batch(struct percpu_counter *fbc, s64 amount, s32 batch)
{
	s64 count, next;
	unsigned long flags;

	count = this_cpu_read(*fbc->counters);
	do {
		u64 sign;
		s64 magnitude;

		next = count + amount;
		/* Unsigned fold preserves the retained nonpoisoning abs bits,
		 * including S64_MIN; the comparison remains signed. */
		sign = -(u64)(next < 0);
		magnitude = (s64)(((u64)next ^ sign) - sign);
		if (unlikely(magnitude >= batch)) {
			raw_spin_lock_irqsave(&fbc->lock, flags);
			/* A migration or interrupt can change the per-CPU value. */
			count = __this_cpu_read(*fbc->counters);
			fbc->count += count + amount;
			__this_cpu_sub(*fbc->counters, count);
			raw_spin_unlock_irqrestore(&fbc->lock, flags);
			return;
		}
	} while (!this_cpu_try_cmpxchg(*fbc->counters, &count, next));
}
