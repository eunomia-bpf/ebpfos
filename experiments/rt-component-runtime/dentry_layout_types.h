/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_DENTRY_LAYOUT_TYPES_H
#define RT_DENTRY_LAYOUT_TYPES_H
#include "dentry_component.h"
struct rt_dentry_record {struct rt_dentry_storage state;};
struct rt_dentry_record_v2 {unsigned long long reserved;struct rt_dentry_storage state;};
extern struct rt_dentry_record rt_dentry_layout_old;
extern struct rt_dentry_record_v2 rt_dentry_layout_new;
int rt_migrate_forward(const struct rt_dentry_record *,struct rt_dentry_record_v2 *);
int rt_migrate_reverse(const struct rt_dentry_record_v2 *,struct rt_dentry_record *);
#endif
