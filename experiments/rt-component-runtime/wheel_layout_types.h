/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_WHEEL_LAYOUT_TYPES_H
#define RT_WHEEL_LAYOUT_TYPES_H
#include "wheel_component.h"
struct rt_wheel_record_v2 {unsigned long long reserved;unsigned long bucket_expiry;long index;};
extern struct rt_wheel_record rt_wheel_layout_old;
extern struct rt_wheel_record_v2 rt_wheel_layout_new;
int rt_migrate_forward(const struct rt_wheel_record *,struct rt_wheel_record_v2 *);
int rt_migrate_reverse(const struct rt_wheel_record_v2 *,struct rt_wheel_record *);
#endif
