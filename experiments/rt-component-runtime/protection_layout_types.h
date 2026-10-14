/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_PROTECTION_LAYOUT_TYPES_H
#define RT_PROTECTION_LAYOUT_TYPES_H
#include "protection_component.h"
struct rt_protection_record {struct rt_protection_storage state;};
struct rt_protection_record_v2 {unsigned long long reserved;struct rt_protection_storage state;};
extern struct rt_protection_record rt_protection_layout_old;
extern struct rt_protection_record_v2 rt_protection_layout_new;
int rt_migrate_forward(const struct rt_protection_record *,struct rt_protection_record_v2 *);
int rt_migrate_reverse(const struct rt_protection_record_v2 *,struct rt_protection_record *);
#endif
