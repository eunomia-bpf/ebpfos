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

static int check_marker(const char *marker)
{
	char expected[512];
	char observed[512] = {};
	size_t marker_size = strlen(marker);
	size_t offset = 0;
	unsigned int writes_before = wrapped_writes;
	int pipe_fd[2];

	if (pipe(pipe_fd))
		return 1;
	if (sizeof(noise) - 1 + marker_size > sizeof(expected))
		return 2;
	if (ebpfos_write_atomic_record(pipe_fd[1], marker, marker_size))
		return 3;
	if (close(pipe_fd[1]))
		return 4;
	while (offset < sizeof(observed)) {
		ssize_t size = syscall(SYS_read, pipe_fd[0], observed + offset,
				       sizeof(observed) - offset);

		if (size < 0)
			return 5;
		if (!size)
			break;
		offset += (size_t)size;
	}
	if (close(pipe_fd[0]))
		return 6;
	memcpy(expected, noise, sizeof(noise) - 1);
	memcpy(expected + sizeof(noise) - 1, marker, marker_size);
	if (wrapped_writes != writes_before + 1 ||
	    offset != sizeof(noise) - 1 + marker_size ||
	    memcmp(observed, expected, offset))
		return 7;
	return 0;
}

int main(void)
{
	static const char split_marker[] =
		"EBPFOS_SPLIT_PAIR_PUBLISH_PASS implementation=5 "
		"reader=7 writer=8 epoch=3\n";
	static const char executor_boundary[] =
		"EBPFOS_EXECUTOR_ROOT_BOUNDARY roles_closed=0 "
		"hardware_root_claim=NOT_MADE syscall_or_device_policy=NATIVE_NONE "
		"admission=SIGNED portal_context=SLEEPABLE_ONLY "
		"atomic_irq_coverage=NOT_MADE\n";
	static const char component_load[] =
		"EBPFOS_OBJECT_COMPONENT_LOAD_PASS "
		"carrier=BPF_PROG_TYPE_RAW_TRACEPOINT attach=NONE "
		"sections=component/ebpfos_cell_v1,component/ebpfos_cell_v2,"
		"component/ebpfos_cell_fault fds=6,7,8\n";

	if (check_marker(split_marker) || check_marker(executor_boundary) ||
	    check_marker(component_load))
		return 1;
	printf("EBPFOS_MARKER_TRANSPORT_PASS writes=%u injected_records=%u "
	       "markers=INTACT\n", wrapped_writes, wrapped_writes);
	return 0;
}
