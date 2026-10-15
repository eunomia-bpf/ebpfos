/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_PENDING_DATA_H
#define RT_PENDING_DATA_H
#ifndef RT_VERSION
#define RT_VERSION 1
#endif
struct pending_observation {unsigned long long entered,completed,zero,nonzero,bad,held_entered,held_completed,first,last,work,busybox;};
struct pending_release {unsigned long long mask,pending,task,parent,progress,seen,cpu;};
extern struct pending_observation pending;
#endif
