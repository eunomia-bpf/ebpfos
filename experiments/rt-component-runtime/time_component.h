/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_TIME_COMPONENT_H
#define RT_TIME_COMPONENT_H
#include <linux/types.h>
typedef __s64 time64_t;
struct timespec64 {time64_t tv_sec;long tv_nsec;};
struct rt_time_request {long long seconds,nanoseconds;struct timespec64 result;unsigned hold,before,after;};
struct rt_time_hold {unsigned long long entered,stop,timed_out;};
extern struct timespec64 rt_time_owned;
extern volatile struct rt_time_hold rt_time_hold;
int rt_time_entry(struct rt_time_request *);
#endif
