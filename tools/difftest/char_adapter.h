/* tools/difftest/char_adapter.h - character-device adapter contract.
 * SPDX-License-Identifier: MIT */
#ifndef DIFFTEST_CHAR_ADAPTER_H
#define DIFFTEST_CHAR_ADAPTER_H

#include <stddef.h>

/* Device selectors and open flags, encoded in the trace as small integers so
 * the trace file itself stays portable. */
#define DT_DEV_NULL 0		/* /dev/null */
#define DT_DEV_ZERO 1		/* /dev/zero */
#define DT_DEV_FULL 2		/* /dev/full */

#define DT_FL_RDONLY 0
#define DT_FL_WRONLY 1
#define DT_FL_RDWR   2

/* whence values are the Linux ABI values, so an adapter may pass them to
 * lseek(2) unchanged. */
#define DT_SEEK_SET 0
#define DT_SEEK_CUR 1
#define DT_SEEK_END 2

/* One character-device implementation under test (lane M3 compiles the
 * selected methods of drivers/char/mem.c). Each call returns -1 with errno
 * set on failure, exactly like the corresponding syscall.
 *
 *   open(dev, flags)  fresh open of a mem.c device. The reference adapter
 *                     opens the real /dev node; a component adapter routes
 *                     the fd to the compiled file_operations.
 *   read()/write()    one read(2)/write(2) of len bytes; nonblock selects
 *                     O_NONBLOCK for this call only.
 *   readv()/writev()  one readv(2)/writev(2) over n segments. The vector is
 *                     borrowed (`bufs` is n contiguous bytes, `lens[i]` the
 *                     i-th length), so no iovec layout leaks into the trace.
 *                     Both are optional (NULL = unsupported).
 *   lseek()           one lseek(2); returns the resulting offset.
 *   close()           release the fd. */
struct char_adapter {
	const char *name;
	void *(*open)(int dev, int flags);
	long (*read)(void *st, void *buf, size_t len, int nonblock);
	long (*write)(void *st, const void *buf, size_t len, int nonblock);
	long (*lseek)(void *st, long off, int whence);
	void (*close)(void *st);
	long (*readv)(void *st, const char *bufs, const size_t *lens,
		      unsigned n, int nonblock);
	long (*writev)(void *st, const char *data, const size_t *lens,
		       unsigned n, int nonblock);
};

const struct char_adapter *difftest_linux_char_adapter(void);
const struct char_adapter *difftest_buggy_char_adapter(void);

/* Lane M3: link the loader object defining this symbol and replay with
 * `--kind char --adapter component`; replay.c declares it weak. */
const struct char_adapter *difftest_component_char_adapter(void);

#endif
