/* SPDX-License-Identifier: GPL-2.0 */
#include "graph.h"
#ifdef __KERNEL__
#include <linux/errno.h>
#include <linux/string.h>
#include <linux/xarray.h>
#else
#include <errno.h>
#include <string.h>
#endif

struct gm_walk {
	const struct gm_type *types;
	unsigned int ntypes;
	struct gm_arena *arena;
	const struct gm_ops *ops;
	struct {
		const void *native;
		void *clone;
		unsigned int arena_offset, type_id, count;
	} seen[32];
	unsigned int nseen;
};

struct gm_xa_entry {
	unsigned long long index, handle;
};

static unsigned long long read_slot(const void *p, unsigned int size)
{
	unsigned long long v = 0;
	memcpy(&v, p, size);
	return v;
}

static void write_slot(void *p, unsigned int size, unsigned long long v)
{
	memcpy(p, &v, size);
}

static int reserve(struct gm_arena *a, unsigned int size, unsigned int *offset)
{
	unsigned int start = (a->used + 7) & ~7u;
	if (start < a->used || size > a->capacity || start > a->capacity - size)
		return -ENOSPC;
	*offset = start;
	a->used = start + size;
	memset(a->base + start, 0, size);
	return 0;
}

static int relative(const struct gm_arena *arena, unsigned long long absolute,
		    unsigned int size, unsigned int *offset)
{
	if (arena->used > arena->capacity || absolute < arena->origin ||
	    absolute - arena->origin > arena->used ||
	    size > arena->used - (absolute - arena->origin))
		return -EINVAL;
	*offset = absolute - arena->origin;
	return 0;
}

static int remember(struct gm_walk *w, const void *native, void *clone,
		    unsigned int arena_offset, unsigned int type_id,
		    unsigned int count)
{
	if (w->nseen == 32) return -E2BIG;
	w->seen[w->nseen].native = native;
	w->seen[w->nseen].clone = clone;
	w->seen[w->nseen].arena_offset = arena_offset;
	w->seen[w->nseen].type_id = type_id;
	w->seen[w->nseen++].count = count;
	return 0;
}

