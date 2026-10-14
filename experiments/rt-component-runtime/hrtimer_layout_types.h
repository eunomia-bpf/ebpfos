/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_HRTIMER_LAYOUT_TYPES_H
#define RT_HRTIMER_LAYOUT_TYPES_H
#include "hrtimer_component.h"
struct rt_hrtimer_record {struct rt_hrtimer_storage state;};
struct rt_hrtimer_record_v2 {unsigned long long reserved;struct rt_hrtimer_storage state;};
extern struct rt_hrtimer_record rt_hrtimer_layout_old;
extern struct rt_hrtimer_record_v2 rt_hrtimer_layout_new;
int rt_migrate_forward(const struct rt_hrtimer_record *,struct rt_hrtimer_record_v2 *);
int rt_migrate_reverse(const struct rt_hrtimer_record_v2 *,struct rt_hrtimer_record *);
#endif
