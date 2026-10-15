/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_TIMESTAMP_DATA_H
#define RT_TIMESTAMP_DATA_H
#ifndef RT_VERSION
#define RT_VERSION 1
#endif
struct timestamp_observation {unsigned long long entered,completed,zero,nonzero,bad,held_entered,held_completed,first,last,work,busybox;};
struct timestamp_release {unsigned long long mask,pending,task,parent,progress,seen,cpu;};
extern struct timestamp_observation timestamp;
extern const volatile unsigned long long timestamp_tids[8],timestamp_signal_masks[8];
extern volatile struct timestamp_release timestamp_release_trace[8];
int rt_timestamp_hold(void);
#endif