static int walk(struct gm_walk *w, const struct gm_type *type,
		const unsigned char *src, unsigned char *dst, int importing,
		unsigned int depth)
{
	unsigned int i;
	if (depth > 16) return -E2BIG;
	for (i = 0; i < type->nfields; i++) {
		const struct gm_field *f = &type->fields[i];
		const unsigned char *s;
		unsigned char *d;
		unsigned long long v;
		unsigned int count = 1, bytes, offset, j, src_size, dst_size;
		unsigned int src_off, dst_off, src_count_off, src_count_size;
		const struct gm_type *child;
		const unsigned char *array_src;
		unsigned char *array_dst;
		int rc;
		if (f->offset > type->size || f->size > type->size - f->offset ||
		    f->arena_offset > type->arena_size ||
		    f->arena_size > type->arena_size - f->arena_offset ||
		    f->count_offset > type->size ||
		    f->count_size > type->size - f->count_offset ||
		    f->arena_count_offset > type->arena_size ||
		    f->arena_count_size > type->arena_size - f->arena_count_offset)
			return -EINVAL;
		src_off = importing ? f->arena_offset : f->offset;
		dst_off = importing ? f->offset : f->arena_offset;
		src_size = importing ? f->arena_size : f->size;
		dst_size = importing ? f->size : f->arena_size;
		src_count_off = importing ? f->arena_count_offset : f->count_offset;
		src_count_size = importing ? f->arena_count_size : f->count_size;
		s = src + src_off;
		d = dst + dst_off;
		switch (f->kind) {
		case GM_SCALAR:
			if (src_size != dst_size) return -EOPNOTSUPP;
			memcpy(d, s, src_size);
			break;
		case GM_FOREIGN:
			if (src_size != sizeof(void *) || dst_size != sizeof(void *))
				return -EINVAL;
			v = read_slot(s, src_size);
			if (!v) break;
			if (importing) {
				void *p = w->ops->from_handle(v, w->ops->opaque);
				if (!p) return -ENOENT;
				write_slot(d, dst_size, (unsigned long)p);
			} else {
				v = w->ops->to_handle((void *)(unsigned long)v,
							w->ops->opaque);
				if (!v) return -ENOENT;
				write_slot(d, dst_size, v);
			}
			break;
		case GM_LOCK:
			if (importing) {
				if (!w->ops->init_lock) return -EINVAL;
				v = read_slot(s, src_size < 8 ? src_size : 8);
				if (v && !w->ops->from_handle(v, w->ops->opaque))
					return -ENOENT;
				w->ops->init_lock(d, f->name, w->ops->opaque);
			} else {
				v = w->ops->to_handle(s, w->ops->opaque);
				if (!v || (dst_size < 8 && v > 0xffffffffULL))
					return -EOVERFLOW;
				write_slot(d, dst_size < 8 ? dst_size : 8, v);
			}
			break;
		case GM_LINK:
			if (importing && dst_size == 2 * sizeof(void *)) {
				write_slot(d, sizeof(void *), (unsigned long)d);
				write_slot(d + sizeof(void *), sizeof(void *),
					   (unsigned long)d);
			}
			break;
		case GM_REF:
			break; /* kernel-side lifetime pin; never copied to arena */
		case GM_ZERO: {
			unsigned int k;
			for (k = 0; k < src_size; k++)
				if (s[k]) return -EOPNOTSUPP;
			break;
		}
		case GM_XARRAY:
#ifdef __KERNEL__
			if (f->size != sizeof(struct xarray) ||
			    f->arena_size < 16) return -EINVAL;
			if (importing) {
				unsigned int k;
				const struct gm_xa_entry *entries;
				struct xarray *xa = (struct xarray *)d;
				offset = (unsigned int)read_slot(s, 8);
				count = (unsigned int)read_slot(s + 8, 8);
				if (read_slot(s, 8) != offset ||
				    read_slot(s + 8, 8) != count || count > 4096 ||
				    (count && relative(w->arena, offset,
					 count * sizeof(*entries), &offset)))
					return -EINVAL;
				xa_init(xa);
				entries = (const void *)(w->arena->base + offset);
				for (k = 0; k < count; k++) {
					void *p = w->ops->from_handle(entries[k].handle,
								     w->ops->opaque);
					if (!p || xa_err(xa_store(xa, entries[k].index,
							       p, GFP_KERNEL))) return -EINVAL;
				}
			} else {
				struct xarray *xa = (struct xarray *)s;
				struct gm_xa_entry *entries;
				unsigned long index;
				void *entry;
				unsigned int expected;
				count = 0;
				xa_for_each(xa, index, entry) {
					if (xa_is_value(entry) || xa_is_internal(entry) ||
					    ++count > 4096) return -EOPNOTSUPP;
				}
				if (!count) break;
				expected = count;
				rc = reserve(w->arena, count * sizeof(*entries), &offset);
				if (rc) return rc;
				write_slot(d, 8, w->arena->origin + offset);
				write_slot(d + 8, 8, count);
				entries = (void *)(w->arena->base + offset);
				count = 0;
				xa_for_each(xa, index, entry) {
					if (count == expected || xa_is_value(entry) ||
					    xa_is_internal(entry)) return -EAGAIN;
					v = w->ops->to_handle(entry, w->ops->opaque);
					if (!v) return -ENOENT;
					entries[count++] = (struct gm_xa_entry){index, v};
				}
				if (count != expected) return -EAGAIN;
			}
#else
			return -EOPNOTSUPP;
#endif
			break;
		case GM_UNSUPPORTED:
			return -EOPNOTSUPP;
		case GM_OWNED:
			if (f->child >= w->ntypes || src_size != sizeof(void *) ||
			    dst_size != sizeof(void *))
				return -EINVAL;
			v = read_slot(s, src_size);
			if (!v) break;
			child = &w->types[f->child];
			if (src_count_size)
				count = (unsigned int)read_slot(src + src_count_off,
							src_count_size);
			if (!count || count > 4096 || !child->size ||
			    !child->arena_size ||
			    child->arena_size > w->arena->capacity / count)
				return -E2BIG;
			for (j = 0; j < w->nseen; j++)
				if ((!importing && w->seen[j].native ==
				     (void *)(unsigned long)v) ||
				    (importing && w->seen[j].arena_offset == v)) {
					if (w->seen[j].type_id != f->child ||
					    w->seen[j].count != count) return -EINVAL;
					write_slot(d, dst_size, importing ?
						   (unsigned long)w->seen[j].clone :
						   w->seen[j].arena_offset);
					break;
				}
			if (j < w->nseen) break;
			bytes = child->arena_size * count;
			if (importing) {
				if (relative(w->arena, v, bytes, &offset))
					return -EINVAL;
				array_src = w->arena->base + offset;
				array_dst = w->ops->alloc(child->size * count,
							w->ops->opaque);
				if (!array_dst) return -ENOMEM;
				memset(array_dst, 0, child->size * count);
				write_slot(d, dst_size, (unsigned long)array_dst);
			} else {
				array_src = (void *)(unsigned long)v;
				rc = reserve(w->arena, bytes, &offset);
				if (rc) return rc;
				array_dst = w->arena->base + offset;
				write_slot(d, dst_size, w->arena->origin + offset);
			}
			rc = remember(w, importing ? NULL : array_src,
				      importing ? array_dst : NULL,
				      importing ? v : w->arena->origin + offset,
				      f->child, count);
			if (rc) return rc;
			for (j = 0; j < count; j++) {
				rc = walk(w, child,
					  array_src + j * (importing ? child->arena_size : child->size),
					  array_dst + j * (importing ? child->size : child->arena_size),
					  importing, depth + 1);
				if (rc) return rc;
			}
			break;
		}
	}
	return 0;
}

