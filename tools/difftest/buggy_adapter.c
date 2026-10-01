/* tools/difftest/buggy_adapter.c - deliberately wrong adapter.
 * SPDX-License-Identifier: MIT
 *
 * Wraps the Linux pipe but silently drops one byte from every write larger
 * than 1000 bytes, and reports the short write honestly. The comparator must
 * catch it. */
#include <stdlib.h>

#include "adapter.h"

struct bug_state {
	const struct pipe_adapter *base;
	void *inner;
};

static void *bug_open(void)
{
	const struct pipe_adapter *b = difftest_linux_adapter();
	struct bug_state *s = malloc(sizeof(*s));

	if (!s)
		return NULL;
	s->base = b;
	s->inner = b->open();
	if (!s->inner) {
		free(s);
		return NULL;
	}
	return s;
}

static long bug_write(void *st, const void *buf, size_t len)
{
	struct bug_state *s = st;

	if (len > 1000)
		len--;			/* the injected bug */
	return s->base->write(s->inner, buf, len);
}

static long bug_read(void *st, void *buf, size_t len, int nonblock)
{
	struct bug_state *s = st;

	return s->base->read(s->inner, buf, len, nonblock);
}

static int bug_poll(void *st)
{
	struct bug_state *s = st;

	return s->base->poll(s->inner);
}

static void bug_close_end(void *st, int which)
{
	struct bug_state *s = st;

	s->base->close_end(s->inner, which);
}

const struct pipe_adapter *difftest_buggy_adapter(void)
{
	static const struct pipe_adapter a = {
		.name = "buggy",
		.open = bug_open,
		.write = bug_write,
		.read = bug_read,
		.poll = bug_poll,
		.close_end = bug_close_end,
	};
	return &a;
}
