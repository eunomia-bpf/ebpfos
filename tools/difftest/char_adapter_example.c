/* tools/difftest/char_adapter_example.c - template for lane M3.
 * SPDX-License-Identifier: MIT
 *
 * Copy this next to your compiled drivers/char/mem.c component, replace the
 * bodies with calls into it, and link the object into difftest-replay:
 *
 *   cc -std=c11 -O2 -o replay replay.c common.c linux_adapter.c \
 *      buggy_adapter.c linux_eventfd_adapter.c buggy_eventfd_adapter.c \
 *      linux_block_adapter.c buggy_block_adapter.c \
 *      linux_char_adapter.c buggy_char_adapter.c char_adapter_example.c
 *   ./replay --kind char --adapter component < trace.txt
 *   ./replay --kind char --adapter component \
 *      --compare-other linux.log < trace.txt
 *
 * The state pointer is your component instance; the calls must obey the
 * char_adapter.h contract, including returning -1 with errno set. A
 * verifier-loaded component cannot open a /dev node itself, so the usual
 * shape is: open the real node, route its fd to the compiled file_operations
 * (lane M3 does this through the fops route), then pass plain syscalls
 * through. For a component that only runs in a guest, produce the same
 * line-oriented log there and diff the two files directly; both sides print
 * `%-5s %6ld %3d %08x %08x` per operation plus the `D<off> <hex>` emitted
 * byte-stream lines. */
#include <errno.h>
#include <stddef.h>

#include "char_adapter.h"

static void *comp_open(int dev, int flags)
{
	(void)dev; (void)flags;
	errno = ENOSYS;
	return NULL;
}

static long comp_read(void *st, void *buf, size_t len, int nonblock)
{
	(void)st; (void)buf; (void)len; (void)nonblock;
	errno = ENOSYS;
	return -1;
}

static long comp_write(void *st, const void *buf, size_t len, int nonblock)
{
	(void)st; (void)buf; (void)len; (void)nonblock;
	errno = ENOSYS;
	return -1;
}

static long comp_lseek(void *st, long off, int whence)
{
	(void)st; (void)off; (void)whence;
	errno = ENOSYS;
	return -1;
}

static long comp_readv(void *st, const char *bufs, const size_t *lens,
		       unsigned n, int nonblock)
{
	(void)st; (void)bufs; (void)lens; (void)n; (void)nonblock;
	errno = ENOSYS;
	return -1;
}

static long comp_writev(void *st, const char *data, const size_t *lens,
			unsigned n, int nonblock)
{
	(void)st; (void)data; (void)lens; (void)n; (void)nonblock;
	errno = ENOSYS;
	return -1;
}

static void comp_close(void *st)
{
	(void)st;
}

const struct char_adapter *difftest_component_char_adapter(void)
{
	static const struct char_adapter a = {
		.name = "component-char",
		.open = comp_open,
		.read = comp_read,
		.write = comp_write,
		.lseek = comp_lseek,
		.readv = comp_readv,
		.writev = comp_writev,
		.close = comp_close,
	};
	return &a;
}
