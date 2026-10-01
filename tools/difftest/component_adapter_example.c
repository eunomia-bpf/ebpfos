/* tools/difftest/component_adapter_example.c - template for lanes C and Z.
 * SPDX-License-Identifier: MIT
 *
 * Copy this next to your component, replace the bodies with calls into your
 * implementation, and link the object into difftest-replay:
 *
 *   cc -std=c11 -O2 -o replay replay.c linux_adapter.c buggy_adapter.c \
 *      component_adapter_example.c
 *   ./replay --adapter component < trace.txt            # record your log
 *   ./replay --adapter component --compare-other l1.log < trace.txt
 *
 * The state pointer is your component instance; the four calls must obey the
 * adapter.h contract, including returning -1 with errno set. For a loadable
 * BPF component that runs on a different machine, produce the same
 * line-oriented log inside that guest and diff the two files directly:
 * both sides print `%-5s %6ld %3d %08x %08x` per operation.
 */
#include <errno.h>
#include <stddef.h>

#include "adapter.h"

static void *comp_open(void)
{
	errno = ENOSYS;
	return NULL;
}

static long comp_write(void *st, const void *buf, size_t len)
{
	(void)st; (void)buf; (void)len;
	errno = ENOSYS;
	return -1;
}

static long comp_read(void *st, void *buf, size_t len, int nonblock)
{
	(void)st; (void)buf; (void)len; (void)nonblock;
	errno = ENOSYS;
	return -1;
}

static int comp_poll(void *st)
{
	(void)st;
	return 0;
}

static void comp_close_end(void *st, int which)
{
	(void)st; (void)which;
}

const struct pipe_adapter *difftest_component_adapter(void)
{
	static const struct pipe_adapter a = {
		.name = "component",
		.open = comp_open,
		.write = comp_write,
		.read = comp_read,
		.poll = comp_poll,
		.close_end = comp_close_end,
	};
	return &a;
}
