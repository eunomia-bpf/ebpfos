/* tools/difftest/linux_adapter.c - reference adapter over a real Linux pipe.
 * SPDX-License-Identifier: MIT
 *
 * This is the semantic oracle: replaying a trace through two independent
 * instances of it must produce byte-identical logs. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdlib.h>
#include <unistd.h>

#include "adapter.h"

struct lin_state {
	int rfd, wfd;
};

static void *lin_open(void)
{
	struct lin_state *s;
	int fds[2];

	if (pipe2(fds, O_NONBLOCK) < 0)
		return NULL;
	s = malloc(sizeof(*s));
	if (!s) {
		close(fds[0]);
		close(fds[1]);
		return NULL;
	}
	s->rfd = fds[0];
	s->wfd = fds[1];
	return s;
}

static long lin_write(void *st, const void *buf, size_t len)
{
	struct lin_state *s = st;
	int fl, err;
	long ret;

	if (s->wfd < 0) {
		errno = EBADF;
		return -1;
	}
	fl = fcntl(s->wfd, F_GETFL);
	if (fl >= 0)
		fcntl(s->wfd, F_SETFL, fl & ~O_NONBLOCK);
	errno = 0;
	ret = write(s->wfd, buf, len);
	err = errno;
	if (fl >= 0)
		fcntl(s->wfd, F_SETFL, fl);
	errno = err;
	return ret;
}

static long lin_read(void *st, void *buf, size_t len, int nonblock)
{
	struct lin_state *s = st;
	int fl, err;
	long ret;

	if (s->rfd < 0) {
		errno = EBADF;
		return -1;
	}
	fl = fcntl(s->rfd, F_GETFL);
	if (fl >= 0)
		fcntl(s->rfd, F_SETFL,
		      nonblock ? fl | O_NONBLOCK : fl & ~O_NONBLOCK);
	errno = 0;
	ret = read(s->rfd, buf, len);
	err = errno;
	if (fl >= 0)
		fcntl(s->rfd, F_SETFL, fl);
	errno = err;
	return ret;
}

static int lin_poll(void *st)
{
	struct lin_state *s = st;
	int fds[2], i, mask = 0;

	fds[0] = s->rfd;
	fds[1] = s->wfd;
	for (i = 0; i < 2; i++) {
		struct pollfd p;

		if (fds[i] < 0) {
			mask |= DT_POLLNVAL;
			continue;
		}
		p.fd = fds[i];
		p.events = POLLIN | POLLOUT;
		p.revents = 0;
		if (poll(&p, 1, 0) > 0)
			mask |= p.revents;
	}
	return mask;
}

static void lin_close_end(void *st, int which)
{
	struct lin_state *s = st;

	if (which == DT_END_READ) {
		if (s->rfd >= 0) {
			close(s->rfd);
			s->rfd = -1;
		}
	} else {
		if (s->wfd >= 0) {
			close(s->wfd);
			s->wfd = -1;
		}
	}
}

const struct pipe_adapter *difftest_linux_adapter(void)
{
	static const struct pipe_adapter a = {
		.name = "linux",
		.open = lin_open,
		.write = lin_write,
		.read = lin_read,
		.poll = lin_poll,
		.close_end = lin_close_end,
	};
	return &a;
}
