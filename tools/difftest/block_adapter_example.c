/* tools/difftest/block_adapter_example.c - template for lane M1.
 * SPDX-License-Identifier: MIT
 *
 * Copy this next to your compiled drivers/block/brd.c component, replace the
 * bodies with calls into it, and link the object into difftest-replay:
 *
 *   cc -std=c11 -O2 -o replay replay.c common.c linux_adapter.c \
 *      buggy_adapter.c linux_eventfd_adapter.c buggy_eventfd_adapter.c \
 *      linux_block_adapter.c buggy_block_adapter.c \
 *      block_adapter_example.c
 *   ./replay --kind block --adapter component < trace.txt
 *   ./replay --kind block --adapter component \
 *      --compare-other linux.log < trace.txt
 *
 * The state pointer is your component instance; the calls must obey the
 * block_adapter.h contract, including returning -1 with errno set. The
 * trace contract defines the initial device state to be all zeros, which
 * open() must establish. For a verifier-loaded BPF component that runs in a
 * guest, produce the same line-oriented log there and diff the two files
 * directly; both sides print `%-5s %6ld %3d %08x %08x` per operation plus
 * the `D<off> <hex>` emitted byte-stream lines. */
#include <errno.h>
#include <stddef.h>

#include "block_adapter.h"

static void *comp_open(void)
{
	errno = ENOSYS;
	return NULL;
}

static long comp_write(void *st, long off, const void *buf, size_t len)
{
	(void)st; (void)off; (void)buf; (void)len;
	errno = ENOSYS;
	return -1;
}

static long comp_read(void *st, long off, void *buf, size_t len)
{
	(void)st; (void)off; (void)buf; (void)len;
	errno = ENOSYS;
	return -1;
}

static long comp_flush(void *st)
{
	(void)st;
	errno = ENOSYS;
	return -1;
}

static void comp_close(void *st)
{
	(void)st;
}

const struct block_adapter *difftest_component_block_adapter(void)
{
	static const struct block_adapter a = {
		.name = "component-block",
		.open = comp_open,
		.write = comp_write,
		.read = comp_read,
		.flush = comp_flush,
		.close = comp_close,
	};
	return &a;
}
