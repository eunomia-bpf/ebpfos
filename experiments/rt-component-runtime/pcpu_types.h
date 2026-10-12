/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_PCPU_TYPES_H
#define RT_PCPU_TYPES_H
/* Linux mm/percpu-internal.h. The original BTF is checked before loading. */
struct pcpu_block_md {
 int scan_hint,scan_hint_start,contig_hint,contig_hint_start;
 int left_free,right_free,first_free,nr_bits;
};
struct pcpu_block_md_v2 {
 unsigned long long reserved;
 int scan_hint,scan_hint_start,contig_hint,contig_hint_start;
 int left_free,right_free,first_free,nr_bits;
};
struct rt_layout_old_storage { struct pcpu_block_md objects[3]; };
struct rt_layout_new_storage { struct pcpu_block_md_v2 objects[3]; };
extern struct rt_layout_old_storage rt_layout_old;
extern struct rt_layout_new_storage rt_layout_new;
int rt_migrate_forward(const struct pcpu_block_md *,struct pcpu_block_md_v2 *);
int rt_migrate_reverse(const struct pcpu_block_md_v2 *,struct pcpu_block_md *);
#endif
