/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_SEGCBLIST_LAYOUT_TYPES_H
#define RT_SEGCBLIST_LAYOUT_TYPES_H
#include "segcblist_component.h"
struct rt_segcblist_record {struct rt_segcblist_storage state;};
struct rt_segcblist_record_v2 {unsigned long long reserved;struct rt_segcblist_storage state;};
extern struct rt_segcblist_record rt_segcblist_layout_old;
extern struct rt_segcblist_record_v2 rt_segcblist_layout_new;
int rt_migrate_forward(const struct rt_segcblist_record *,struct rt_segcblist_record_v2 *);
int rt_migrate_reverse(const struct rt_segcblist_record_v2 *,struct rt_segcblist_record *);
#endif
