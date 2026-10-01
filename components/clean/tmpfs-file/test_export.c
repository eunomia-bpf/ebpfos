// SPDX-License-Identifier: MIT
#define _GNU_SOURCE
#include "export_import.h"
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

int main(void)
{
	struct ebpfos_tmpfs_state *state = calloc(1, sizeof(*state));
	const char contents[] = "EBPFOS\n";
	int fd = memfd_create("tmpfs-export", 0);

	assert(state && fd >= 0);
	assert(write(fd, contents, sizeof(contents) - 1) == sizeof(contents) - 1);
	assert(lseek(fd, 3, SEEK_SET) == 3);
	assert(!ebpfos_tmpfs_snapshot_linux_fd(fd, state));
	assert(lseek(fd, 0, SEEK_CUR) == 3);
	assert(state->size == sizeof(contents) - 1);
	assert(!memcmp(state->bytes, contents, sizeof(contents) - 1));
	assert(!ftruncate(fd, EBPFOS_TMPFS_CAPACITY + 1));
	assert(ebpfos_tmpfs_snapshot_linux_fd(fd, state) == -1 && errno == EFBIG);
	close(fd);
	free(state);
	return 0;
}
