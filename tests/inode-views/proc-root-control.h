/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_PROC_ROOT_CONTROL_H
#define RT_PROC_ROOT_CONTROL_H
#include <linux/types.h>
#include <linux/ioctl.h>
struct rt_proc_root_observation {
 __u64 inode, operations, method, root, mode, uid, gid, size, blocks;
 __u64 base_nlink, nlink, processes;
 __u32 descriptor, calls, errors, has_mm, unchanged;
};
#define RT_PROC_ROOT_OBSERVE _IOWR('R',0x71,struct rt_proc_root_observation)
#define RT_PROC_ROOT_ADD _IO('R',0x72)
#define RT_PROC_ROOT_DROP _IO('R',0x73)
#endif
