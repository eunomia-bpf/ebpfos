/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_SIGNAL_LAYOUT_TYPES_H
#define RT_SIGNAL_LAYOUT_TYPES_H
#include "signal_component.h"
struct rt_signal_record {struct rt_signal_storage state;};
struct rt_signal_record_v2 {unsigned long long reserved;struct rt_signal_storage state;};
extern struct rt_signal_record rt_signal_layout_old;
extern struct rt_signal_record_v2 rt_signal_layout_new;
int rt_migrate_forward(const struct rt_signal_record *,struct rt_signal_record_v2 *);
int rt_migrate_reverse(const struct rt_signal_record_v2 *,struct rt_signal_record *);
#endif
