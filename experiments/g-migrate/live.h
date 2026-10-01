/* SPDX-License-Identifier: GPL-2.0 */
#ifndef G_MIGRATE_LIVE_H
#define G_MIGRATE_LIVE_H

#include <linux/ioctl.h>
#include <linux/types.h>

/* The route gate is held by the caller from export through publish/abort. */
struct g_export_request {
	__s32 fd;
	__u32 type; /* 0: eventfd_ctx, 1: pipe_inode_info */
	__u32 origin, capacity, used, root_offset, foreign_handles;
	__u64 data;
};

#define G_EXPORT _IOWR('g', 5, struct g_export_request)
#define G_RELEASE _IO('g', 6)

#endif
