/* SPDX-License-Identifier: GPL-2.0-only */
/* Experiment-only probe of the real root lease, not a provider body. */
#include <linux/delay.h>
#include <linux/ebpfos.h>

static atomic_t s_lease_state = ATOMIC_INIT(0);
static u64 s_lease_entered, s_lease_exited;

static long s_lease_probe_ioctl(unsigned int command, void __user *user)
{
	struct s_lease_probe_request request = {};
	struct ebpfos_executor_root_lease lease;
	struct ebpfos_executor_root_role_snapshot snapshot;
	int error;

	if (command == S_LEASE_STATE) {
		request.state = atomic_read_acquire(&s_lease_state);
		request.entered_ns = READ_ONCE(s_lease_entered);
		request.exited_ns = READ_ONCE(s_lease_exited);
		return copy_to_user(user, &request, sizeof(request)) ? -EFAULT : 0;
	}
	if (copy_from_user(&request, user, sizeof(request)))
		return -EFAULT;
	if (!request.usecs || request.usecs > 200000)
		return -EINVAL;
	if (atomic_cmpxchg(&s_lease_state, 0, -1))
		return -EBUSY;
	preempt_disable();
	error = ebpfos_executor_root_lease_try_begin(request.object_id,
						   request.role, &lease, &snapshot);
	if (error) {
		preempt_enable();
		atomic_set(&s_lease_state, 0);
		return error;
	}
	WRITE_ONCE(s_lease_entered, ktime_get_ns());
	atomic_set_release(&s_lease_state, 1);
	/* Keep a genuine non-sleepable lease active while another CPU drains. */
	while (ktime_get_ns() - READ_ONCE(s_lease_entered) < request.usecs * 1000ULL)
		cpu_relax();
	WRITE_ONCE(s_lease_exited, ktime_get_ns());
	ebpfos_executor_root_lease_end(&lease);
	atomic_set_release(&s_lease_state, 2);
	preempt_enable();
	return 0;
}
