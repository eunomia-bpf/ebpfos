/* tools/difftest/eventfd_adapter_example.c - template for lane Z.
 * SPDX-License-Identifier: MIT
 *
 * Copy this next to your compiled fs/eventfd.c component, replace the bodies
 * with calls into it, and link the object into difftest-replay:
 *
 *   cc -std=c11 -O2 -o replay replay.c common.c linux_adapter.c \
 *      buggy_adapter.c linux_eventfd_adapter.c buggy_eventfd_adapter.c \
 *      linux_block_adapter.c buggy_block_adapter.c \
 *      eventfd_adapter_example.c
 *   ./replay --kind eventfd --adapter component < trace.txt
 *   ./replay --kind eventfd --adapter component \
 *      --compare-other linux.log < trace.txt
 *
 * The state pointer is your component instance; the calls must obey the
 * eventfd_adapter.h contract, including returning -1 with errno set. For a
 * verifier-loaded BPF component that runs in a guest, produce the same
 * line-oriented log there and diff the two files directly; both sides print
 * `%-5s %6ld %3d %08x %08x` per operation plus the `D<off> <hex>` emitted
 * byte-stream lines. */
#include <errno.h>
#include <stddef.h>

#include "eventfd_adapter.h"

static void *comp_open(int sem)
{
	(void)sem;
	errno = ENOSYS;
	return NULL;
}

static long comp_write(void *st, const void *buf, size_t len, int nonblock)
{
	(void)st; (void)buf; (void)len; (void)nonblock;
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

static void comp_close_body(void *st)
{
	(void)st;
}

const struct eventfd_adapter *difftest_component_eventfd_adapter(void)
{
	static const struct eventfd_adapter a = {
		.name = "component-eventfd",
		.open = comp_open,
		.write = comp_write,
		.read = comp_read,
		.poll = comp_poll,
		.close_body = comp_close_body,
	};
	return &a;
}
