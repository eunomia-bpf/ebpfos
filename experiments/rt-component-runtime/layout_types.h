/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_LAYOUT_TYPES_H
#define RT_LAYOUT_TYPES_H
#include "minmax_fixture.h"
/* The new field defaults to zero; reverse migration refuses another value.
 * Prefix placement also moves every retained sample by eight bytes. */
#ifdef RT_LAYOUT_REORDER
struct minmax_sample_v2 {
 unsigned int v,t;
#ifdef RT_LAYOUT_GROW
 /* Reserve trailing storage without adding a source-visible value. */
 unsigned long long :64;
#endif
};
struct minmax_v2 { unsigned long long reserved; struct minmax_sample_v2 s[3]; };
#elif defined(RT_LAYOUT_PREFIX)
struct minmax_v2 { unsigned long long reserved; struct minmax_sample s[3]; };
#else
struct minmax_v2 { struct minmax_sample s[3]; unsigned long long reserved; };
#endif
struct rt_layout_old_storage { struct minmax objects[3]; };
struct rt_layout_new_storage { struct minmax_v2 objects[3]; };
extern struct rt_layout_old_storage rt_layout_old;
extern struct rt_layout_new_storage rt_layout_new;
int rt_migrate_forward(const struct minmax *,struct minmax_v2 *);
int rt_migrate_reverse(const struct minmax_v2 *,struct minmax *);
#endif
