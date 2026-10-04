/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef S_COMPOSED_BENCH_H
#define S_COMPOSED_BENCH_H
#include <linux/ioctl.h>
#include <linux/types.h>
/* Experimental measurement interface, not an eBPFOS publication API. */
struct s_bench_request {
    __u32 target, calls;
    __u64 args[12];
    __u64 elapsed_ns, checksum, result;
    /* Private profiling fixture: ordered TSC deltas, separate from timing. */
    __u64 stage_cycles[13], stamp_cycles;
    __u32 tsc_khz, profile;
};
#define S_BENCH_CALL _IOWR('S', 0, struct s_bench_request)
#endif
