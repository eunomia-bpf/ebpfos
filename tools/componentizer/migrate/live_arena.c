/* SPDX-License-Identifier: GPL-2.0 */
#define _GNU_SOURCE
#include <errno.h>
#include <linux/bpf.h>
#include <stdint.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <unistd.h>
#include "live_arena.h"

#define GM_ARENA_BASE (1ULL << 44) /* Z's arena-root ABI */
#define GM_PAGE 4096U

static int bpf_call(int command, union bpf_attr *attr)
{
	return syscall(__NR_bpf, command, attr, sizeof(*attr));
}

void gm_live_arena_close(struct gm_live_arena *live)
{
	if (live->mapping) munmap(live->mapping, live->bytes);
	if (live->arena_fd >= 0) close(live->arena_fd);
	if (live->roots_fd >= 0) close(live->roots_fd);
	memset(live, 0, sizeof(*live));
	live->arena_fd = live->roots_fd = -1;
}

int gm_live_arena_open(struct gm_live_arena *live, uint32_t pages)
{
	union bpf_attr attr = {};
	void *mapping;

	memset(live, 0, sizeof(*live));
	live->arena_fd = live->roots_fd = -1;
	if (pages < 2 || pages > 1024) { errno = EINVAL; return -1; }
	live->bytes = pages * GM_PAGE;
	attr.map_type = BPF_MAP_TYPE_ARENA;
	attr.max_entries = pages;
	attr.map_flags = BPF_F_MMAPABLE;
	attr.map_extra = GM_ARENA_BASE;
	memcpy(attr.map_name, "gm_arena", sizeof("gm_arena"));
	live->arena_fd = bpf_call(BPF_MAP_CREATE, &attr);
	if (live->arena_fd < 0) goto fail;
	memset(&attr, 0, sizeof(attr));
	attr.map_type = BPF_MAP_TYPE_HASH;
	attr.key_size = sizeof(uint64_t);
	attr.value_size = sizeof(uint32_t);
	attr.max_entries = 1024;
	memcpy(attr.map_name, "gm_roots", sizeof("gm_roots"));
	live->roots_fd = bpf_call(BPF_MAP_CREATE, &attr);
	if (live->roots_fd < 0) goto fail;
	mapping = mmap((void *)GM_ARENA_BASE, live->bytes,
		       PROT_READ | PROT_WRITE, MAP_SHARED | MAP_FIXED_NOREPLACE,
		       live->arena_fd, 0);
	if (mapping == MAP_FAILED) goto fail;
	live->mapping = mapping;
	live->next = GM_PAGE; /* root offset zero means missing */
	return 0;
fail:
	{
		int saved = errno;
		gm_live_arena_close(live);
		errno = saved;
		return -1;
	}
}

int gm_live_arena_reserve(struct gm_live_arena *live, uint32_t capacity,
			  uint32_t *origin)
{
	uint32_t pages;

	if (!live->mapping || !origin || !capacity ||
	    capacity > live->bytes - live->next) {
		errno = ENOSPC;
		return -1;
	}
	pages = (capacity + GM_PAGE - 1) / GM_PAGE;
	if (pages > (live->bytes - live->next) / GM_PAGE) {
		errno = ENOSPC;
		return -1;
	}
	*origin = live->next;
	live->next += pages * GM_PAGE;
	return 0;
}

int gm_live_arena_install(struct gm_live_arena *live, uint64_t handle,
			  uint32_t origin, const void *data, uint32_t used,
			  uint32_t root_offset)
{
	union bpf_attr attr = {};

	if (!live->mapping || !handle || !data || !used ||
	    origin < GM_PAGE || origin >= live->next ||
	    used > live->next - origin || root_offset < origin ||
	    root_offset >= origin + used) {
		errno = EINVAL;
		return -1;
	}
	memcpy(live->mapping + origin, data, used);
	attr.map_fd = live->roots_fd;
	attr.key = (uintptr_t)&handle;
	attr.value = (uintptr_t)&root_offset;
	attr.flags = BPF_NOEXIST;
	return bpf_call(BPF_MAP_UPDATE_ELEM, &attr);
}

int gm_live_arena_unmap(struct gm_live_arena *live)
{
	if (!live->mapping) { errno = EINVAL; return -1; }
	if (munmap(live->mapping, live->bytes)) return -1;
	live->mapping = NULL;
	return 0;
}
