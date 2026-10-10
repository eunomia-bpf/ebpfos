// SPDX-License-Identifier: GPL-2.0
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_core_read.h>
#include "abi.h"
struct timespec64 { __s64 tv_sec; } __attribute__((preserve_access_index));
struct task_struct { int rcu_read_lock_nesting; int pagefault_disabled; } __attribute__((preserve_access_index));
extern void *bpf_rdonly_cast(const void *address, __u32 type_id) __ksym;
struct px3_compiled counts;
SEC("raw_tp/px3_pf_scope_tp")
unsigned component(struct bpf_raw_tracepoint_args *ctx)
{
 /* The native fixture supplies exactly four case numbers, 0 through 3. */
 unsigned index = ctx->args[1] & 3, kind = ctx->args[2] & 1, phase = ctx->args[3];
 if (phase >= PX3_PHASES) return 0;
 int expected_depth = ctx->args[4]; /* Inherited explicit pagefault-disable count. */
 volatile struct task_struct *task = bpf_get_current_task_btf();
 int before = task->pagefault_disabled;
 int rcu_before = task->rcu_read_lock_nesting;
 const void *address = (const void *)ctx->args[0];
 __u64 value = PX3_INITIAL;
 long status = 0;
#if MODE == 1
 status = bpf_probe_read_kernel(&value, sizeof(value), address);
#else
 volatile struct timespec64 *typed = bpf_rdonly_cast(address,
                                bpf_core_type_id_kernel(struct timespec64));
 value = typed->tv_sec;
#endif
 int rcu_after = task->rcu_read_lock_nesting;
 int after = task->pagefault_disabled;
 struct px3_cell *cell = &counts.cell[kind][phase][index];
 if (!cell->calls) {
  cell->before_min = cell->before_max = before;
  cell->after_min = cell->after_max = after;
 }
 if (before < cell->before_min) cell->before_min = before;
 if (before > cell->before_max) cell->before_max = before;
 if (after < cell->after_min) cell->after_min = after;
 if (after > cell->after_max) cell->after_max = after;
 cell->value = value; cell->status = status;
 cell->errors += value != (index == 0 ? 0xa5a5a5a5a5a5a5a5ULL : 0);
#if MODE == 1
 cell->errors += status != (index >= 2 ? -14 : 0);
#endif
 cell->depth_error += before != expected_depth || after != expected_depth;
 cell->rcu_error += rcu_before != (kind ? 1 : 2) || rcu_after != rcu_before;
 cell->calls++;
 return 0;
}
char component_license[] SEC("license") = "GPL";