int gm_export(const struct gm_type *types, unsigned int ntypes,
		      unsigned int root_type, const void *root,
		      struct gm_arena *arena, const struct gm_ops *ops,
		      unsigned int *root_offset)
{
	struct gm_walk w = {types, ntypes, arena, ops};
	unsigned int local;
	int rc;
	if (!types || root_type >= ntypes || !root || !arena || !arena->base ||
	    !ops || !ops->to_handle || !root_offset ||
	    arena->origin > ~0u - arena->capacity) return -EINVAL;
	if (!arena->used) arena->used = 8; /* zero is a null owned pointer */
	rc = reserve(arena, types[root_type].arena_size, &local);
	if (rc) return rc;
	*root_offset = arena->origin + local;
	rc = remember(&w, root, NULL, *root_offset, root_type, 1);
	if (rc) return rc;
	return walk(&w, &types[root_type], root,
		    arena->base + local, 0, 0);
}

int gm_import(const struct gm_type *types, unsigned int ntypes,
		      unsigned int root_type, const struct gm_arena *arena,
		      unsigned int root_offset, const struct gm_ops *ops,
		      void **root)
{
	struct gm_walk w = {types, ntypes, (struct gm_arena *)arena, ops};
	unsigned int local;
	int rc;
	if (!types || root_type >= ntypes || !arena || !arena->base ||
	    !root_offset || !ops || !ops->alloc || !ops->release ||
	    !ops->from_handle || !root ||
	    relative(arena, root_offset, types[root_type].arena_size, &local))
		return -EINVAL;
	*root = ops->alloc(types[root_type].size, ops->opaque);
	if (!*root) return -ENOMEM;
	memset(*root, 0, types[root_type].size);
	rc = remember(&w, NULL, *root, root_offset, root_type, 1);
	if (rc) { ops->release(*root, ops->opaque); *root = NULL; return rc; }
	rc = walk(&w, &types[root_type], arena->base + local,
		  *root, 1, 0);
	if (!rc) return 0;
	gm_free_import(types, ntypes, root_type, *root, ops);
	*root = NULL;
	return rc;
}

static void free_import_one(const struct gm_type *types, unsigned int ntypes,
			    unsigned int type_id, void *base, unsigned int count,
			    const struct gm_ops *ops, void **seen,
			    unsigned int *nseen, unsigned int depth)
{
	const struct gm_type *type;
	unsigned int i, j;
	if (!base || type_id >= ntypes || depth > 16 || count > 4096)
		return;
	for (i = 0; i < *nseen; i++)
		if (seen[i] == base) return;
	if (*nseen == 32) return;
	seen[(*nseen)++] = base;
	type = &types[type_id];
	for (j = 0; j < count; j++) {
		unsigned char *object = (unsigned char *)base + j * type->size;
		for (i = 0; i < type->nfields; i++) {
			const struct gm_field *f = &type->fields[i];
			if (f->kind == GM_OWNED) {
				void *p = (void *)(unsigned long)read_slot(
						object + f->offset, f->size);
				unsigned int children = 1;
				if (f->count_size)
					children = (unsigned int)read_slot(
						object + f->count_offset,
						f->count_size);
				free_import_one(types, ntypes, f->child, p,
						children, ops, seen, nseen,
						depth + 1);
			} else if (f->kind == GM_XARRAY) {
#ifdef __KERNEL__
				xa_destroy((struct xarray *)(object + f->offset));
#endif
			}
		}
	}
	ops->release(base, ops->opaque);
}

void gm_free_import(const struct gm_type *types, unsigned int ntypes,
		    unsigned int root_type, void *root, const struct gm_ops *ops)
{
	void *seen[32];
	unsigned int nseen = 0;
	if (!types || !ops || !ops->release) return;
	free_import_one(types, ntypes, root_type, root, 1, ops, seen,
			&nseen, 0);
}
