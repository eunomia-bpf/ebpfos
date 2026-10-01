/* tools/difftest/linux_eventfd_adapter.c - reference eventfd adapter.
 * SPDX-License-Identifier: MIT */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdlib.h>
#include <sys/eventfd.h>
#include <unistd.h>

#include "eventfd_adapter.h"

struct le_state {
	int fd;
};

static void *le_open(int sem)
{
	int fd = eventfd(0, sem ? EFD_SEMAPHORE : 0);
	struct le_state *s;

	if (fd < 0)
		return NULL;
	s = malloc(sizeof(*s));
	if (!s) {
		close(fd);
		return NULL;
	}
	s->fd = fd;
	return s;
}

/* Set/clear O_NONBLOCK and restore it after the call. */
static long le_io(struct le_state *s, int nonblock, int is_write,
		  const void *wbuf, void *rbuf, size_t len)
{
	int fl, err;
	long ret;

	if (s->fd < 0) {
		errno = EBADF;
		return -1;
	}
	fl = fcntl(s->fd, F_GETFL);
	fcntl(s->fd, F_SETFL, nonblock ? fl | O_NONBLOCK
				       : fl & ~O_NONBLOCK);
	errno = 0;
	ret = is_write ? write(s->fd, wbuf, len) : read(s->fd, rbuf, len);
	err = errno;
	fcntl(s->fd, F_SETFL, fl);
	errno = err;
	return ret;
}

static long le_write(void *st, const void *buf, size_t len, int nonblock)
{
	return le_io(st, nonblock, 1, buf, NULL, len);
}

static long le_read(void *st, void *buf, size_t len, int nonblock)
{
	return le_io(st, nonblock, 0, NULL, buf, len);
}

static int le_poll(void *st)
{
	struct le_state *s = st;
	struct pollfd p = { .fd = s->fd, .events = POLLIN | POLLOUT,
			    .revents = 0 };

	if (s->fd < 0)
		return DT_POLLNVAL;
	if (poll(&p, 1, 0) > 0)
		return p.revents;
	return 0;
}

static void le_close_body(void *st)
{
	struct le_state *s = st;

	if (s->fd >= 0)
		close(s->fd);
	s->fd = -1;
}

const struct eventfd_adapter *difftest_linux_eventfd_adapter(void)
{
	static const struct eventfd_adapter a = {
		.name = "linux-eventfd",
		.open = le_open,
		.write = le_write,
		.read = le_read,
		.poll = le_poll,
		.close_body = le_close_body,
	};
	return &a;
}
