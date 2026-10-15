/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_TRACEFS_DATA_H
#define RT_TRACEFS_DATA_H
#ifndef RT_VERSION
#define RT_VERSION 1
#endif
struct tracefs_observation {unsigned long long entered,completed,zero,nonzero,bad,held_entered,held_completed,first,last,work,busybox;};
struct tracefs_release {unsigned long long mask,pending,task,parent,progress,seen,cpu;};
extern struct tracefs_observation tracefs;
extern const volatile unsigned long long tracefs_tids[8],tracefs_signal_masks[8];
extern volatile struct tracefs_release tracefs_release_trace[8];
int rt_tracefs_hold(void);
#endif
