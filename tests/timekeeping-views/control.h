/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_TIME_CONTROL_H
#define RT_TIME_CONTROL_H
#include <linux/types.h>
#include <linux/ioctl.h>
struct rt_time_observation {
 __u32 cpu, time_calls, interval_calls, errors, has_mm, policy, order, tables_unchanged;
 __u64 clock_method, clock_target, interval_method, interval_target;
 __u64 array, cells[3], classes[5], probes[4], interval, tick_nsec;
 __s64 input, expected[3], returned[3];
};
#define RT_TIME_OBSERVE _IOWR('T', 0x51, struct rt_time_observation)
#define RT_TIME_DISARM _IO('C', 0x7c)
#endif
