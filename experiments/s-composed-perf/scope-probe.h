/* SPDX-License-Identifier: GPL-2.0-only */
/* Experiment-only hold of a genuine scope, after its root lease is released. */
#include <linux/interrupt.h>
#include <linux/static_call.h>
#include <linux/sched.h>
#include <linux/string.h>

DEFINE_STATIC_CALL_NULL(s_scope_probe, s_scope_hold);
static atomic_t s_scope_state = ATOMIC_INIT(0);
static struct task_struct *s_scope_task;
static const char *s_scope_symbol;
static u64 s_scope_entered, s_scope_exited;

void __preserve_most s_scope_hold(const char *symbol);

void __preserve_most s_scope_hold(const char *symbol)
{
	if (in_interrupt() || current != READ_ONCE(s_scope_task) ||
	    strcmp(symbol, s_scope_symbol) || atomic_read(&s_scope_state) != -1)
		return;
	preempt_disable();
	WRITE_ONCE(s_scope_entered, ktime_get_ns());
	atomic_set_release(&s_scope_state, 1);
	while (ktime_get_ns() - READ_ONCE(s_scope_entered) < 200000000ULL)
		cpu_relax();
	WRITE_ONCE(s_scope_exited, ktime_get_ns());
	atomic_set_release(&s_scope_state, 2);
	preempt_enable();
}

static int s_scope_arm(const char *symbol)
{
	if (atomic_cmpxchg(&s_scope_state, 0, -1))
		return -EBUSY;
	WRITE_ONCE(s_scope_task, current);
	s_scope_symbol = symbol;
	static_call_update(s_scope_probe, s_scope_hold);
	return 0;
}

static int s_scope_finish(void)
{
	static_call_update(s_scope_probe, NULL);
	WRITE_ONCE(s_scope_task, NULL);
	return atomic_read(&s_scope_state) == 2 ? 0 : -ENOENT;
}

static long s_scope_state_ioctl(void __user *user)
{
	struct s_lease_probe_request request = {
		.state = atomic_read_acquire(&s_scope_state),
		.entered_ns = READ_ONCE(s_scope_entered),
		.exited_ns = READ_ONCE(s_scope_exited),
	};
	return copy_to_user(user, &request, sizeof(request)) ? -EFAULT : 0;
}
