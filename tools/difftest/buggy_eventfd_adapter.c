/* tools/difftest/buggy_eventfd_adapter.c - deliberately wrong eventfd adapter.
 * SPDX-License-Identifier: MIT
 *
 * Wraps the Linux adapter but never enables EFD_SEMAPHORE, so in semaphore
 * mode a read returns the whole counter instead of the decremented-by-one
 * value. That diverges in the returned bytes and, from then on, in the
 * counter the two sides carry. */
#include <stdlib.h>

#include "eventfd_adapter.h"

struct be_state {
	const struct eventfd_adapter *base;
	void *inner;
};

static void *be_open(int sem)
{
	const struct eventfd_adapter *b = difftest_linux_eventfd_adapter();
	struct be_state *s = malloc(sizeof(*s));

	if (!s)
		return NULL;
	s->base = b;
	(void)sem;		/* the injected bug: semaphore mode dropped */
	s->inner = b->open(0);
	if (!s->inner) {
		free(s);
		return NULL;
	}
	return s;
}

static long be_write(void *st, const void *buf, size_t len, int nonblock)
{
	struct be_state *s = st;

	return s->base->write(s->inner, buf, len, nonblock);
}

static long be_read(void *st, void *buf, size_t len, int nonblock)
{
	struct be_state *s = st;

	return s->base->read(s->inner, buf, len, nonblock);
}

static int be_poll(void *st)
{
	struct be_state *s = st;

	return s->base->poll(s->inner);
}

static void be_close_body(void *st)
{
	struct be_state *s = st;

	s->base->close_body(s->inner);
}

const struct eventfd_adapter *difftest_buggy_eventfd_adapter(void)
{
	static const struct eventfd_adapter a = {
		.name = "buggy-eventfd",
		.open = be_open,
		.write = be_write,
		.read = be_read,
		.poll = be_poll,
		.close_body = be_close_body,
	};
	return &a;
}
