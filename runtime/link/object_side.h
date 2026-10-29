/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_OBJECT_SIDE_H
#define RT_OBJECT_SIDE_H

#include <linux/errno.h>
#include <linux/livepatch.h>
#include <linux/slab.h>

/* Native first-use/lifetime adapter, not an ordinary-call accessor. The owner
 * supplies a live original object, its existing exclusion, drained operations
 * and aliases, and a complete free hook. Cache the returned pointer only after
 * success; ordinary methods use it directly. Free the side state before the
 * original allocation can be reused, after draining every cached side pointer.
 *
 * Reserve id for this adapter within the object lifetime; do not mix raw
 * klp_shadow users into that group. version names its prepared BTF layout, shared
 * only by compatible versions; the link plan retains the complete BTF hashes.
 * Neither a token nor this helper proves layout compatibility or lifetime.
 * Payload alignment is at most that of unsigned long long. Constructors and
 * destructors run under the livepatch shadow spinlock and must not sleep. A
 * failed constructor must release its own partial resources and restore any
 * original/external state it touched. Return zero or a negative Linux errno.
 * Keep their module
 * code alive until every object using it has been freed. This adapter requires
 * CONFIG_LIVEPATCH; it uses the kernel's existing table, not a new registry.
 */
typedef int (*rt_side_init_fn)(void *object, void *data, void *context);
typedef void (*rt_side_destroy_fn)(void *object, void *data);

struct rt_side_layout {
	unsigned long id;
	unsigned long long version;
	size_t bytes;
	rt_side_init_fn init;
	rt_side_destroy_fn destroy;
};

struct rt_side_storage {
	size_t bytes;
	unsigned long long version;
	rt_side_destroy_fn destroy;
	unsigned long long data[];
};

struct rt_side_construction {
	const struct rt_side_layout *layout;
	void *context;
	int error;
};

static inline int rt_side_construct(void *object, void *shadow, void *opaque)
{
	struct rt_side_storage *storage = shadow;
	struct rt_side_construction *work = opaque;
	const struct rt_side_layout *layout = work->layout;
	int error = layout->init ? layout->init(object, storage->data, work->context) : 0;

	work->error = error;
	if (error)
		return error;
	storage->bytes = layout->bytes;
	storage->version = layout->version;
	storage->destroy = layout->destroy;
	return 0;
}

static inline void rt_side_destruct(void *object, void *shadow)
{
	struct rt_side_storage *storage = shadow;

	if (storage->destroy)
		storage->destroy(object, storage->data);
}

/* out is unchanged on every failure, including a failed first construction.
 * An existing group is never resized or reinitialized by this operation.
 * A representation/meaning change needs the owned migration epoch instead.
 */
static inline int rt_side_first(void *object, const struct rt_side_layout *layout,
				gfp_t flags, void *context, void **out)
{
	struct rt_side_construction work = { .layout = layout, .context = context };
	struct rt_side_storage *storage;

	if (!object || !layout || !out || !layout->bytes || !layout->version)
		return -EINVAL;
	/* Also bounds the sum passed to livepatch's internal allocation. */
	if (layout->bytes > KMALLOC_MAX_SIZE - sizeof(*storage))
		return -E2BIG;
	storage = klp_shadow_get_or_alloc(object, layout->id,
			sizeof(*storage) + layout->bytes, flags, rt_side_construct, &work);
	if (!storage)
		return work.error ? work.error : -ENOMEM;
	if (storage->bytes != layout->bytes || storage->version != layout->version)
		return -ESTALE;
	*out = storage->data;
	return 0;
}

static inline void rt_side_forget(void *object, unsigned long id)
{
	klp_shadow_free(object, id, rt_side_destruct);
}

struct rt_side_request {
	const struct rt_side_layout *layout;
	void *context;
};

struct rt_side_prepared {
	void *data;
	unsigned long id;
	bool created;
};

/* Prepare a complete added-field set at the same owner quiet boundary. On an
 * error, destroy newly created groups in reverse order, retain preexisting
 * groups and leave every out element unchanged. Repeated group IDs may share
 * one payload. Only after success may the owner publish these data pointers.
 * requests/out must have count live elements; constructors keep descriptors
 * and existing groups unchanged and undo their own external failure effects.
 */
static inline int rt_side_first_many(void *object,
		const struct rt_side_request *requests, size_t count, gfp_t flags,
		void **out)
{
	struct rt_side_prepared *prepared;
	size_t done;
	int error;

	if (!count)
		return 0;
	if (!object || !requests || !out)
		return -EINVAL;
	prepared = kcalloc(count, sizeof(*prepared), flags);
	if (!prepared)
		return -ENOMEM;
	for (done = 0; done < count; ++done) {
		const struct rt_side_layout *layout = requests[done].layout;

		if (!layout) { error = -EINVAL; goto undo; }
		prepared[done].id = layout->id;
		prepared[done].created = !klp_shadow_get(object, layout->id);
		error = rt_side_first(object, layout, flags, requests[done].context,
				&prepared[done].data);
		if (error)
			goto undo;
	}
	for (done = 0; done < count; ++done)
		out[done] = prepared[done].data;
	kfree(prepared);
	return 0;
undo:
	while (done) {
		--done;
		if (prepared[done].created)
			rt_side_forget(object, prepared[done].id);
	}
	kfree(prepared);
	return error;
}

#endif
