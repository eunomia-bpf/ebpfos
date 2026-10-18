/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_ENTRY_OBSERVE_H
#define RT_ENTRY_OBSERVE_H
#include <linux/types.h>
#define RT_CELL_TIMING_SAMPLES 2048
struct rt_cell_samples {
 __u64 entries, exits, total, omitted, unpaired, migrated, switched, entry_lost;
 __u64 recorded, record_omitted;
 __u32 count, reserved;
 __u64 duration[RT_CELL_TIMING_SAMPLES];
};
/* Scalar/void observations are classified from LLVM effects and native BTF. */
struct rt_observer_config { __u32 which, result_bits, scalar_differential; };
struct rt_pid_count_key { __u64 pid_tgid; __u32 slot,reserved; };
struct rt_record_key { __u32 slot,cpu,index; };
struct rt_scalar_event {
 __u32 slot,cpu;__u64 arguments[5],result,duration;__u32 arguments_count,result_status,argument_status,reserved;
};
#endif
