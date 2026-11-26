/*
 * Wake placement: keep a wakee on the waking CPU when the wake is synchronous
 * and that CPU is not oversubscribed.
 *
 * select_task_rq_fair() reaches its fast path through wake_affine(), which
 * weighs the waker's CPU against the previous CPU. For a synchronous wake
 * (WF_SYNC: the waker is about to wait for this wakee, the producer/consumer
 * pattern a make tree shows everywhere) mainline still lets select_idle_sibling
 * move the wakee to any idle CPU in the LLC. This version answers earlier: on
 * a sync wake into an idle-or-single-task waker CPU, the wakee stays on the
 * waker's CPU and neither wake_affine() nor select_idle_sibling() runs.
 *
 * Everything else is the original text: the WF_CURRENT_CPU early return, the
 * EAS path, want_affine computation, the domain walk and its sd fallback, the
 * non-sync fast path and the WF_TTWU return. The condition reads only state
 * the original function already reads (this_rq()->nr_running,
 * p->cpus_ptr), adds no call, lock, allocation or field, and returns a CPU
 * from p's own affinity mask.
 */
static int
select_task_rq_fair(struct task_struct *p, int prev_cpu, int wake_flags)
{
	int sync = (wake_flags & WF_SYNC) && !(current->flags & PF_EXITING);
	struct sched_domain *tmp, *sd = NULL;
	int cpu = smp_processor_id();
	int new_cpu = prev_cpu;
	int want_affine = 0;
	/* SD_flags and WF_flags share the first nibble */
	int sd_flag = wake_flags & 0xF;

	/*
	 * required for stable ->cpus_allowed
	 */
	lockdep_assert_held(&p->pi_lock);
	if (wake_flags & WF_TTWU) {
		record_wakee(p);

		if ((wake_flags & WF_CURRENT_CPU) &&
		    cpumask_test_cpu(cpu, p->cpus_ptr))
			return cpu;

		/*
		 * The change: a sync wake onto a waker CPU that is running at
		 * most this task keeps the wakee here. Same-CPU handoff costs
		 * one context switch; placing it elsewhere costs a cache-cold
		 * run plus the waker's own wakeup later.
		 */
		if (sync && cpu != prev_cpu &&
		    cpumask_test_cpu(cpu, p->cpus_ptr) &&
		    this_rq()->nr_running <= 1)
			return cpu;

		if (!is_rd_overutilized(this_rq()->rd)) {
			new_cpu = find_energy_efficient_cpu(p, prev_cpu);
			if (new_cpu >= 0)
				return new_cpu;
			new_cpu = prev_cpu;
		}

		want_affine = !wake_wide(p) && cpumask_test_cpu(cpu, p->cpus_ptr);
	}

	for_each_domain(cpu, tmp) {
		/*
		 * If both 'cpu' and 'prev_cpu' are part of this domain,
		 * cpu is a valid SD_WAKE_AFFINE target.
		 */
		if (want_affine && (tmp->flags & SD_WAKE_AFFINE) &&
		    cpumask_test_cpu(prev_cpu, sched_domain_span(tmp))) {
			if (cpu != prev_cpu)
				new_cpu = wake_affine(tmp, p, cpu, prev_cpu, sync);

			sd = NULL; /* Prefer wake_affine over balance flags */
			break;
		}

		/*
		 * Usually only true for WF_EXEC and WF_FORK, as sched_domains
		 * usually do not have SD_BALANCE_WAKE set. That means wakeup
		 * will usually go to the fast path.
		 */
		if (tmp->flags & sd_flag)
			sd = tmp;
		else if (!want_affine)
			break;
	}

	/* Slow path */
	if (unlikely(sd))
		return sched_balance_find_dst_cpu(sd, p, cpu, prev_cpu, sd_flag);

	/* Fast path */
	if (wake_flags & WF_TTWU)
		return select_idle_sibling(p, prev_cpu, new_cpu);

	return new_cpu;
}