// SPDX-License-Identifier: MIT
#define _GNU_SOURCE
#include "pipe-state.h"
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

/* Caller must have quiesced writers/readers. BTF probe supplies the ring's
 * reader/writer metadata; tee obtains its ordered bytes without consuming it. */
int e3_export_linux_pipe(int read_fd, uint32_t readers, uint32_t writers,
			 struct ebpfos_e3_pipe_state *state)
{
	int staging[2] = {-1, -1}, available, capacity, saved;
	ssize_t copied;
	size_t done = 0;

	if (!state || read_fd < 0 || ioctl(read_fd, FIONREAD, &available) ||
	    available < 0 || (unsigned)available > EBPFOS_E3_PIPE_MAX_BYTES) {
		errno = EINVAL;
		return -1;
	}
	capacity = fcntl(read_fd, F_GETPIPE_SZ);
	if (capacity < 0 || (unsigned)capacity > EBPFOS_E3_PIPE_MAX_BYTES) {
		errno = EOVERFLOW;
		return -1;
	}
	memset(state, 0, sizeof(*state));
	state->version = EBPFOS_E3_PIPE_STATE_VERSION;
	state->capacity = capacity;
	state->length = available;
	state->readers = readers;
	state->writers = writers;
	if (!available)
		return 0;
	if (pipe(staging))
		return -1;
	if (fcntl(staging[1], F_SETPIPE_SZ, capacity) < available)
		goto fail;
	copied = tee(read_fd, staging[1], available, SPLICE_F_NONBLOCK);
	if (copied != available) {
		errno = copied < 0 ? errno : EAGAIN;
		goto fail;
	}
	while (done < (size_t)available) {
		ssize_t got = read(staging[0], state->bytes + done,
				   (size_t)available - done);
		if (got <= 0) {
			errno = got ? errno : EIO;
			goto fail;
		}
		done += got;
	}
	close(staging[0]); close(staging[1]);
	return 0;
fail:
	saved = errno;
	close(staging[0]); close(staging[1]);
	errno = saved;
	return -1;
}
