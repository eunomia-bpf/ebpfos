/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef _LINUX_TASK_LEASE_H
#define _LINUX_TASK_LEASE_H
/* The request a task is serving, as a task-owned object.
 *
 * The payload exists so a lease can outlive any component version: it is not
 * component-owned storage. It is created when a task is forked and released
 * when the task is finally freed; the epoch adapter only reads and writes the
 * payload of live, stopped tasks.
 */
struct task_lease;

/* Returns 0 or -ENOMEM; the epoch transaction treats a failure as fatal. */
int task_lease_allocate(struct task_struct *task);
void task_lease_release(struct task_struct *task);

#endif /* _LINUX_TASK_LEASE_H */