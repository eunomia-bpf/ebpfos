/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_OWNER_DATA_H
#define RT_OWNER_DATA_H
#ifndef RT_VERSION
#define RT_VERSION 1
#endif
struct owner_observation {unsigned long long entered,completed,zero,nonzero,bad,held_entered,held_completed,first,last,work,busybox;};
extern struct owner_observation owner;
#endif
