/* SPDX-License-Identifier: GPL-2.0 */
#ifndef EBPFOS_MIGRATE_GRAPH_H
#define EBPFOS_MIGRATE_GRAPH_H
#include "schema.h"

struct gm_arena {
	unsigned char *base;
	unsigned int capacity, used;
	unsigned int origin; /* absolute offset of base in the BPF arena */
};

struct gm_ops {
	/* The caller pins foreign objects for the complete export/import. */
	unsigned long long (*to_handle)(const void *pointer, void *opaque);
	void *(*from_handle)(unsigned long long handle, void *opaque);
	void *(*alloc)(unsigned int size, void *opaque);
	void (*release)(void *pointer, void *opaque);
	void (*init_lock)(void *pointer, const char *name, void *opaque);
	void *opaque;
};

int gm_export(const struct gm_type *types, unsigned int ntypes,
		      unsigned int root_type, const void *root,
		      struct gm_arena *arena, const struct gm_ops *ops,
		      unsigned int *root_offset);
int gm_import(const struct gm_type *types, unsigned int ntypes,
		      unsigned int root_type, const struct gm_arena *arena,
		      unsigned int root_offset, const struct gm_ops *ops,
		      void **root);
void gm_free_import(const struct gm_type *types, unsigned int ntypes,
		    unsigned int root_type, void *root, const struct gm_ops *ops);
#endif
