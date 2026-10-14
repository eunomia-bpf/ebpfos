/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_VMA_LAYOUT_TYPES_H
#define RT_VMA_LAYOUT_TYPES_H
#include "vma_component.h"
struct rt_vma_record {struct rt_vma_storage state;};
struct rt_vma_record_v2 {unsigned long long reserved;struct rt_vma_storage state;};
extern struct rt_vma_record rt_vma_layout_old;
extern struct rt_vma_record_v2 rt_vma_layout_new;
int rt_migrate_forward(const struct rt_vma_record *,struct rt_vma_record_v2 *);
int rt_migrate_reverse(const struct rt_vma_record_v2 *,struct rt_vma_record *);
#endif
