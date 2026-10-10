/* SPDX-License-Identifier: GPL-2.0 */
#ifndef PX3_SCRATCH_ABI_H
#define PX3_SCRATCH_ABI_H
#include <linux/types.h>
#define PX3_ROUNDS 7
#define PX3_CALLS 100000
#define PX3_VARIANTS 3
#define PX3_SAMPLES (2 * PX3_ROUNDS * PX3_VARIANTS)
struct px3_cell { __u64 value; char pad[56]; } __attribute__((aligned(64)));
struct px3_memory {
 struct px3_cell common;
 __u64 packed[4]; char pad[32];
 struct px3_cell separate[4];
};
#define PX3_MEMORY_INIT { .common = {.value = 0x11}, \
 .packed = {0x21, 0x22, 0x23, 0x24}, \
 .separate = {{.value = 0x31}, {.value = 0x32}, {.value = 0x33}, {.value = 0x34}} }
struct px3_worker_result {
 __u64 start_ns, end_ns, errors, calls;
 __u32 cpu_before, cpu_after;
};
struct px3_sample {
 __u32 active, round, variant, reserved;
 struct px3_worker_result worker[4];
};
struct px3_request {
 __s32 program_fd, map_fd;
 __u32 compiled, base_mod64;
 __u64 values_changed;
 struct px3_sample samples[PX3_SAMPLES];
};
#define PX3_RUN _IOWR(0xe4, 1, struct px3_request)
#endif
