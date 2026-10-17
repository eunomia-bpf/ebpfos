// SPDX-License-Identifier: GPL-2.0
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_core_read.h>
#include "abi.h"
struct timespec64 { __s64 tv_sec; } __attribute__((preserve_access_index));
extern void *bpf_rdonly_cast(const void *address, __u32 type_id) __ksym;
struct px3_compiled counts;
SEC("raw_tp/px3_fault_store_tp")
unsigned component(struct bpf_raw_tracepoint_args *ctx)
{
 unsigned index = ctx->args[1];
 if (index >= PX3_CASES) return 0;
 struct px3_cell *cell = &counts.cell[index];
 cell->destination = PX3_OUTPUT_INITIAL;
 const void *address = (const void *)ctx->args[0];
 __u64 value = PX3_SOURCE_INITIAL;
 long status;
#if MODE == 0
 status = bpf_probe_read_kernel(&value, sizeof(value), address);
#else
 struct timespec64 *typed = bpf_rdonly_cast(address,
                                bpf_core_type_id_kernel(struct timespec64));
 value = typed->tv_sec;
#if MODE == 1
 status = 0; /* Deliberately wrong: read admission means success. */
#elif MODE == 2
 status = value == 0; /* Deliberately wrong: zero means fault. */
#elif MODE == 3
 status = value == PX3_SOURCE_INITIAL; /* Deliberately wrong: sentinel means fault. */
#else
 status = value == PX3_OUTPUT_INITIAL; /* Deliberately wrong: unchanged means fault. */
#endif
#endif
 if (!status) {
  cell->destination = value;
  cell->writes++;
 }
 cell->value = value;
 cell->status = status;
 cell->disagree += cell->destination != ctx->args[2];
 cell->calls++;
 return 0;
}
char component_license[] SEC("license") = "GPL";
