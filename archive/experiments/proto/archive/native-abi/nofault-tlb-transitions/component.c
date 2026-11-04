// SPDX-License-Identifier: GPL-2.0
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "abi.h"
struct task_struct { int rcu_read_lock_nesting; int pagefault_disabled; }
 __attribute__((preserve_access_index));
struct px3_compiled counts;
SEC("raw_tp/px3_tlb_transitions_tp")
unsigned component(struct bpf_raw_tracepoint_args *ctx)
{
 unsigned index = ctx->args[1] & 127;
 __u64 expected = ctx->args[2], value = PX3_SENTINEL;
 long expected_status = ctx->args[3];
 int expected_depth = ctx->args[4], expected_rcu = ctx->args[5] + 1;
 volatile struct task_struct *task = bpf_get_current_task_btf();
 int before = task->pagefault_disabled, rcu_before = task->rcu_read_lock_nesting;
 long status = bpf_probe_read_kernel(&value, sizeof(value), (void *)ctx->args[0]);
 int rcu_after = task->rcu_read_lock_nesting, after = task->pagefault_disabled;
 struct px3_cell *cell = &counts.cell[index];
 cell->value = value; cell->status = status; cell->before = before; cell->after = after;
 cell->read_a += status == 0 && value == PX3_A;
 cell->read_b += status == 0 && value == PX3_B;
 cell->read_faults += status == -14;
 cell->stale_reads += status != expected_status || value != expected;
 /* Before invalidation, measure either physical page or a fault without
  * requiring native/helper calls to see the same cached translation. */
 cell->errors += (status != 0 && status != -14) ||
                 (status == 0 && value != PX3_A && value != PX3_B) ||
                 (status == -14 && value != 0);
 if (index & 8) cell->errors += status != expected_status || value != expected;
 cell->depth_error += before != expected_depth || after != expected_depth;
 cell->rcu_error += rcu_before != expected_rcu || rcu_after != rcu_before;
 cell->calls++;
 return 0;
}
char component_license[] SEC("license") = "GPL";
