/* SPDX-License-Identifier: GPL-2.0 */
#include "relayout.h"
#ifdef __KERNEL__
#include <linux/errno.h>
#include <linux/string.h>
#else
#include <errno.h>
#include <string.h>
#endif

static unsigned long long slot(const unsigned char *data, unsigned int size)
{
	unsigned long long value = 0;
	memcpy(&value, data, size);
	return value;
}

int gm_relayout_owned(const struct gm_type *types, unsigned int ntypes,
		      const char *root_name, const char *child_name,
		      const struct gm_arena *source, unsigned int root_offset,
		      struct gm_arena *target, unsigned int new_size,
		      gm_migrate_one migrate, struct gm_owned_relayout *result)
{
	const struct gm_type *root = NULL, *child = NULL;
	const struct gm_field *owned = NULL;
	unsigned long long absolute, count;
	unsigned int root_local, old_local, new_local, i;
	unsigned long src_addr, dst_addr;
	int rc;

	if (!types || !root_name || !child_name || !source || !target ||
	    !source->base || !target->base || !migrate || !result ||
	    !new_size || source->used > source->capacity ||
	    source->origin != target->origin || target->used ||
	    source->used > target->capacity ||
	    source->origin > ~0u - source->capacity ||
	    target->origin > ~0u - target->capacity)
		return -EINVAL;
	memset(result, 0, sizeof(*result));
	for (i = 0; i < ntypes; i++) {
		if (!strcmp(types[i].name, root_name)) {
			if (root) return -EINVAL;
			root = &types[i];
		}
		if (!strcmp(types[i].name, child_name)) {
			if (child) return -EINVAL;
			child = &types[i];
		}
	}
	if (!root || !child || !child->arena_size ||
	    root_offset < source->origin) return -EINVAL;
	root_local = root_offset - source->origin;
	if (root_local > source->used ||
	    root->arena_size > source->used - root_local) return -EINVAL;
	for (i = 0; i < root->nfields; i++) {
		const struct gm_field *field = &root->fields[i];
		if (field->kind != GM_OWNED || field->child >= ntypes ||
		    &types[field->child] != child) continue;
		if (owned) return -EINVAL;
		owned = field;
	}
	if (!owned || root->arena_size < 8 || owned->arena_size != 8 ||
	    !owned->arena_count_size || owned->arena_count_size > 8 ||
	    owned->arena_offset > root->arena_size - 8 ||
	    owned->arena_count_offset > root->arena_size ||
	    owned->arena_count_size > root->arena_size - owned->arena_count_offset)
		return -EINVAL;
	absolute = slot(source->base + root_local + owned->arena_offset, 8);
	count = slot(source->base + root_local + owned->arena_count_offset,
		     owned->arena_count_size);
	if (!absolute || absolute < source->origin ||
	    absolute - source->origin > source->used || !count || count > 4096 ||
	    child->arena_size > source->used / count ||
	    new_size > target->capacity / count) return -EINVAL;
	old_local = absolute - source->origin;
	if (child->arena_size * count > source->used - old_local ||
	    source->used > ~0u - 7) return -EINVAL;
	new_local = (source->used + 7) & ~7u;
	if (new_local > target->capacity ||
	    new_size * count > target->capacity - new_local) return -ENOSPC;
	/* The candidate cannot overwrite source objects during a migration. */
	src_addr = (unsigned long)source->base;
	dst_addr = (unsigned long)target->base;
	if (src_addr > ~0ul - source->used ||
	    dst_addr > ~0ul - target->capacity ||
	    (src_addr < dst_addr + target->capacity &&
	     dst_addr < src_addr + source->used)) return -EINVAL;
	memcpy(target->base, source->base, source->used);
	for (i = 0; i < count; i++) {
		rc = migrate(source->base + old_local + i * child->arena_size,
			     child->arena_size,
			     target->base + new_local + i * new_size, new_size);
		if (rc) return rc;
		result->migrated++;
	}
	absolute = target->origin + new_local;
	memcpy(target->base + root_local + owned->arena_offset, &absolute, 8);
	result->old_offset = old_local;
	result->new_offset = new_local;
	result->count = count;
	result->old_size = child->arena_size;
	result->pointer_offset = root_local + owned->arena_offset;
	result->used = new_local + count * new_size;
	target->used = result->used;
	return 0;
}
