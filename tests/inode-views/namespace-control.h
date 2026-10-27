/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_NAMESPACE_CONTROL_H
#define RT_NAMESPACE_CONTROL_H
#include <linux/types.h>
#include <linux/ioctl.h>
struct rt_namespace_observation {
 __s32 directory, link, cpu, has_mm;
 __u32 calls, negative, errors;
 __u64 method, operations, inode, link_operations, namespace_operations;
};
#define RT_NAMESPACE_OBSERVE _IOWR('N', 0x78, struct rt_namespace_observation)
#endif
