/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef PTVIEW_FIXTURE_H
#define PTVIEW_FIXTURE_H
#include <linux/types.h>
#include <linux/ioctl.h>
#define L8_CAPS _IOR('8', 9, struct l8_caps)
struct l8_caps { __u64 cr3, cr4; __u32 pcid, invpcid, pti, la57; };
#define L8_BIND _IO('8', 1)
#define L8_PROBE _IOR('8', 2, struct l8_probe)
#define L8_QUEUE _IO('8', 3)
#define L8_RELEASE _IO('8', 4)
#define L8_WORK _IOR('8', 5, struct l8_work_result)
#define L8_LAZY_START _IO('8', 7)
#define L8_LAZY_END _IOR('8', 8, struct l8_lazy_result)
struct l8_lazy_result { __s64 before, after; };
#define L8_BENCH _IOWR('8', 6, struct l8_bench)
struct l8_probe {
 __u64 table_va, entry_va, table_leaf, entry_leaf;
 __u64 original_table_leaf, original_entry_leaf, neighbour_leaf;
 __u64 before_table_leaf, before_entry_leaf, original_neighbour_leaf;
 __u64 reads, direct_result, same_view_token, cross_page_value, cross_page_neighbours;
};
struct l8_work_result {
 __s64 work, worker_after, timer_global, timer_selected, timer_after, hardirq_global, hardirq_context;
};
struct l8_bench {
 __u32 arm, iterations;
 __u64 ns, cycles, dtlb, itlb, checksum;
 __u64 boundary_cycles, instruction_probe_cycles, data_probe_cycles;
 __s32 dtlb_error, itlb_error;
};
#endif
