/* tools/difftest/adapter.h - differential pipe-test adapter contract.
 * SPDX-License-Identifier: MIT */
#ifndef DIFFTEST_ADAPTER_H
#define DIFFTEST_ADAPTER_H

#include <stddef.h>

/* Poll bits are the Linux ABI values, so a Linux-based adapter may pass
 * poll(2) revents through unchanged. Poll() below ORs the bits of both ends;
 * a closed end contributes DT_POLLNVAL. */
#define DT_POLLIN   0x001
#define DT_POLLOUT  0x004
#define DT_POLLERR  0x008
#define DT_POLLHUP  0x010
#define DT_POLLNVAL 0x020

#define DT_END_READ  0
#define DT_END_WRITE 1

/* One pipe implementation under test. Every call returns -1 and sets errno
 * on failure, exactly like the corresponding syscall.
 *
 *   open()       fresh, empty pipe object with both ends open; NULL on error.
 *   write()      write len bytes, blocking until all len bytes are written
 *                (like write(2) on a blocking pipe).
 *   read()       read up to len bytes. nonblock selects O_NONBLOCK semantics:
 *                an empty pipe with the writer open returns -1/EAGAIN; an
 *                empty pipe with the writer closed returns 0 (EOF).
 *   poll()       DT_POLL* bits OR-ed over both ends.
 *   close_end()  close one end (DT_END_*); closing a closed end is a no-op.
 */
struct pipe_adapter {
	const char *name;
	void *(*open)(void);
	long (*write)(void *st, const void *buf, size_t len);
	long (*read)(void *st, void *buf, size_t len, int nonblock);
	int  (*poll)(void *st);
	void (*close_end)(void *st, int which);
};

const struct pipe_adapter *difftest_linux_adapter(void);
const struct pipe_adapter *difftest_buggy_adapter(void);

/* Lanes C/Z: link an object defining this symbol and replay with
 * `--adapter component`. replay.c declares it weak, so it is optional. */
const struct pipe_adapter *difftest_component_adapter(void);

#endif
