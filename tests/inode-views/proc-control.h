/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_PROC_CONTROL_H
#define RT_PROC_CONTROL_H
#include <linux/types.h>
#include <linux/ioctl.h>
struct rt_proc_observation {
 __s32 descriptor, has_mm;
 __u32 denied_calls, empty_calls, errors;
 __u64 method, operations, inode;
};
#define RT_PROC_OBSERVE _IOWR('P', 0x77, struct rt_proc_observation)
#endif
