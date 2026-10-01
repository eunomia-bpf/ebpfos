/* tools/difftest/buggy_char_adapter.c - deliberately broken mem.c component.
 * SPDX-License-Identifier: MIT
 *
 * Models three plausible componentization defects:
 *   - write_full's ENOSPC is lost, so /dev/full writes report success;
 *   - zero_lseek/full_lseek fall back to the default seek instead of the
 *     null-style `return f_pos = 0`, so a zero/full fd can take a non-zero
 *     offset;
 *   - read_zero's page loop clears the last page only.
 * The first divergence is therefore an errno/return mismatch, not a byte
 * mismatch; the read payload defect is only observable once the read length
 * crosses the corrupted page. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include "char_adapter.h"

struct bc_state {
	int fd;
	int dev;
	int flags;
	long zero_pos;		/* misordered seek state for zero/full */
};

static void *bc_open(int dev, int flags)
{
	static const int oflag[] = { O_RDONLY, O_WRONLY, O_RDWR };
	struct bc_state *s;
	int fd;

	fd = open(dev == DT_DEV_NULL ? "/dev/null"
				     : dev == DT_DEV_ZERO ? "/dev/zero"
							  : "/dev/full",
		  oflag[flags] | O_CLOEXEC);
	if (fd < 0)
		return NULL;
	s = calloc(1, sizeof(*s));
	if (!s) {
		close(fd);
		return NULL;
	}
	s->fd = fd;
	s->dev = dev;
	s->flags = flags;
	return s;
}

static long bc_read(void *st, void *buf, size_t len, int nonblock)
{
	struct bc_state *s = st;
	size_t chunk;

	(void)nonblock;
	if (s->dev == DT_DEV_NULL)
		return 0;
	if (s->dev == DT_DEV_FULL)
		chunk = 0;		/* full uses read_iter_zero, correct */
	else
		chunk = len > 4095 ? 4095 : len;
	if (chunk)
		memset(buf, 0, chunk);
	if (len > chunk)
		memset((char *)buf + chunk, 0x5a, len - chunk);
	return (long)len;
}

static long bc_write(void *st, const void *buf, size_t len, int nonblock)
{
	struct bc_state *s = st;
	ssize_t n;

	(void)nonblock;
	n = write(s->fd, buf, len);
	/* write_full lost its ENOSPC handler: the fd-level write still fails
	 * but the error is swallowed and the byte count reported. */
	if (s->dev == DT_DEV_FULL && n < 0 && errno == ENOSPC)
		return (long)len;
	return n;
}

static long bc_lseek(void *st, long off, int whence)
{
	struct bc_state *s = st;

	if (s->dev == DT_DEV_NULL)
		return 0;	/* null_lseek */
	/* zero_lseek / full_lseek misordered: behaves like a moving offset. */
	if (whence == DT_SEEK_SET)
		s->zero_pos = off;
	else if (whence == DT_SEEK_CUR)
		s->zero_pos += off;
	else
		s->zero_pos = off;
	return s->zero_pos;
}

/* Vector paths mirror the scalar defects: each segment is filled for read
 * and ignored for write, so writev on /dev/full also loses ENOSPC. */
static long bc_readv(void *st, const char *bufs, const size_t *lens,
		     unsigned n, int nonblock)
{
	unsigned i;
	size_t off = 0, total = 0;

	for (i = 0; i < n; i++) {
		long r = bc_read(st, (char *)bufs + off, lens[i], nonblock);

		if (r < 0)
			return r;
		total += (size_t)r;
		off += lens[i];
	}
	return (long)total;
}

static long bc_writev(void *st, const char *data, const size_t *lens,
		      unsigned n, int nonblock)
{
	unsigned i;
	size_t total = 0;

	for (i = 0; i < n; i++) {
		long r = bc_write(st, data, lens[i], nonblock);

		if (r < 0)
			return r;
		total += (size_t)r;
	}
	return (long)total;
}

static void bc_close(void *st)
{
	struct bc_state *s = st;

	if (!s)
		return;
	if (s->fd >= 0)
		close(s->fd);
	free(s);
}

const struct char_adapter *difftest_buggy_char_adapter(void)
{
	static const struct char_adapter a = {
		.name = "buggy-char",
		.open = bc_open,
		.read = bc_read,
		.write = bc_write,
		.lseek = bc_lseek,
		.close = bc_close,
		.readv = bc_readv,
		.writev = bc_writev,
	};
	return &a;
}
