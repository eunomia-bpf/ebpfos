/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_TRACEFS_CONTROL_H
#define RT_TRACEFS_CONTROL_H
#include <linux/types.h>
#include <linux/ioctl.h>
struct rt_tracefs_observation {
 __s32 descriptor, has_mm;
 __u32 calls, errors, mode;
 __u64 method, operations, inode, size, blocks;
};
#define RT_TRACEFS_OBSERVE _IOWR('T', 0x76, struct rt_tracefs_observation)
#endif
