/* SPDX-License-Identifier: GPL-2.0-only */
/* Added to the page-io component, without changing the original allocation. */
#include <linux/bpf.h>
#include <linux/bpf_kernel_rule.h>
#include <linux/ebpfos_task_rule.h>
#include <linux/ebpfos_ptview.h>
#include <linux/rcupdate.h>

struct __side_ext4_io_end_origin {
	ext4_io_end_t *original;
	struct ebpfos_rule_decision *decision;
	struct ebpfos_ptview *view;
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

static struct ebpfos_ptview *io_origin_capture_view(void)
{
	struct mm_struct *mm = current->mm;
	struct ptview_mm *binding;
	struct ebpfos_ptview *view = NULL;

	if (!mm)
		return NULL;
	/* Serialize the snapshot reference with the image's bind/free protocol.
	 * Hold the view itself, so a later rebind of this mm cannot replace it.
	 */
	mmap_read_lock(mm);
	binding = mm->context.ptview;
	if (binding)
		view = ebpfos_ptview_get(binding->view);
	mmap_read_unlock(mm);
	return view;
}

/* The newly allocated request has not been returned to any other user yet. */
static int io_origin_capture(ext4_io_end_t *io_end)
{
	unsigned long key = (unsigned long)io_end;
	struct __side_ext4_io_end_origin value = {
		.original = io_end,
		.decision = ebpfos_rule_decision_get(ebpfos_task_rule_decision()),
		.view = io_origin_capture_view(),
	};
	long error;

	error = io_origin_insert(&__side_objects_ext4_io_end_origin, &key, &value,
				 BPF_NOEXIST);
	if (error) {
		ebpfos_ptview_put(value.view);
		ebpfos_rule_decision_put(value.decision);
	}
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
	struct ebpfos_ptview *view = NULL;

	rcu_read_lock();
	value = io_origin_lookup(&__side_objects_ext4_io_end_origin, &key);
	if (value) {
		decision = value->decision;
		view = value->view;
		io_origin_delete(&__side_objects_ext4_io_end_origin, &key);
	}
	rcu_read_unlock();
	ebpfos_ptview_put(view);
	ebpfos_rule_decision_put(decision);
}

struct io_origin_context {
	struct mm_struct *mm;
	struct ebpfos_task_rule *binding, *previous_binding;
	const sys_call_ptr_t *previous_syscalls;
	struct ebpfos_rule_decision *decision;
	struct ebpfos_ptview *view;
};

/* This call is owned by ext4's workqueue callback, after its list lock has
 * been released. It may sleep. Its independent references outlive final
 * io_end release inside the conversion callback.
 */
static int io_origin_enter(ext4_io_end_t *io_end, struct io_origin_context *context)
{
	unsigned long key = (unsigned long)io_end;
	struct __side_ext4_io_end_origin *value;
	bool captured;
	unsigned int nofs;
	int error;

	memset(context, 0, sizeof(*context));
	rcu_read_lock();
	value = io_origin_lookup(&__side_objects_ext4_io_end_origin, &key);
	captured = value != NULL;
	if (captured) {
		context->decision = ebpfos_rule_decision_get(value->decision);
		context->view = ebpfos_ptview_get(value->view);
	}
	rcu_read_unlock();
	/* Objects created before installation keep their original completion. */
	if (!captured)
		return 0;

	nofs = memalloc_nofs_save();
	context->binding = kzalloc(sizeof(*context->binding), GFP_NOFS);
	context->mm = mm_alloc();
	if (!context->binding || !context->mm) {
		error = -ENOMEM;
		goto release;
	}
	kthread_use_mm(context->mm);
	/* This mm is fresh and is bound exactly once; no user's mm is rebound. */
	error = ebpfos_ptview_bind(context->view);
	if (error) {
		kthread_unuse_mm(context->mm);
		goto release;
	}
	context->binding->decision = context->decision;
	memcpy(context->binding->table, sys_call_table,
	       sizeof(context->binding->table));
	ebpfos_rule_task_table(context->decision, context->binding->table);
	context->previous_binding = current->ebpfos_task_rule;
	context->previous_syscalls = current->ebpfos_syscalls;
	current->ebpfos_task_rule = context->binding;
	current->ebpfos_syscalls = context->binding->table;
	memalloc_nofs_restore(nofs);
	return 0;

release:
	if (context->mm)
		mmput(context->mm);
	kfree(context->binding);
	ebpfos_ptview_put(context->view);
	ebpfos_rule_decision_put(context->decision);
	memset(context, 0, sizeof(*context));
	memalloc_nofs_restore(nofs);
	return error;
}

static void io_origin_leave(struct io_origin_context *context)
{
	if (!context->mm)
		return;
	current->ebpfos_task_rule = context->previous_binding;
	current->ebpfos_syscalls = context->previous_syscalls;
	/* The frozen unuse path returns a private-mm worker to init_mm before
 * this mm or the last origin references can be freed.
 */
	kthread_unuse_mm(context->mm);
	mmput(context->mm);
	kfree(context->binding);
	ebpfos_ptview_put(context->view);
	ebpfos_rule_decision_put(context->decision);
}
