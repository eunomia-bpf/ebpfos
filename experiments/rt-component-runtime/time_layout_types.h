/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_TIME_LAYOUT_TYPES_H
#define RT_TIME_LAYOUT_TYPES_H
#include "time_component.h"
struct timespec64_v2 {unsigned long long reserved;time64_t tv_sec;long tv_nsec;};
extern struct timespec64 rt_time_layout_old;
extern struct timespec64_v2 rt_time_layout_new;
int rt_migrate_forward(const struct timespec64 *,struct timespec64_v2 *);
int rt_migrate_reverse(const struct timespec64_v2 *,struct timespec64 *);
#endif
