// SPDX-License-Identifier: GPL-2.0-only
/* Native source-owner diagnostic. No ordinary method calls the side table. */
#include <linux/module.h>
#include <linux/proc_fs.h>
#include <linux/refcount.h>
#include <linux/list.h>
#include <linux/kthread.h>
#include <linux/sched/task.h>
#include <linux/completion.h>
#include <linux/mutex.h>
#include "object_side.h"

#define COUNT 64
#define FIELD_ID 0x56534944UL
#define OTHER_ID (FIELD_ID + 1)
#define BODY __attribute__((__noinline__,optnone))
struct original {
	spinlock_t lock;
	refcount_t refs;
	struct list_head node;
	u64 value;
};
struct side {
	struct original *original;
	u64 added, calls;
};
struct owner {
	struct original *original, *alias;
	struct side *cached;
	unsigned int active;
};
static struct owner owners[COUNT];
static DEFINE_MUTEX(owner_lock);
static unsigned int created, destroyed, first_calls, failures;
static char results[48000] = "check,passed\n";
static size_t used = sizeof("check,passed\n") - 1;
#define CHECK(name, condition) do { \
	bool passed = !!(condition); \
	used += scnprintf(results + used, sizeof(results) - used, "%s,%u\n", name, passed); \
	if (!passed) { ++failures; pr_err("object-side: %s failed\n", name); } \
} while (0)

static int construct(void *object, void *data, void *context)
{
	struct side *s = data;
	u64 defaults = *(u64 *)context;
	CHECK("constructor_zeroed", !s->original && !s->added && !s->calls);
	if (defaults == U64_MAX)
		return -ECANCELED;
	s->original = object;
	s->added = defaults;
	++created;
	return 0;
}
static void destroy(void *object, void *data)
{
	struct side *s = data;
	CHECK("destructor_original_key", s->original == object);
	++destroyed;
}
static const struct rt_side_layout layout = {
	.id = FIELD_ID, .version = 11, .bytes = sizeof(struct side),
	.init = construct, .destroy = destroy,
};

static unsigned int batch_created, batch_destroyed;
static int batch_construct(void *object, void *data, void *context)
{
	u64 value = *(u64 *)context;
	if (value == U64_MAX) return -ECANCELED;
	*(u64 *)data = value; ++batch_created; return 0;
}
static void batch_destroy(void *object, void *data) { ++batch_destroyed; }
static void batch_exercise(struct owner *p)
{
	const struct rt_side_layout a = { .id = OTHER_ID + 1, .version = 31, .bytes = 8,
		.init = batch_construct, .destroy = batch_destroy };
	const struct rt_side_layout b = { .id = OTHER_ID + 2, .version = 32, .bytes = 8,
		.init = batch_construct, .destroy = batch_destroy };
	u64 first = 5, second = U64_MAX;
	struct rt_side_request requests[] = {{&layout, &first}, {&a, &first}, {&b, &second}};
	void *out[] = {(void *)1, (void *)2, (void *)3};
	CHECK("batch_later_failure", rt_side_first_many(p->original, requests, 3, GFP_KERNEL, out) == -ECANCELED);
	CHECK("batch_outputs_unchanged", out[0] == (void *)1 && out[1] == (void *)2 && out[2] == (void *)3);
	CHECK("batch_only_new_undone", batch_created == 1 && batch_destroyed == 1 &&
		!klp_shadow_get(p->original, a.id) && !klp_shadow_get(p->original, b.id) && p->cached->added == 27);
	second = 7;
	CHECK("batch_success", !rt_side_first_many(p->original, requests, 3, GFP_KERNEL, out));
	CHECK("batch_current_and_defaults", out[0] == p->cached && *(u64 *)out[1] == 5 && *(u64 *)out[2] == 7);
	*(u64 *)out[1] = 123;
	/* Shared members may request the same already-created field group. */
	requests[2] = requests[1];
	CHECK("batch_shared_group", !rt_side_first_many(p->original, requests, 3, GFP_KERNEL, out) &&
		out[1] == out[2] && *(u64 *)out[2] == 123 && batch_created == 3);
	struct rt_side_layout wrong = a; ++wrong.version; requests[2].layout = &wrong;
	CHECK("batch_existing_refusal", rt_side_first_many(p->original, requests, 3, GFP_KERNEL, out) == -ESTALE);
	CHECK("batch_existing_survives", *(u64 *)out[1] == 123 && batch_destroyed == 1);
	rt_side_forget(p->original, a.id); rt_side_forget(p->original, b.id);
	CHECK("batch_all_lifetimes_freed", batch_created == batch_destroyed);
}

