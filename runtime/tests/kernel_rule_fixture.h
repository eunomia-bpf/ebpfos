/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef L6_FIXTURE_H
#define L6_FIXTURE_H
#include <linux/types.h>
#define L6_STEP 0x600
#define L6_QUIESCENT 0x601
#define L6_PREPARE 0x602
#define L6_ASYNC 0x603
#define L6_ID 0x604
#define L6_COST 0x605
#define L6_ORPHAN 0x606
#define L6_INNER 0x607
#define L6_CURRENT 0x608
#define L6_RESERVED 0x609
struct l6_cost {
 __u64 native_ns, cached_ns, iterations, result;
 __u64 native_cycles, cached_cycles, native_instructions, cached_instructions;
 __u64 native_enabled, native_running, cached_enabled, cached_running;
 __u64 order;
 __u64 bound_fields;
};
#endif
