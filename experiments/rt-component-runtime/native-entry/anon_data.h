/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_ANON_DATA_H
#define RT_ANON_DATA_H
#ifndef RT_VERSION
#define RT_VERSION 1
#endif
struct anon_observation {unsigned long long entered,completed,zero,nonzero,bad,held_entered,held_completed,first,last,work,busybox;};
struct anon_release {unsigned long long mask,pending,task,parent,progress,seen,cpu;};
extern struct anon_observation anon;
extern const volatile unsigned long long anon_tids[8],anon_signal_masks[8];
extern volatile struct anon_release anon_release_trace[8];
int rt_anon_hold(void);
#endif