static void init_original(struct original *p, u64 value)
{
	memset(p, 0, sizeof(*p));
	spin_lock_init(&p->lock);
	refcount_set(&p->refs, 1);
	INIT_LIST_HEAD(&p->node);
	p->value = value;
}
/* Existing original data and protocol state stay at their original addresses. */
BODY static u64 old_step(struct original *p, u64 step)
{
	p->value += step;
	return p->value;
}
BODY static u64 first_step(struct side *s, u64 step)
{
	s->original->value += step;
	s->added += step * 2;
	++s->calls;
	return s->original->value + s->added;
}
BODY static u64 next_step(struct side *s, u64 step)
{
	s->original->value += step;
	s->added += step * 3;
	++s->calls;
	return s->original->value + s->added;
}
/* Native owner hooks: existing exclusion and complete alias/operation drain
 * are supplied here, not inferred by the helper or the version token. */
static int first_access(struct owner *p, u64 defaults)
{
	void *data;
	int error;

	if (p->active)
		return -EBUSY;
	++first_calls;
	error = rt_side_first(p->original, &layout, GFP_KERNEL, &defaults, &data);
	if (!error)
		p->cached = data;
	return error;
}
static int forget(struct owner *p)
{
	if (p->active)
		return -EBUSY;
	p->cached = NULL;
	rt_side_forget(p->original, FIELD_ID);
	rt_side_forget(p->original, OTHER_ID);
	return 0;
}

static DECLARE_COMPLETION(entered);
static DECLARE_COMPLETION(released);
static DECLARE_COMPLETION(finished);
static int hold_thread(void *opaque)
{
	struct owner *p = opaque;
	struct side *cached = p->cached;
	complete(&entered);
	wait_for_completion(&released);
	first_step(cached, 5);
	mutex_lock(&owner_lock);
	--p->active;
	mutex_unlock(&owner_lock);
	complete(&finished);
	return 0;
}

