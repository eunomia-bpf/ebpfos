/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_SIGABI_DATA_H
#define RT_SIGABI_DATA_H
#ifndef RT_VERSION
#define RT_VERSION 1
#endif
struct sigabi_observation {unsigned long long entered,completed,zero,nonzero,bad,held_entered,held_completed,first,last,work,busybox;};
struct sigabi_release {unsigned long long mask,pending,task,parent,progress,seen,cpu;};
extern struct sigabi_observation sigabi;
extern const volatile unsigned long long sigabi_tids[8],sigabi_signal_masks[8];
extern volatile struct sigabi_release sigabi_release_trace[8];
int rt_sigabi_hold(void);
#endif
