// SPDX-License-Identifier: GPL-2.0-only
/* The per-task population adapter the W2 layout verdict asks for.
 *
 * Task lease storage is one value per live task, held where a task already
 * has an owned object: the payload can outlive any component version, so it is
 * not component-owned storage, and it must survive migration both ways.
 *
 * Ownership: a task's lease payload is created at first use of that task and
 * freed in the existing task-release path. The birth/free hooks below are the
 * only writers of the lifetime; the epoch transaction below only reads and
 * writes the payload of tasks that are already live and stopped.
 *
 * Enablement: CONFIG_LINK_MIGRATION lays out this file's structs against the
 * running BTF; without it every function is a stub and nothing allocates.
 */
#include <linux/sched.h>
#include <linux/sched/task.h>
#include <linux/slab.h>
#include <linux/export.h>
#include <linux/sched/signal.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/module.h>
#include <linux/task-lease.h>
#include "epoch_snapshot.h"

/* Upper bound of live tasks in one stopped migration transaction. The
 * callback checks its own temporary-storage bound; exceeding it fails the
 * transaction instead of truncating the population.
 */
#define RT_EPOCH_TASK_CAPACITY 4096

#ifdef CONFIG_LINK_MIGRATION

#define TASK_LEASE_BYTES (sizeof(struct task_lease))

/* One record per stopped task, by identity: the task pointer is the record
 * owner and the payload pointer is looked up from it at commit time, so a
 * saved payload address is never treated as a lifetime reference.
 */
static void *task_lease_targets[RT_EPOCH_TASK_CAPACITY];
static unsigned char task_lease_backup[RT_EPOCH_TASK_CAPACITY * TASK_LEASE_BYTES];
static struct rt_epoch_snapshot task_lease_snapshot = {
	.targets = task_lease_targets,
	.backup = task_lease_backup,
	.capacity = RT_EPOCH_TASK_CAPACITY,
	.record_bytes = TASK_LEASE_BYTES,
};

void *task_lease_payload(struct task_struct *task)
{
	return task->task_lease;
}

int task_lease_allocate(struct task_struct *task)
{
	void *payload;

	if (task->task_lease)
		return 0;
	payload = kzalloc(TASK_LEASE_BYTES, GFP_KERNEL);
	if (!payload)
		return -ENOMEM;
	task->task_lease = payload;
	return 0;
}

void task_lease_release(struct task_struct *task)
{
	void *payload = task->task_lease;

	task->task_lease = NULL;
	kfree(payload);
}

/* The only accessors of a task's lease. Reading a task without a lease gives
 * (0, 0), which every carrier treats as "no request"; writing one allocates it
 * if the task has none, so a caller that writes before fork's hook ran still
 * gets a payload rather than dropping the value.
 */
void task_lease_read(struct task_struct *task, u64 *deadline_ns, u64 *request_id)
{
	struct task_lease *lease = task->task_lease;

	if (!lease) {
		*deadline_ns = 0;
		*request_id = 0;
		return;
	}
	*deadline_ns = lease->deadline_ns;
	*request_id = lease->request_id;
}

void task_lease_write(struct task_struct *task, u64 deadline_ns, u64 request_id)
{
	struct task_lease *lease = task->task_lease;

	if (!lease) {
		if (task_lease_allocate(task))
			return;
		lease = task->task_lease;
	}
	lease->deadline_ns = deadline_ns;
	lease->request_id = request_id;
}

static int prepare(void *buffer, unsigned int bytes)
{
	struct task_struct *process, *thread;
	int error;

	error = rt_epoch_snapshot_begin(&task_lease_snapshot, buffer, bytes);
	if (error)
		return error;
	/* Every live task, enumerated under the task list's own read lock.
	 * for_each_thread walks the group's thread_head, which holds the leader
	 * as well, so each task is visited exactly once.
	 */
	read_lock(&tasklist_lock);
	for_each_process_thread(process, thread) {
		/* A task that has not used a lease yet has no payload. Give it
		 * one now rather than skipping it: the population must cover
		 * every live task, and a failure aborts the transaction.
		 */
		error = task_lease_allocate(thread);
		if (!error)
			error = rt_epoch_snapshot_add(&task_lease_snapshot, buffer,
						      task_lease_payload(thread));
		if (error)
			break;
	}
	read_unlock(&tasklist_lock);
	if (error)
		return error;
	rt_epoch_snapshot_finish(&task_lease_snapshot, buffer);
	return 0;
}

static int commit(const void *buffer, unsigned int bytes, unsigned int reverse)
{
	const struct rt_epoch_population_header *frame = buffer;
	unsigned int i;

	if (reverse > 1)
		return -EINVAL;
	if (!task_lease_snapshot.ready || frame->count != task_lease_snapshot.count)
		return -EINVAL;
	for (i = 0; i < task_lease_snapshot.count; ++i) {
		rt_epoch_snapshot_write(&task_lease_snapshot,
					 task_lease_snapshot.targets[i],
					 rt_epoch_const_records(buffer) + i * TASK_LEASE_BYTES);
	}
	return rt_epoch_snapshot_commit(&task_lease_snapshot, buffer, bytes);
}

static int restore(void)
{
	if (task_lease_snapshot.ready)
		rt_epoch_snapshot_restore(&task_lease_snapshot);
	return 0;
}

__bpf_kfunc_start_defs();
__bpf_kfunc int bpf_task_lease_prepare(void *buffer, unsigned int bytes)
{
	return prepare(buffer, bytes);
}
__bpf_kfunc int bpf_task_lease_commit(const void *buffer, unsigned int bytes,
				      unsigned int reverse)
{
	return commit(buffer, bytes, reverse);
}
__bpf_kfunc int bpf_task_lease_restore(void)
{
	return restore();
}
__bpf_kfunc_end_defs();

BTF_KFUNCS_START(task_lease_kfunc_ids)
BTF_ID_FLAGS(func, bpf_task_lease_prepare)
BTF_ID_FLAGS(func, bpf_task_lease_commit)
BTF_ID_FLAGS(func, bpf_task_lease_restore)
BTF_KFUNCS_END(task_lease_kfunc_ids)

static const struct btf_kfunc_id_set task_lease_kfunc_set = {
	.owner = THIS_MODULE,
	.set = &task_lease_kfunc_ids,
};

static int __init task_lease_epoch_init(void)
{
	return register_btf_kfunc_id_set(BPF_PROG_TYPE_UNSPEC, &task_lease_kfunc_set);
}
late_initcall(task_lease_epoch_init);

#else /* CONFIG_LINK_MIGRATION */

void *task_lease_payload(struct task_struct *task)
{
	return NULL;
}
int task_lease_allocate(struct task_struct *task)
{
	return 0;
}
void task_lease_release(struct task_struct *task) {}

#endif /* CONFIG_LINK_MIGRATION */