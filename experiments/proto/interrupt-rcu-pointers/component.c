// SPDX-License-Identifier: GPL-2.0
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "abi.h"

/* CO-RE relocates these members against the running kernel's BTF.
 * Only the members used by this experiment are declared. */
struct task_struct {
 int tgid;
 struct task_struct *real_parent;
 int rcu_read_lock_nesting;
} __attribute__((preserve_access_index));
extern void bpf_rcu_read_lock(void) __ksym;
extern void bpf_rcu_read_unlock(void) __ksym;
struct {
 __uint(type, BPF_MAP_TYPE_TASK_STORAGE);
 __uint(map_flags, BPF_F_NO_PREALLOC);
 __type(key, int);
 __type(value, int);
} storage SEC(".maps");

struct px3_compiled counts;
SEC("raw_tp/px3_rcu_entry_tp")
unsigned component(struct bpf_raw_tracepoint_args *ctx)
{
 unsigned seed = ctx->args[0], kind = ctx->args[1] & 1, phase = ctx->args[2];
 unsigned expected = ctx->args[3];
 /* __bpf_trace_run supplies one explicit RCU level beyond the native caller. */
 int expected_depth = ctx->args[4] + 1;
 if (phase >= PX3_PHASES) return 0;
 struct task_struct *task = bpf_get_current_task_btf();
 int before = task->rcu_read_lock_nesting;
#if MODE != 0
 bpf_rcu_read_lock();
#endif
 int inside = task->rcu_read_lock_nesting;
 struct task_struct *parent;
#if MODE == 3
 bpf_rcu_read_unlock();
 parent = task->real_parent;
#else
 parent = task->real_parent;
#if MODE == 4
 bpf_rcu_read_unlock();
#endif
#endif
#if MODE == 2
 bpf_rcu_read_unlock();
#endif
 unsigned value = 0xffffffff;
 unsigned storage_error = 0;
 if (parent) {
#if MODE != 2
  int initial = 74565;
  int *stored = bpf_task_storage_get(&storage, parent, &initial,
                                    BPF_LOCAL_STORAGE_GET_F_CREATE);
  storage_error = !stored || *stored != initial;
#endif
  value = (seed ^ (task->tgid * 33) ^ parent->tgid) & 0x7fffffff;
 }
#if MODE == 1
 bpf_rcu_read_unlock();
#endif
 int after = task->rcu_read_lock_nesting;
 struct px3_cell *cell = &counts.cell[kind][phase];
 if (!cell->calls) {
  cell->before_min = cell->before_max = before;
  cell->inside_min = cell->inside_max = inside;
  cell->after_min = cell->after_max = after;
 }
 if (before < cell->before_min) cell->before_min = before;
 if (before > cell->before_max) cell->before_max = before;
 if (inside < cell->inside_min) cell->inside_min = inside;
 if (inside > cell->inside_max) cell->inside_max = inside;
 if (after < cell->after_min) cell->after_min = after;
 if (after > cell->after_max) cell->after_max = after;
 cell->wrong_value += value != expected;
 cell->storage_error += storage_error;
 cell->depth_error += before != expected_depth ||
                      inside != expected_depth + (MODE != 0) || after != expected_depth;
 cell->calls++;
 return 0;
}
char component_license[] SEC("license") = "GPL";
