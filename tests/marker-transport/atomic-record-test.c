// SPDX-License-Identifier: MIT
#define _GNU_SOURCE
#include "ebpfos-marker.h"

#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>

static const char noise[] =
	"[  138.577982] unrelated kernel printk record\n";
static unsigned int wrapped_writes;

ssize_t __wrap_write(int fd, const void *buffer, size_t size)
{
	ssize_t written;

	wrapped_writes++;
	written = syscall(SYS_write, fd, noise, sizeof(noise) - 1);
	if (written != (ssize_t)(sizeof(noise) - 1))
		return -1;
	return syscall(SYS_write, fd, buffer, size);
}

int main(void)
{
	static const char marker[] =
		"EBPFOS_SPLIT_PAIR_PUBLISH_PASS implementation=5 "
		"reader=7 writer=8 epoch=3\n";
	char expected[sizeof(noise) + sizeof(marker)];
	char observed[sizeof(expected)] = {};
	size_t offset = 0;
	int pipe_fd[2];

	if (pipe(pipe_fd))
		return 1;
	if (ebpfos_write_atomic_record(pipe_fd[1], marker,
				       sizeof(marker) - 1))
		return 2;
	if (close(pipe_fd[1]))
		return 3;
	while (offset < sizeof(observed)) {
		ssize_t size = syscall(SYS_read, pipe_fd[0], observed + offset,
				       sizeof(observed) - offset);

		if (size < 0)
			return 4;
		if (!size)
			break;
		offset += (size_t)size;
	}
	if (close(pipe_fd[0]))
		return 5;
	memcpy(expected, noise, sizeof(noise) - 1);
	memcpy(expected + sizeof(noise) - 1, marker, sizeof(marker) - 1);
	if (wrapped_writes != 1 ||
	    offset != sizeof(noise) + sizeof(marker) - 2 ||
	    memcmp(observed, expected, offset))
		return 6;
	puts("EBPFOS_MARKER_TRANSPORT_PASS writes=1 injected_records=1 "
	     "marker=INTACT");
	return 0;
}
