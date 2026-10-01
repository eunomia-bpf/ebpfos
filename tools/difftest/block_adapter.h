/* tools/difftest/block_adapter.h - block-device adapter contract.
 * SPDX-License-Identifier: MIT */
#ifndef DIFFTEST_BLOCK_ADAPTER_H
#define DIFFTEST_BLOCK_ADAPTER_H

#include <stddef.h>

/* One block device implementation under test (lane M1 compiles
 * drivers/block/brd.c; the Linux reference drives the in-kernel brd via
 * /dev/ram0). Each call is one syscall-equivalent operation and returns -1
 * with errno set on failure.
 *
 *   open()        fresh, available device; NULL on error.
 *   write(off)    pwrite-equivalent at byte offset off; full length or -1.
 *   read(off)     pread-equivalent at byte offset off; returned length.
 *   flush()       fsync-equivalent (blkdev_issue_flush).
 *   close()       release the device. */
struct block_adapter {
	const char *name;
	void *(*open)(void);
	long (*write)(void *st, long off, const void *buf, size_t len);
	long (*read)(void *st, long off, void *buf, size_t len);
	long (*flush)(void *st);
	void (*close)(void *st);
};

const struct block_adapter *difftest_linux_block_adapter(void);
const struct block_adapter *difftest_buggy_block_adapter(void);

/* Lane M1: link an object defining this symbol and replay with
 * `--kind block --adapter component`; replay.c declares it weak. */
const struct block_adapter *difftest_component_block_adapter(void);

#endif
