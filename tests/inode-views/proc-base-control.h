/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_PROC_BASE_CONTROL_H
#define RT_PROC_BASE_CONTROL_H
#include <linux/types.h>
#include <linux/ioctl.h>
struct rt_proc_base_observation {
 __s32 directory, cpu, has_mm;
 __u32 calls, positive, negative, errors;
 __u64 method, operations, inode;
};
#define RT_PROC_BASE_OBSERVE _IOWR('N', 0x79, struct rt_proc_base_observation)
#endif
