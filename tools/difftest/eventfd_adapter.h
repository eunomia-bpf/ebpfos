/* tools/difftest/eventfd_adapter.h - eventfd adapter contract.
 * SPDX-License-Identifier: MIT */
#ifndef DIFFTEST_EVENTFD_ADAPTER_H
#define DIFFTEST_EVENTFD_ADAPTER_H

#include <stddef.h>

#include "adapter.h"		/* DT_POLL* */

/* One eventfd implementation under test (lane Z compiles fs/eventfd.c). Each
 * call is one syscall-equivalent operation and returns -1 with errno set on
 * failure.
 *
 *   open(sem)    fresh eventfd with counter 0; sem selects EFD_SEMAPHORE.
 *   write()      one write(2) of 8 bytes (little-endian counter value);
 *                nonblock selects O_NONBLOCK for this call only.
 *   read()       one read(2) of 8 bytes; nonblock as above.
 *   poll()       DT_POLL* bits (POLLIN when the counter is non-zero,
 *                POLLOUT when the counter can still be incremented).
 *   close_body() release the eventfd. */
struct eventfd_adapter {
	const char *name;
	void *(*open)(int sem);
	long (*write)(void *st, const void *buf, size_t len, int nonblock);
	long (*read)(void *st, void *buf, size_t len, int nonblock);
	int  (*poll)(void *st);
	void (*close_body)(void *st);
};

const struct eventfd_adapter *difftest_linux_eventfd_adapter(void);
const struct eventfd_adapter *difftest_buggy_eventfd_adapter(void);

/* Lane Z: link an object defining this symbol and replay with
 * `--kind eventfd --adapter component`; replay.c declares it weak. */
const struct eventfd_adapter *difftest_component_eventfd_adapter(void);

#endif
