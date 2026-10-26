/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_INODE_CONTROL_H
#define RT_INODE_CONTROL_H
#include <linux/types.h>
#include <linux/ioctl.h>
struct rt_inode_observation {
 __s32 descriptor, shared, result, has_mm;
 __u32 calls, errors;
 __u64 method, inode;
};
#define RT_INODE_CREATE _IOWR('I', 0x71, struct rt_inode_observation)
#define RT_INODE_OBSERVE _IOWR('I', 0x72, struct rt_inode_observation)
#define RT_INODE_RCU_BEGIN _IOWR('I', 0x73, struct rt_inode_observation)
#define RT_INODE_RCU_END _IOWR('I', 0x74, struct rt_inode_observation)
struct rt_regular_inode_observation {
 __s32 descriptor, has_mm;
 __u32 setattr_calls, getattr_calls, errors, mode;
 __u64 setattr_method, getattr_method, inode, size, blocks;
};
#define RT_INODE_REGULAR _IOWR('I', 0x75, struct rt_regular_inode_observation)
#endif
