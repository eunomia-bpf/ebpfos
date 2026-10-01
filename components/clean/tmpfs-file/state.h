/* SPDX-License-Identifier: MIT */
#ifndef EBPFOS_CLEAN_TMPFS_FILE_STATE_H
#define EBPFOS_CLEAN_TMPFS_FILE_STATE_H

#define EBPFOS_TMPFS_CAPACITY 65536U
#define EBPFOS_TMPFS_MAGIC 0x45544631U
#define EBPFOS_TMPFS_VERSION 1U

#define EBPFOS_TMPFS_READ_ITER 1U
#define EBPFOS_TMPFS_WRITE_ITER 2U
#define EBPFOS_TMPFS_LLSEEK 3U
#define EBPFOS_TMPFS_FSYNC 4U
#define EBPFOS_TMPFS_RELEASE 5U

#define EBPFOS_TMPFS_APPEND 0x00000400U

/* One map entry owns one bounded regular file. The open-file position is
 * supplied by the route on each call and is never stored here. */
struct ebpfos_tmpfs_state {
	unsigned int magic;
	unsigned int version;
	unsigned int size;
	unsigned int reserved;
	unsigned char bytes[EBPFOS_TMPFS_CAPACITY];
};

struct ebpfos_tmpfs_iter_request {
	unsigned long long requested;
	long long position;
	unsigned int file_flags;
	unsigned int reserved;
};

struct ebpfos_tmpfs_iter_result {
	unsigned long long consumed;
	long long position;
};

struct ebpfos_tmpfs_seek_request {
	long long offset;
	long long position;
	unsigned int whence;
	unsigned int reserved;
};

#endif
