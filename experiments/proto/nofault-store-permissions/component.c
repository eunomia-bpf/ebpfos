// SPDX-License-Identifier: GPL-2.0
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "abi.h"
struct task_struct { int rcu_read_lock_nesting; int pagefault_disabled; }
 __attribute__((preserve_access_index));
struct px3_compiled counts;
SEC("raw_tp/px3_store_permissions_tp")
unsigned component(struct bpf_raw_tracepoint_args *ctx)
{
 unsigned offset = ctx->args[1] & 31, kind = ctx->args[2] & 1;
 unsigned phase = ctx->args[3] & 1;
 int expected_depth = ctx->args[4];
 __u64 expected = ctx->args[5], value = 0;
 volatile struct task_struct *task = bpf_get_current_task_btf();
 int before = task->pagefault_disabled, rcu_before = task->rcu_read_lock_nesting;
 long status = bpf_probe_read_kernel(&value, sizeof(value), (void *)ctx->args[0]);
 int rcu_after = task->rcu_read_lock_nesting, after = task->pagefault_disabled;
 struct px3_cell *cell = &counts.cell[kind][phase][offset];
 cell->value = value; cell->status = status; cell->before = before; cell->after = after;
 cell->errors += status != 0 || value != expected;
 cell->depth_error += before != expected_depth || after != expected_depth;
 cell->rcu_error += rcu_before != (kind ? 1 : 2) || rcu_after != rcu_before;
 cell->calls++;
 return 0;
}
char component_license[] SEC("license") = "GPL";
