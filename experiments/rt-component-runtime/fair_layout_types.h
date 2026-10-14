/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_FAIR_LAYOUT_TYPES_H
#define RT_FAIR_LAYOUT_TYPES_H
#include "fair_component.h"
struct rt_fair_record {struct rt_fair_storage state;};
struct rt_fair_record_v2 {unsigned long long reserved;struct rt_fair_storage state;};
extern struct rt_fair_record rt_fair_layout_old;
extern struct rt_fair_record_v2 rt_fair_layout_new;
int rt_migrate_forward(const struct rt_fair_record *,struct rt_fair_record_v2 *);
int rt_migrate_reverse(const struct rt_fair_record_v2 *,struct rt_fair_record *);
#endif
