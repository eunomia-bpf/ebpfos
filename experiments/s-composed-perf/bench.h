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
/* Correctness fixture for an actual executor-root non-sleepable lease. */
struct s_lease_probe_request {
    __u64 object_id, role, entered_ns, exited_ns;
    __u32 usecs, state;
};
#define S_LEASE_HOLD _IOWR('S', 1, struct s_lease_probe_request)
#define S_LEASE_STATE _IOR('S', 2, struct s_lease_probe_request)
/* Hold a real typed scope after root release, before result commit. */
#define S_SCOPE_HOLD _IOWR('S', 3, struct s_bench_request)
#define S_SCOPE_STATE _IOR('S', 4, struct s_lease_probe_request)
#endif
