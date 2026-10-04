/* SPDX-License-Identifier: GPL-2.0 */
#ifndef EBPFOS_MIGRATE_RELAYOUT_H
#define EBPFOS_MIGRATE_RELAYOUT_H
#include "graph.h"
#ifdef __KERNEL__
#include <linux/types.h>
#else
#include <stddef.h>
#endif

struct gm_owned_relayout {
	unsigned int old_offset, new_offset, count, migrated;
	unsigned int old_size, pointer_offset, used;
};

typedef int (*gm_migrate_one)(const void *source, size_t source_size,
			      void *target, size_t target_size);

/* Build a separate candidate graph. A failed migration is never published. */
int gm_relayout_owned(const struct gm_type *types, unsigned int ntypes,
		      const char *root_name, const char *child_name,
		      const struct gm_arena *source, unsigned int root_offset,
		      struct gm_arena *target, unsigned int new_size,
		      gm_migrate_one migrate, struct gm_owned_relayout *result);
#endif
