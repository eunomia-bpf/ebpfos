// SPDX-License-Identifier: GPL-2.0
/* Lane D pipe adapter for the routed E1 arena provider. */
#define _GNU_SOURCE
#include "execute.h"
#include "../../tools/difftest/adapter.h"
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <unistd.h>

struct e1_pipe_fds { int read_fd, write_fd; };

static void *open_pipe(void)
{
	static struct e1_pipe_fds state;
	int ends[2];

	if (e1_start(ends))
		return NULL;
	state.read_fd = ends[0];
	state.write_fd = ends[1];
	return &state;
}

static long write_pipe(void *opaque, const void *buf, size_t len)
{
	struct e1_pipe_fds *state = opaque;
	int flags, error;
	long result;

	if (state->write_fd < 0) { errno = EBADF; return -1; }
	flags = fcntl(state->write_fd, F_GETFL);
	if (flags >= 0)
		fcntl(state->write_fd, F_SETFL, flags & ~O_NONBLOCK);
	errno = 0;
	result = write(state->write_fd, buf, len);
	error = errno;
	if (flags >= 0)
		fcntl(state->write_fd, F_SETFL, flags);
	errno = error;
	return result;
}

static long read_pipe(void *opaque, void *buf, size_t len, int nonblock)
{
	struct e1_pipe_fds *state = opaque;
	int flags, error;
	long result;

	if (state->read_fd < 0) { errno = EBADF; return -1; }
	flags = fcntl(state->read_fd, F_GETFL);
	if (flags >= 0)
		fcntl(state->read_fd, F_SETFL,
		      nonblock ? flags | O_NONBLOCK : flags & ~O_NONBLOCK);
	errno = 0;
	result = read(state->read_fd, buf, len);
	error = errno;
	if (flags >= 0)
		fcntl(state->read_fd, F_SETFL, flags);
	errno = error;
	return result;
}

static int poll_pipe(void *opaque)
{
	struct e1_pipe_fds *state = opaque;
	int fds[2] = { state->read_fd, state->write_fd };
	int mask = 0;

	for (int i = 0; i < 2; i++) {
		struct pollfd p = { .fd = fds[i], .events = POLLIN | POLLOUT };

		if (fds[i] < 0) { mask |= DT_POLLNVAL; continue; }
		if (poll(&p, 1, 0) > 0)
			mask |= p.revents;
	}
	return mask;
}

static void close_end(void *opaque, int which)
{
	struct e1_pipe_fds *state = opaque;
	int *fd = which == DT_END_READ ? &state->read_fd : &state->write_fd;

	if (*fd >= 0) { close(*fd); *fd = -1; }
}

const struct pipe_adapter *difftest_component_adapter(void)
{
	static const struct pipe_adapter adapter = {
		.name = "component", .open = open_pipe,
		.write = write_pipe, .read = read_pipe,
		.poll = poll_pipe, .close_end = close_end,
	};
	return &adapter;
}
