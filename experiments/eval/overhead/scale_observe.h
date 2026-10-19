/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef SCALE_OBSERVE_H
#define SCALE_OBSERVE_H
#include <linux/types.h>
#define SCALE_SAMPLES 128
struct scale_config { __u32 argc, pointers, result_pointer, period; __u64 masks[5], result_mask; __u32 child, frame_arguments; __u32 frame_offsets[5]; };
struct scale_control { __u32 enabled, window; };
struct scale_sample { __u64 ns, args[5], result, pid_tgid; __u32 switched, reserved; __u64 child_calls, child_ns; };
struct scale_bucket {
 __u64 entries, exits, selected, completed, overwritten, unpaired, migrated, read_failed, omitted;
 __u32 count, reserved;
 struct scale_sample sample[SCALE_SAMPLES];
};
#endif
