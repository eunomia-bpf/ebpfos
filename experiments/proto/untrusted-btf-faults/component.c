// SPDX-License-Identifier: GPL-2.0
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_core_read.h>
#include "abi.h"
struct timespec64 { __s64 tv_sec; } __attribute__((preserve_access_index));
extern void *bpf_rdonly_cast(const void *address, __u32 type_id) __ksym;
struct px3_compiled counts;
SEC("raw_tp/px3_btf_fault_tp")
unsigned component(struct bpf_raw_tracepoint_args *ctx)
{
 unsigned index = ctx->args[1];
 if (index >= PX3_CASES) return 0;
 const void *address = (const void *)ctx->args[0];
 __u64 value = PX3_INITIAL;
 long status = 0;
#if MODE == 1
 status = bpf_probe_read_kernel(&value, sizeof(value), address);
#elif MODE == 2
 value = ((struct timespec64 *)address)->tv_sec;
#else
 struct timespec64 *typed = bpf_rdonly_cast(address,
                                bpf_core_type_id_kernel(struct timespec64));
#if MODE == 3
 typed->tv_sec = 0;
#else
 value = typed->tv_sec;
#endif
#endif
 struct px3_cell *cell = &counts.cell[index];
 cell->value = value;
 cell->status = status;
 cell->errors += value != (ctx->args[3] ? 0 : ctx->args[2]);
#if MODE == 1
 cell->errors += status != (ctx->args[3] ? -14 : 0);
#endif
 cell->calls++;
 return 0;
}
char component_license[] SEC("license") = "GPL";
