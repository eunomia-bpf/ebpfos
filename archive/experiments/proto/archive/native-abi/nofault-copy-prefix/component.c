// SPDX-License-Identifier: GPL-2.0
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "abi.h"
struct task_struct { int rcu_read_lock_nesting; int pagefault_disabled; }
 __attribute__((preserve_access_index));
struct px3_compiled counts;
SEC("raw_tp/px3_copy_prefix_tp")
unsigned component(struct bpf_raw_tracepoint_args *ctx)
{
 /* Closed fixture indices; the map has all 32 slots of this mask. */
 unsigned readable = ctx->args[1] & 31, kind = ctx->args[2] & 1;
 unsigned phase = ctx->args[3] & 1;
 int expected_depth = ctx->args[4];
 volatile struct task_struct *task = bpf_get_current_task_btf();
 int before = task->pagefault_disabled, rcu_before = task->rcu_read_lock_nesting;
 unsigned char data[PX3_BUFFER];
 __builtin_memset(data, PX3_FILL, sizeof(data));
 long status = bpf_probe_read_kernel(data, COPY_SIZE, (const void *)ctx->args[0]);
 int rcu_after = task->rcu_read_lock_nesting, after = task->pagefault_disabled;
 struct px3_cell *cell = &counts.cell[kind][phase][readable];
 cell->status = status; cell->before = before; cell->after = after;
 cell->errors += status != (readable < COPY_SIZE ? -14 : 0);
#pragma unroll
 for (unsigned i = 0; i < PX3_BUFFER; i++) {
  unsigned char expected = i >= COPY_SIZE ? PX3_FILL :
                           status ? 0 : 0x80 - readable + i;
  cell->data[i] = data[i];
  cell->errors += data[i] != expected;
 }
 cell->depth_error += before != expected_depth || after != expected_depth;
 cell->rcu_error += rcu_before != (kind ? 1 : 2) || rcu_after != rcu_before;
 cell->faults += status != 0; cell->calls++;
 return 0;
}
char component_license[] SEC("license") = "GPL";
