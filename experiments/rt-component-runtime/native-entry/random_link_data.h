/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_RANDOM_LINK_DATA_H
#define RT_RANDOM_LINK_DATA_H
#ifndef RT_VERSION
#define RT_VERSION 1
#endif
struct random_link_observation {unsigned long long entered,completed,zero,nonzero,bad,held_entered,held_completed,first,last,work,busybox;};
struct random_link_release {unsigned long long mask,pending,task,parent,progress,seen,cpu;};
extern struct random_link_observation random_link;
extern const volatile unsigned long long random_link_tids[8],random_link_signal_masks[8];
extern volatile struct random_link_release random_link_release_trace[8];
int rt_random_link_hold(void);
#endif
