/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_PLACEMENT_LAYOUT_TYPES_H
#define RT_PLACEMENT_LAYOUT_TYPES_H
#include "placement_component.h"
struct rt_placement_record {struct rt_placement_storage state;};
struct rt_placement_record_v2 {unsigned long long reserved;struct rt_placement_storage state;};
extern struct rt_placement_record rt_placement_layout_old;
extern struct rt_placement_record_v2 rt_placement_layout_new;
int rt_migrate_forward(const struct rt_placement_record *,struct rt_placement_record_v2 *);
int rt_migrate_reverse(const struct rt_placement_record_v2 *,struct rt_placement_record *);
#endif
