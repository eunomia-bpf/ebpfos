/* tools/difftest/linux_char_adapter.c - reference mem.c char-device adapter.
 * SPDX-License-Identifier: MIT
 *
 * Opens the real /dev/null, /dev/zero and /dev/full nodes and speaks plain
 * syscalls, so it is Linux itself acting as the semantic oracle. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdlib.h>
#include <string.h>
#include <sys/uio.h>
#include <unistd.h>

#include "char_adapter.h"

static const char *const dev_path[] = { "/dev/null", "/dev/zero", "/dev/full" };

struct lc_state {
	int fd;
};

static void *lc_open(int dev, int flags)
{
	static const int oflag[] = { O_RDONLY, O_WRONLY, O_RDWR };
	struct lc_state *s;
	int fd;

	if (dev < DT_DEV_NULL || dev > DT_DEV_FULL) {
		errno = EINVAL;
		return NULL;
	}
	fd = open(dev_path[dev], oflag[flags] | O_CLOEXEC);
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

static long lc_io(void *st, int nonblock, int is_write, const void *wbuf,
		  void *rbuf, size_t len)
{
	struct lc_state *s = st;
	int fl, err;
	long ret;

	if (s->fd < 0) {
		errno = EBADF;
		return -1;
	}
	fl = fcntl(s->fd, F_GETFL);
	if (fl >= 0)
		fcntl(s->fd, F_SETFL,
		      nonblock ? fl | O_NONBLOCK : fl & ~O_NONBLOCK);
	errno = 0;
	ret = is_write ? write(s->fd, wbuf, len) : read(s->fd, rbuf, len);
	err = errno;
	if (fl >= 0)
		fcntl(s->fd, F_SETFL, fl);
	errno = err;
	return ret;
}

static long lc_read(void *st, void *buf, size_t len, int nonblock)
{
	return lc_io(st, nonblock, 0, NULL, buf, len);
}
static long lc_write(void *st, const void *buf, size_t len, int nonblock)
{
	return lc_io(st, nonblock, 1, buf, NULL, len);
}

static long lc_lseek(void *st, long off, int whence)
{
	struct lc_state *s = st;

	if (s->fd < 0) {
		errno = EBADF;
		return -1;
	}
	return (long)lseek(s->fd, (off_t)off, whence);
}

static void lc_close(void *st)
{
	struct lc_state *s = st;

	if (!s)
		return;
	if (s->fd >= 0)
		close(s->fd);
	s->fd = -1;
	free(s);
}

/* Build an iovec array over the borrowed contiguous buffer. */
static int lc_iov(struct iovec *iov, const char *buf, const size_t *lens,
		  unsigned n)
{
	unsigned i;
	const char *p = buf;

	if (n > 8)
		return -1;
	for (i = 0; i < n; i++) {
		iov[i].iov_base = (void *)p;
		iov[i].iov_len = lens[i];
		p += lens[i];
	}
	return 0;
}

static long lc_readv(void *st, const char *bufs, const size_t *lens,
		     unsigned n, int nonblock)
{
	struct lc_state *s = st;
	struct iovec iov[8];
	int fl, err;
	long ret;

	if (s->fd < 0 || lc_iov(iov, bufs, lens, n)) {
		errno = EBADF;
		return -1;
	}
	fl = fcntl(s->fd, F_GETFL);
	fcntl(s->fd, F_SETFL, nonblock ? fl | O_NONBLOCK : fl & ~O_NONBLOCK);
	errno = 0;
	ret = readv(s->fd, iov, (int)n);
	err = errno;
	if (fl >= 0)
		fcntl(s->fd, F_SETFL, fl);
	errno = err;
	return ret;
}

static long lc_writev(void *st, const char *data, const size_t *lens,
		      unsigned n, int nonblock)
{
	struct lc_state *s = st;
	struct iovec iov[8];
	int fl, err;
	long ret;

	if (s->fd < 0 || lc_iov(iov, data, lens, n)) {
		errno = EBADF;
		return -1;
	}
	fl = fcntl(s->fd, F_GETFL);
	fcntl(s->fd, F_SETFL, nonblock ? fl | O_NONBLOCK : fl & ~O_NONBLOCK);
	errno = 0;
	ret = writev(s->fd, iov, (int)n);
	err = errno;
	if (fl >= 0)
		fcntl(s->fd, F_SETFL, fl);
	errno = err;
	return ret;
}

const struct char_adapter *difftest_linux_char_adapter(void)
{
	static const struct char_adapter a = {
		.name = "linux-char",
		.open = lc_open,
		.read = lc_read,
		.write = lc_write,
		.lseek = lc_lseek,
		.close = lc_close,
		.readv = lc_readv,
		.writev = lc_writev,
	};
	return &a;
}
