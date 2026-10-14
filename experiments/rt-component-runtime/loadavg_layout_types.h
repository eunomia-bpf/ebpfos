/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_LOADAVG_LAYOUT_TYPES_H
#define RT_LOADAVG_LAYOUT_TYPES_H
#include "loadavg_component.h"
struct rt_loadavg_record {struct rt_loadavg_storage state;};
struct rt_loadavg_record_v2 {unsigned long long reserved;struct rt_loadavg_storage state;};
extern struct rt_loadavg_record rt_loadavg_layout_old;
extern struct rt_loadavg_record_v2 rt_loadavg_layout_new;
int rt_migrate_forward(const struct rt_loadavg_record *,struct rt_loadavg_record_v2 *);
int rt_migrate_reverse(const struct rt_loadavg_record_v2 *,struct rt_loadavg_record *);
#endif
