/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_FILEREF_LAYOUT_TYPES_H
#define RT_FILEREF_LAYOUT_TYPES_H
#include "fileref_component.h"
// Only this live reference object changes layout. File and credential storage
// retains its allocation, type version and complete non-RCU/RCU union state.
struct rt_fileref_live {
 file_ref_t reference;
 file_ref_t *target;
 const file_ref_t *const_target;
 void *opaque_target;
 file_ref_t *anchor;
 struct rt_fileref_view view;
 unsigned long marker;
} __attribute__((aligned(64)));
struct rt_fileref_record {struct rt_fileref_live state;};
struct rt_fileref_record_v2 {unsigned long long reserved;struct rt_fileref_live state;};
extern struct rt_fileref_record rt_fileref_layout_old;
extern struct rt_fileref_record_v2 rt_fileref_layout_new;
struct rt_fileref_inspection {unsigned layout,flags;};
int rt_fileref_inspect(struct rt_fileref_inspection *);
int rt_migrate_forward(const struct rt_fileref_record *,struct rt_fileref_record_v2 *);
int rt_migrate_reverse(const struct rt_fileref_record_v2 *,struct rt_fileref_record *);
#endif
