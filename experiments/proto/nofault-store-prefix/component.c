// SPDX-License-Identifier: GPL-2.0
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_core_read.h>
#include "abi.h"
#if MODE == 1
struct timespec64 { __s64 tv_sec; } __attribute__((preserve_access_index));
extern void *bpf_rdonly_cast(const void *address, __u32 type_id) __ksym;
SEC("raw_tp/px3_store_prefix_tp")
unsigned component(struct bpf_raw_tracepoint_args *ctx)
{
 struct timespec64 *p = bpf_rdonly_cast((const void *)ctx->args[0],
                                      bpf_core_type_id_kernel(struct timespec64));
 p->tv_sec = 0x4746454443424140ULL;
 return 0;
}
#else
struct task_struct { int rcu_read_lock_nesting; int pagefault_disabled; }
 __attribute__((preserve_access_index));
struct px3_compiled counts;
SEC("raw_tp/px3_store_prefix_tp")
unsigned component(struct bpf_raw_tracepoint_args *ctx)
{
 unsigned writable = ctx->args[1] & 31, kind = ctx->args[2] & 1;
 unsigned phase = ctx->args[3] & 1;
 int expected_depth = ctx->args[4];
 volatile struct task_struct *task = bpf_get_current_task_btf();
 int before = task->pagefault_disabled, rcu_before = task->rcu_read_lock_nesting;
 unsigned char source[32] = {
  0x40,0x41,0x42,0x43,0x44,0x45,0x46,0x47,
  0x48,0x49,0x4a,0x4b,0x4c,0x4d,0x4e,0x4f,
  0x50,0x51,0x52,0x53,0x54,0x55,0x56,0x57,
  0x58,0x59,0x5a,0x5b,0x5c,0x5d,0x5e,0x5f};
 /* Deliberately unsuitable control: this helper is for user addresses. */
 long status = bpf_probe_write_user((void *)ctx->args[0], source, COPY_SIZE);
 int rcu_after = task->rcu_read_lock_nesting, after = task->pagefault_disabled;
 struct px3_cell *cell = &counts.cell[kind][phase][writable];
 cell->status = status; cell->before = before; cell->after = after;
 cell->errors += status != (kind ? -1 : -14);
 cell->depth_error += before != expected_depth || after != expected_depth;
 cell->rcu_error += rcu_before != (kind ? 1 : 2) || rcu_after != rcu_before;
 cell->calls++;
 return 0;
}
#endif
char component_license[] SEC("license") = "GPL";
