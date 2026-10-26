/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_SCHED_TRACE_H
#define RT_SCHED_TRACE_H
#include <linux/types.h>
#include <linux/ioctl.h>
struct rt_sched_trace {
 __u64 address[4], calls[4][4];
 __u32 count;
};
#define RT_SCHED_TRACE_START _IO('T', 0x71)
#define RT_SCHED_TRACE_READ _IOR('T', 0x72, struct rt_sched_trace)
#endif
