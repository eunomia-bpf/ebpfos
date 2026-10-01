// SPDX-License-Identifier: MIT
/* Non-consuming Linux export and map import/export for a quiesced file. */
#define _GNU_SOURCE
#include "export_import.h"
#include <errno.h>
#include <linux/bpf.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>

static int valid(const struct ebpfos_tmpfs_state *state)
{
	return state->magic == EBPFOS_TMPFS_MAGIC &&
		state->version == EBPFOS_TMPFS_VERSION &&
		state->size <= EBPFOS_TMPFS_CAPACITY;
}

int ebpfos_tmpfs_snapshot_linux_fd(int fd, struct ebpfos_tmpfs_state *out)
{
	struct stat info;
	size_t done = 0;

	if (!out) {
		errno = EINVAL;
		return -1;
	}
	if (fstat(fd, &info))
		return -1;
	if (!S_ISREG(info.st_mode) || info.st_size < 0 ||
	    info.st_size > EBPFOS_TMPFS_CAPACITY) {
		errno = EFBIG;
		return -1;
	}
	memset(out, 0, sizeof(*out));
	out->magic = EBPFOS_TMPFS_MAGIC;
	out->version = EBPFOS_TMPFS_VERSION;
	out->size = info.st_size;
	while (done < out->size) {
		ssize_t got = pread(fd, out->bytes + done, out->size - done, done);

		if (got < 0 && errno == EINTR)
			continue;
		if (got < 0)
			return -1;
		if (!got) {
			errno = EIO;
			return -1;
		}
		done += got;
	}
	return 0;
}

int ebpfos_tmpfs_import_map(int map_fd, const struct ebpfos_tmpfs_state *state)
{
	union bpf_attr attr = {};
	uint32_t key = 0;

	if (!state || !valid(state)) {
		errno = EINVAL;
		return -1;
	}
	attr.map_fd = map_fd;
	attr.key = (uintptr_t)&key;
	attr.value = (uintptr_t)state;
	attr.flags = BPF_ANY;
	return syscall(SYS_bpf, BPF_MAP_UPDATE_ELEM, &attr, sizeof(attr));
}

int ebpfos_tmpfs_export_map(int map_fd, struct ebpfos_tmpfs_state *out)
{
	union bpf_attr attr = {};
	uint32_t key = 0;

	if (!out) {
		errno = EINVAL;
		return -1;
	}
	attr.map_fd = map_fd;
	attr.key = (uintptr_t)&key;
	attr.value = (uintptr_t)out;
	if (syscall(SYS_bpf, BPF_MAP_LOOKUP_ELEM, &attr, sizeof(attr)))
		return -1;
	if (!valid(out)) {
		errno = EPROTO;
		return -1;
	}
	return 0;
}
