/* tools/difftest/buggy_block_adapter.c - deliberately wrong block adapter.
 * SPDX-License-Identifier: MIT
 *
 * Wraps the Linux block adapter but corrupts every 4th page-sized write
 * while keeping its length and offset correct, so the defect is visible
 * only in the stored data found by a later read. */
#include <stdlib.h>
#include <string.h>
#include "block_adapter.h"

struct bb_state {
	const struct block_adapter *base;
	void *inner;
	unsigned writes;
};

static void *bb_open(void)
{
	const struct block_adapter *b = difftest_linux_block_adapter();
	struct bb_state *s = malloc(sizeof(*s));

	if (!s)
		return NULL;
	s->base = b;
	s->writes = 0;
	s->inner = b->open();
	if (!s->inner) {
		free(s);
		return NULL;
	}
	return s;
}

static long bb_write(void *st, long off, const void *buf, size_t len)
{
	struct bb_state *s = st;

	/* The injected bug: every 4th page-sized write gets a corrupted
	 * copy. The length and offset stay correct, so the divergence is
	 * visible only in the stored data, found by a later read. */
	if (len >= 4096 && (++s->writes % 4 == 0)) {
		unsigned char *tmp = malloc(len);
		long ret;

		if (!tmp)
			return -1;
		memcpy(tmp, buf, len);
		memcpy(tmp + len - 512, buf, 512);
		tmp[len / 2] ^= 0x5a;
		ret = s->base->write(s->inner, off, tmp, len);
		free(tmp);
		return ret;
	}
	return s->base->write(s->inner, off, buf, len);
}

static long bb_read(void *st, long off, void *buf, size_t len)
{
	struct bb_state *s = st;

	return s->base->read(s->inner, off, buf, len);
}

static long bb_flush(void *st)
{
	struct bb_state *s = st;

	return s->base->flush(s->inner);
}

static void bb_close(void *st)
{
	struct bb_state *s = st;

	s->base->close(s->inner);
}

const struct block_adapter *difftest_buggy_block_adapter(void)
{
	static const struct block_adapter a = {
		.name = "buggy-block",
		.open = bb_open,
		.write = bb_write,
		.read = bb_read,
		.flush = bb_flush,
		.close = bb_close,
	};
	return &a;
}
