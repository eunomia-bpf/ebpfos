// SPDX-License-Identifier: GPL-2.0-only
/* Per-task population adapter for the request-lease layout.
 *
 * The two fields the request-lease policy adds sit in existing holes of the
 * frozen image's task_struct: the 8-byte hole between uclamp[] and
 * sched_statistics, and the tail padding after ebpfos_task_rule_pending. Both
 * are exact fits, so no retained field moves and the struct keeps its 2560
 * bytes -- no epoch is needed for task_struct at all.
 *
 * This adapter exists for the case where a component version wants the lease
 * to survive a layout transition: it snapshots the two added fields per live
 * task and moves their values, without touching any retained field.
 *
 * Ownership: the fields live in the task itself; there is no allocation, no
 * birth/free hook and no failure mode on the call path.
 *
 * Enablement: CONFIG_LINK_MIGRATION lays out this file against the running
 * BTF and registers the kfuncs; without it every function is a stub.
 */
#include <linux/sched.h>
#include <linux/sched/task.h>
#include <linux/slab.h>
#include <linux/stddef.h>
#include <linux/export.h>
#include <linux/sched/signal.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/module.h>
/* The lease layout and its two fields are declared in sched.h, which this
 * unit already includes; the adapter needs no separate header. */
#include "epoch_snapshot.h"

/* Upper bound of live tasks in one stopped migration transaction. The
 * callback checks its own temporary-storage bound; exceeding it fails the
 * transaction instead of truncating the population.
 */
#define RT_EPOCH_TASK_CAPACITY 4096

#ifdef CONFIG_LINK_MIGRATION

/* The added ranges, in field order. 16 bytes per task: the deadline in the
 * hole before sched_statistics, the identity in the tail padding.
 */
static const struct rt_epoch_range task_lease_added[] = {
	{ offsetof(struct task_struct, task_lease_deadline_ns), sizeof(u64) },
	{ offsetof(struct task_struct, task_lease_request_id), sizeof(u64) },
};

/* One record per stopped task, by identity: the task pointer is the record
 * owner, so a saved payload address is never treated as a lifetime reference.
 * The state cells hold the two added values across the commit, which is what
 * lets a reverse save and a forward restore them around the retained copy.
 */
static void *task_lease_targets[RT_EPOCH_TASK_CAPACITY];
static unsigned char task_lease_states[RT_EPOCH_TASK_CAPACITY][16];
static unsigned char task_lease_backup[RT_EPOCH_TASK_CAPACITY][16];
static void *task_lease_state_pointers[RT_EPOCH_TASK_CAPACITY];

static struct rt_epoch_snapshot task_lease_snapshot = {
	.targets = task_lease_targets,
	.backup = (unsigned char *)task_lease_backup,
	.capacity = RT_EPOCH_TASK_CAPACITY,
	.record_bytes = sizeof(struct task_struct),
	.target_bytes = sizeof(struct task_struct),
	.storage_bytes = sizeof(struct task_struct),
	.generation_fields = task_lease_added,
	.generation_field_count = ARRAY_SIZE(task_lease_added),
	.generation_bytes = 16,
	.generation_states = task_lease_state_pointers,
	.generation_backup = (unsigned char *)task_lease_backup,
};

static int prepare(void *buffer, unsigned int bytes)
{
	struct task_struct *process, *thread;
	unsigned int index = 0;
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
		if (index == RT_EPOCH_TASK_CAPACITY) {
			error = -ENOSPC;
			break;
		}
		task_lease_state_pointers[index] = task_lease_states[index];
		error = rt_epoch_snapshot_add_state(&task_lease_snapshot, buffer,
						   thread,
						   task_lease_states[index]);
		if (error)
			break;
		++index;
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
	int error;

	if (reverse > 1)
		return -EINVAL;
	if (!task_lease_snapshot.ready || frame->count != task_lease_snapshot.count)
		return -EINVAL;
	error = rt_epoch_snapshot_commit_version(&task_lease_snapshot, buffer,
						 bytes, reverse);
	return error;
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

__bpf_kfunc int bpf_task_lease_prepare(void *buffer, unsigned int bytes)
{
	return 0;
}
__bpf_kfunc int bpf_task_lease_commit(const void *buffer, unsigned int bytes,
				      unsigned int reverse)
{
	return 0;
}
__bpf_kfunc int bpf_task_lease_restore(void)
{
	return 0;
}

#endif /* CONFIG_LINK_MIGRATION */
