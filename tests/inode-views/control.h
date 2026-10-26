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
#endif
