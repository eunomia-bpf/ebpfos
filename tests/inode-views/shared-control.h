/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_SHARED_INODE_CONTROL_H
#define RT_SHARED_INODE_CONTROL_H
#include <linux/types.h>
#include <linux/ioctl.h>
struct rt_shared_inode {
 __s32 descriptor;
 __u32 unchanged;
 __u64 inode, operations, method, target, expected;
};
#define RT_SHARED_INODE_SNAPSHOT _IOWR('J',0x78,struct rt_shared_inode)
#endif
