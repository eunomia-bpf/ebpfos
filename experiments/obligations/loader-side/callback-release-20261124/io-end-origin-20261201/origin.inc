/* SPDX-License-Identifier: GPL-2.0-only */
/* Added to the page-io component, without changing the original allocation. */
#include <linux/bpf.h>
#include <linux/bpf_kernel_rule.h>
#include <linux/ebpfos_task_rule.h>
#include <linux/rcupdate.h>

struct __side_ext4_io_end_origin {
	ext4_io_end_t *original;
	struct ebpfos_rule_decision *decision;
	/* Retain the complete original type for loader sizing even in a root
	 * which optimizes away every original-field access. No payload bytes.
	 */
	ext4_io_end_t original_layout[0];
};

/* Use the existing side-map loader's RAM/original-size capacity calculation.
 * Allocate entries as requests arrive, rather than preallocating that limit.
 * Presence records capture, including an explicitly NULL task decision.
 * These pointer bits are a retained decision, not a saved mm or callback VA.
 */
struct {
	int (*type)[BPF_MAP_TYPE_HASH];
	int (*max_entries)[0];
	int (*map_flags)[BPF_F_NO_PREALLOC];
	int (*pinning)[1];
	unsigned long *key;
	struct __side_ext4_io_end_origin *value;
} __side_objects_ext4_io_end_origin __attribute__((section(".maps"), used, weak));

static void *(*const io_origin_lookup)(const void *, const void *) =
	(void *)BPF_FUNC_map_lookup_elem;
static long (*const io_origin_insert)(const void *, const void *, const void *, u64) =
	(void *)BPF_FUNC_map_update_elem;
static long (*const io_origin_delete)(const void *, const void *) =
	(void *)BPF_FUNC_map_delete_elem;

/* The newly allocated request has not been returned to any other user yet. */
static int io_origin_capture(ext4_io_end_t *io_end)
{
	unsigned long key = (unsigned long)io_end;
	struct __side_ext4_io_end_origin value = {
		.original = io_end,
		.decision = ebpfos_rule_decision_get(ebpfos_task_rule_decision()),
	};
	long error;

	error = io_origin_insert(&__side_objects_ext4_io_end_origin, &key, &value,
				 BPF_NOEXIST);
	if (error)
		ebpfos_rule_decision_put(value.decision);
	return error;
}

/* The original refcount/list/bio protocol has reached its sole final owner.
 * Copy the lease under RCU, remove the key before the original address can
 * be reused, then drop the lease outside RCU. No callback/user remains here.
 * Requests allocated before this component was installed have no side entry.
 */
static void io_origin_release(ext4_io_end_t *io_end)
{
	unsigned long key = (unsigned long)io_end;
	struct __side_ext4_io_end_origin *value;
	struct ebpfos_rule_decision *decision = NULL;

	rcu_read_lock();
	value = io_origin_lookup(&__side_objects_ext4_io_end_origin, &key);
	if (value) {
		decision = value->decision;
		io_origin_delete(&__side_objects_ext4_io_end_origin, &key);
	}
	rcu_read_unlock();
	ebpfos_rule_decision_put(decision);
}
