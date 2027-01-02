/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef HANDLE_BINDING_FIXTURE_H
#define HANDLE_BINDING_FIXTURE_H
#include <linux/types.h>
#include <linux/ioctl.h>
struct handle_snapshot {
 __s32 fd;
 __u32 file_selected, socket_selected;
 __u64 handle, inode, data_inode, sock;
 __u64 operations_table, splice_read;
 __u32 bound_operations;
};
#define HANDLE_SNAPSHOT _IOWR('H', 7, struct handle_snapshot)
#endif