static void exercise(void)
{
	u64 defaults = 11;
	struct owner *p = &owners[0];
	void *data = (void *)1;
	unsigned int calls;
	struct rt_side_layout changed = layout;
	struct rt_side_layout other = { .id = OTHER_ID, .version = 22, .bytes = 16 };

	for (unsigned int i = 0; i < COUNT; ++i) {
		owners[i].original = kzalloc(sizeof(struct original), GFP_KERNEL);
		if (!owners[i].original) { CHECK("owner_allocate", false); return; }
		owners[i].alias = owners[i].original;
		init_original(owners[i].original, 10 + i);
		old_step(owners[i].alias, 3);
	}
	CHECK("no_eager_side_allocation", !created && !destroyed);
	CHECK("first_access", !first_access(p, defaults));
	if (!p->cached) return;
	CHECK("first_defaults", p->cached->added == 11 && !p->cached->calls);
	CHECK("original_in_place", p->cached->original == p->alias && p->alias->value == 13);
	for (unsigned int i = 1; i < COUNT; ++i)
		CHECK("only_requested_object", !klp_shadow_get(owners[i].original, FIELD_ID));
	calls = first_calls;
	CHECK("ordinary_first", first_step(p->cached, 2) == 30);
	CHECK("ordinary_next", next_step(p->cached, 4) == 46);
	CHECK("ordinary_no_first_access", first_calls == calls && created == 1);
	struct side *cached = p->cached;
	CHECK("compatible_reuse", !first_access(p, 999) && p->cached == cached);
	CHECK("current_added_state", cached->added == 27 && cached->calls == 2 && created == 1);
	batch_exercise(p);
	changed.bytes += 8;
	CHECK("changed_size_refused", rt_side_first(p->original, &changed, GFP_KERNEL, &defaults, &data) == -ESTALE);
	CHECK("refusal_keeps_cache", data == (void *)1 && p->cached == cached && cached->added == 27);
	changed = layout; ++changed.version;
	CHECK("changed_layout_refused", rt_side_first(p->original, &changed, GFP_KERNEL, &defaults, &data) == -ESTALE);
	changed.bytes = KMALLOC_MAX_SIZE;
	CHECK("oversize_refused", rt_side_first(p->original, &changed, GFP_KERNEL, &defaults, &data) == -E2BIG);
	CHECK("bad_arguments", rt_side_first(NULL, &layout, GFP_KERNEL, &defaults, &data) == -EINVAL);
	CHECK("no_failed_output", data == (void *)1);
	CHECK("second_group", !rt_side_first(p->original, &other, GFP_KERNEL, NULL, &data));
	CHECK("second_group_zeroed", data != cached && !((u64 *)data)[0] && !((u64 *)data)[1]);
	((u64 *)data)[1] = 44;
	CHECK("second_group_reuse", !rt_side_first(p->original, &other, GFP_KERNEL, NULL, &data) && ((u64 *)data)[1] == 44);
	rt_side_forget(p->original, OTHER_ID);
	CHECK("independent_group_free", !klp_shadow_get(p->original, OTHER_ID) && cached->added == 27);

	p = &owners[1]; defaults = U64_MAX; data = (void *)1;
	CHECK("constructor_failure", rt_side_first(p->original, &layout, GFP_KERNEL, &defaults, &data) == -ECANCELED);
	CHECK("failure_unpublished", data == (void *)1 && !klp_shadow_get(p->original, FIELD_ID) && created == 1 && !destroyed);
	CHECK("constructor_retry", !first_access(p, 31));
	if (!p->cached) return;
	CHECK("retry_original_unchanged", p->original->value == 14 && p->cached->added == 31);

	mutex_lock(&owner_lock);
	++p->active;
	struct task_struct *task = kthread_run(hold_thread, p, "object_side_hold");
	if (IS_ERR(task)) {
		--p->active; mutex_unlock(&owner_lock); CHECK("holder_start", false); return;
	}
	get_task_struct(task);
	wait_for_completion(&entered);
	CHECK("held_first_refused", first_access(p, 999) == -EBUSY);
	CHECK("held_free_refused", forget(p) == -EBUSY && p->cached && !destroyed);
	complete(&released);
	mutex_unlock(&owner_lock);
	wait_for_completion(&finished);
	kthread_stop_put(task);
	CHECK("held_current_state", p->original->value == 19 && p->cached->added == 41 && p->cached->calls == 1);

	/* The allocator keeps this pool slot; destroy its old logical lifetime
	 * before constructing another object at the same address. */
	struct original *address = p->original;
	CHECK("lifetime_end", !forget(p));
	CHECK("lifetime_unpublished", !p->cached && !klp_shadow_get(address, FIELD_ID) && destroyed == 1);
	init_original(address, 100);
	CHECK("address_reuse", !first_access(p, 99) && p->cached->original == address);
	CHECK("fresh_lifetime_defaults", p->cached->added == 99 && !p->cached->calls && p->original->value == 100);
	CHECK("fresh_lifetime_step", next_step(p->cached, 1) == 203);

	for (unsigned int i = 2; i < COUNT; ++i) {
		p = &owners[i];
		CHECK("population_first", !first_access(p, i));
		if (!p->cached) continue;
		CHECK("population_method", first_step(p->cached, 7) == 34 + 2 * i);
		CHECK("population_alias", p->cached->original == p->alias && p->alias->value == 20 + i);
	}
	for (unsigned int i = 0; i < COUNT; ++i) {
		p = &owners[i];
		CHECK("protocol_in_place", p->original == p->alias && refcount_read(&p->original->refs) == 1 && list_empty(&p->original->node));
		bool locked = spin_trylock(&p->original->lock);
		CHECK("original_lock_intact", locked);
		if (locked) spin_unlock(&p->original->lock);
		CHECK("free_side_with_object", !forget(p));
		CHECK("no_side_after_free", !klp_shadow_get(p->original, FIELD_ID) && !klp_shadow_get(p->original, OTHER_ID));
		kfree(p->original); p->original = p->alias = NULL;
	}
	CHECK("one_destructor_per_lifetime", created == COUNT + 1 && created == destroyed);
}

static ssize_t read_results(struct file *file, char __user *buffer, size_t bytes, loff_t *offset)
{
	return simple_read_from_buffer(buffer, bytes, offset, results, used);
}
static const struct proc_ops operations = { .proc_read = read_results };
static void cleanup(void)
{
	for (unsigned int i = 0; i < COUNT; ++i) if (owners[i].original) {
		forget(&owners[i]); kfree(owners[i].original); owners[i].original = NULL;
	}
}
static int __init start(void)
{
	exercise();
	cleanup();
	if (failures) return -EUCLEAN;
	return proc_create("object_side_checks", 0400, NULL, &operations) ? 0 : -ENOMEM;
}
static void __exit finish(void) { remove_proc_entry("object_side_checks", NULL); }
module_init(start); module_exit(finish); MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Native owned-object first-use side-field lifetime diagnostic");
