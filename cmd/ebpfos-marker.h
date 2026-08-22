// SPDX-License-Identifier: MIT
#ifndef EBPFOS_MARKER_H
#define EBPFOS_MARKER_H

#include <errno.h>
#include <stddef.h>
#include <unistd.h>

/* One write is one printk record when the destination is /dev/kmsg. */
static inline int ebpfos_write_atomic_record(int fd, const char *record,
					     size_t size)
{
	ssize_t written = write(fd, record, size);

	if (written == (ssize_t)size)
		return 0;
	errno = written < 0 ? errno : EIO;
	return -1;
}

#endif
