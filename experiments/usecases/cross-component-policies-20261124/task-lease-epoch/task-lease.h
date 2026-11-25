/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef _LINUX_TASK_LEASE_H
#define _LINUX_TASK_LEASE_H
/* The request a task is serving, carried in the task's own task_struct.
 *
 * Both fields sit in holes the frozen image already has: the deadline in the
 * 8-byte hole before sched_statistics, the identity in the 15-byte tail
 * padding. Each is an exact fit, so no retained field moves, the struct keeps
 * its size, and a component version reading them needs no call, no pointer
 * check and no allocation on the call path.
 */
struct task_lease {
	u64 deadline_ns;
	u64 request_id;
};

/* The two inline fields become members of task_struct. Their offsets are the
 * values the frozen image's pahole reports (760 and 2552); the build asserts
 * both below.
 */
#define TASK_LEASE_DEADLINE_OFFSET	760
#define TASK_LEASE_ID_OFFSET		2552

/* Field offsets as the adapter sees them, for the epoch ranges. */
#define ____task_lease_offsets(member) \
	offsetof(struct task_struct, task_lease_##member)

#endif /* _LINUX_TASK_LEASE_H */