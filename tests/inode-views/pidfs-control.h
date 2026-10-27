/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_PIDFS_CONTROL_H
#define RT_PIDFS_CONTROL_H
#include <linux/types.h>
#include <linux/ioctl.h>
struct rt_pidfs_observation {
 __u64 inode, operations, method, uid, gid, size, blocks, nlink, mode;
 __u32 descriptor, generation, calls, idmap_calls, errors, has_mm;
 __u32 before[2], after[2];
};
#define RT_PIDFS_OBSERVE _IOWR('P',0x71,struct rt_pidfs_observation)
#endif
