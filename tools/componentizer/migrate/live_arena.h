/* SPDX-License-Identifier: GPL-2.0 */
#ifndef EBPFOS_MIGRATE_LIVE_ARENA_H
#define EBPFOS_MIGRATE_LIVE_ARENA_H

#include <stdint.h>

struct gm_live_arena {
	int arena_fd, roots_fd;
	unsigned char *mapping;
	uint32_t bytes, next;
};

int gm_live_arena_open(struct gm_live_arena *live, uint32_t pages);
int gm_live_arena_reserve(struct gm_live_arena *live, uint32_t capacity,
			  uint32_t *origin);
int gm_live_arena_install(struct gm_live_arena *live, uint64_t handle,
			  uint32_t origin, const void *data, uint32_t used,
			  uint32_t root_offset);
int gm_live_arena_unmap(struct gm_live_arena *live);
void gm_live_arena_close(struct gm_live_arena *live);

#endif
