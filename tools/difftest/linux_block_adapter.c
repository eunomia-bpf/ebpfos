/* tools/difftest/linux_block_adapter.c - reference block adapter.
 * SPDX-License-Identifier: MIT
 *
 * Drives the in-kernel brd through /dev/ram0 (the pinned KVM guest loads
 * brd.ko, M1's native baseline). Where /dev/ram0 is absent the adapter
 * falls back to a plain 64 MiB file; that fallback is a host diagnostic and
 * must be stated as such in any result it produces. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/stat.h>
#include <unistd.h>

#include "block_adapter.h"

#define BLK_DEV_SIZE (32L * 1024 * 1024)	/* brd rd_size in the pinned kernel */

struct lb_state {
	int fd;
	int fallback;
};

static int open_device(int *fallback)
{
	int fd = open("/dev/ram0", O_RDWR);

	if (fd >= 0) {
		*fallback = 0;
		return fd;
	}
	/* Host diagnostic fallback: a fresh, zero-filled backing file, so
	 * repeated runs observe identical initial contents. */
	unlink("/tmp/difftest-block.img");
	fd = open("/tmp/difftest-block.img", O_RDWR | O_CREAT | O_EXCL, 0600);
	if (fd >= 0) {
		if (ftruncate(fd, BLK_DEV_SIZE) < 0) {
			close(fd);
			return -1;
		}
		*fallback = 1;
	}
	return fd;
}

/* Freshly allocated brd pages contain stale kernel memory and a fresh
 * backing file is hole-y; the trace contract therefore defines the initial
 * device state to be all zeros, and open() establishes it. */
static int zero_device(int fd)
{
	static const char zeros[65536];
	long off;

	for (off = 0; off < BLK_DEV_SIZE; off += (long)sizeof(zeros))
		if (pwrite(fd, zeros, sizeof(zeros), off) < 0)
			return -1;
	return 0;
}

static void *lb_open(void)
{
	struct lb_state *s = malloc(sizeof(*s));
	int fallback = 0;
	int fd = open_device(&fallback);

	if (!s)
		return NULL;
	if (fd < 0) {
		free(s);
		return NULL;
	}
	if (zero_device(fd) < 0) {
		close(fd);
		free(s);
		return NULL;
	}
	s->fd = fd;
	s->fallback = fallback;
	return s;
}

static long lb_write(void *st, long off, const void *buf, size_t len)
{
	struct lb_state *s = st;
	int err;
	long ret;

	errno = 0;
	ret = pwrite(s->fd, buf, len, off);
	err = errno;
	errno = err;
	return ret;
}

static long lb_read(void *st, long off, void *buf, size_t len)
{
	struct lb_state *s = st;
	int err;
	long ret;

	errno = 0;
	ret = pread(s->fd, buf, len, off);
	err = errno;
	errno = err;
	return ret;
}

static long lb_flush(void *st)
{
	struct lb_state *s = st;
	int err;
	long ret;

	errno = 0;
	ret = fsync(s->fd);
	err = errno;
	errno = err;
	return ret;
}

static void lb_close(void *st)
{
	struct lb_state *s = st;

	if (s->fd >= 0)
		close(s->fd);
	s->fd = -1;
}

const struct block_adapter *difftest_linux_block_adapter(void)
{
	static const struct block_adapter a = {
		.name = "linux-block",
		.open = lb_open,
		.write = lb_write,
		.read = lb_read,
		.flush = lb_flush,
		.close = lb_close,
	};
	return &a;
}
