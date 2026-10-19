// SPDX-License-Identifier: GPL-2.0-only
// Removable call observer. Both timestamps use the monotonic kernel clock.
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_core_read.h>
#include "scale_observe.h"
const volatile struct scale_config configuration = {};
struct task_struct { unsigned long nvcsw, nivcsw; } __attribute__((preserve_access_index));
// Per-task LIFO pairing also covers IRQ routines that legitimately change
// interrupt nesting between their own entry and return.
struct key { __u64 task; };
struct start { __u64 begin, epoch, args[5]; __u32 cpu, window, valid, child_depth; __u64 child_begin, child_calls, child_ns; };
#define SCALE_DEPTH 8
struct stack_state { struct start frames[SCALE_DEPTH]; __u32 depth, overflow, window, reserved; };
struct { __uint(type, BPF_MAP_TYPE_LRU_HASH); __uint(max_entries, 1024);
 __type(key, struct key); __type(value, struct stack_state); } starts SEC(".maps");
struct { __uint(type, BPF_MAP_TYPE_ARRAY); __uint(max_entries, 1);
 __type(key, __u32); __type(value, struct stack_state); } empty_stack SEC(".maps");
struct { __uint(type, BPF_MAP_TYPE_ARRAY); __uint(max_entries, 1);
 __type(key, __u32); __type(value, struct scale_control); } control SEC(".maps");
struct { __uint(type, BPF_MAP_TYPE_PERCPU_ARRAY); __uint(max_entries, 1);
 __type(key, __u32); __type(value, struct scale_bucket); } buckets SEC(".maps");
static __always_inline int epoch(__u64 *out) {
 // Read the verifier's typed current-task pointer directly. A no-fault helper
 // here would recursively call a function that this observer may be measuring.
 struct task_struct *p = bpf_get_current_task_btf();
 *out = __builtin_preserve_access_index(p->nvcsw) +
        __builtin_preserve_access_index(p->nivcsw);
 return 0;
}
SEC("fentry") int enter(void *ctx) {
 __u32 zero = 0, cpu = bpf_get_smp_processor_id();
 struct scale_control *ctl = bpf_map_lookup_elem(&control, &zero);
 if (!ctl || !ctl->enabled) return 0;
 if (configuration.child) {
  struct key k = {bpf_get_current_task()}; struct stack_state *stack = bpf_map_lookup_elem(&starts, &k);
  if (!stack || stack->window != ctl->window || !stack->depth || stack->depth > SCALE_DEPTH || stack->overflow) return 0;
  struct start *s = &stack->frames[stack->depth - 1]; if (!s->valid) return 0;
  ++s->child_calls; if (!s->child_depth++) s->child_begin = bpf_ktime_get_ns();
  return 0;
 }
 struct scale_bucket *b = bpf_map_lookup_elem(&buckets, &zero); if (!b) return 0;
 ++b->entries;
 struct key k = {bpf_get_current_task()};
 struct stack_state *stack = bpf_map_lookup_elem(&starts, &k);
 if (!stack) {
  struct stack_state *empty = bpf_map_lookup_elem(&empty_stack, &zero);
  if (empty) bpf_map_update_elem(&starts, &k, empty, BPF_NOEXIST);
  stack = bpf_map_lookup_elem(&starts, &k);
 }
 if (!stack) { ++b->read_failed; return 0; }
 if (stack->window != ctl->window) { stack->depth = 0; stack->overflow = 0; stack->window = ctl->window; }
 __u32 depth = stack->depth;
 if (depth >= SCALE_DEPTH) { ++stack->overflow; ++b->overwritten; return 0; }
 stack->depth = depth + 1;
 struct start *s = &stack->frames[depth];
 s->valid = 0;
 s->child_depth = 0; s->child_begin = 0; s->child_calls = 0; s->child_ns = 0;
 if (configuration.period > 1 && bpf_get_prandom_u32() % configuration.period) return 0;
 ++b->selected;
 if (epoch(&s->epoch)) { ++b->read_failed; return 0; }
 __u64 frame = 0;
 if (configuration.frame_arguments && bpf_get_func_arg(ctx, 0, &frame)) { ++b->read_failed; return 0; }
 #pragma unroll
 for (int i = 0; i < 5; ++i) {
  __u64 value = 0;
  if (i < configuration.argc) {
   int rc = configuration.frame_arguments ?
    bpf_probe_read_kernel(&value, sizeof(value), (const char *)frame + configuration.frame_offsets[i]) :
    bpf_get_func_arg(ctx, i, &value);
   if (rc) { ++b->read_failed; return 0; }
  }
  s->args[i] = configuration.pointers & (1u << i) ? value != 0 : value & configuration.masks[i];
 }
 s->window = ctl->window; s->cpu = cpu; s->begin = bpf_ktime_get_ns(); s->valid = 1;
 return 0;
}
SEC("fexit") int leave(void *ctx) {
 __u64 end = bpf_ktime_get_ns(); __u32 zero = 0, cpu = bpf_get_smp_processor_id();
 struct scale_control *ctl = bpf_map_lookup_elem(&control, &zero);
 if (!ctl || !ctl->enabled) return 0;
 if (configuration.child) {
  struct key k = {bpf_get_current_task()}; struct stack_state *stack = bpf_map_lookup_elem(&starts, &k);
  if (!stack || stack->window != ctl->window || !stack->depth || stack->depth > SCALE_DEPTH || stack->overflow) return 0;
  struct start *s = &stack->frames[stack->depth - 1]; if (!s->valid || !s->child_depth) return 0;
  if (!--s->child_depth && end >= s->child_begin) s->child_ns += end - s->child_begin;
  return 0;
 }
 struct scale_bucket *b = bpf_map_lookup_elem(&buckets, &zero); if (!b) return 0;
 ++b->exits;
 struct key k = {bpf_get_current_task()}; struct stack_state *stack = bpf_map_lookup_elem(&starts, &k);
 if (!stack || stack->window != ctl->window) { ++b->unpaired; return 0; }
 if (stack->overflow) { --stack->overflow; return 0; }
 __u32 depth = stack->depth;
 if (!depth || depth > SCALE_DEPTH) { ++b->unpaired; return 0; }
 --depth; stack->depth = depth;
 struct start *s = &stack->frames[depth];
 if (!s->valid) return 0;
 s->valid = 0;
 if (s->window != ctl->window) { ++b->unpaired; return 0; }
 if (s->cpu != cpu) { ++b->migrated; return 0; }
 __u64 after = 0;
 if (end < s->begin || epoch(&after)) { ++b->read_failed; return 0; }
 __u64 seen = ++b->completed, index = b->count;
 if (index >= SCALE_SAMPLES) { ++b->omitted; index = ((__u64)bpf_get_prandom_u32()) % seen; }
 if (index < SCALE_SAMPLES) {
  struct scale_sample *v = &b->sample[index];
  v->ns = end - s->begin; v->switched = after != s->epoch; v->pid_tgid = bpf_get_current_pid_tgid();
  v->child_calls = s->child_calls; v->child_ns = s->child_ns;
  #pragma unroll
  for (int i = 0; i < 5; ++i) v->args[i] = s->args[i];
  __u64 result = 0; bpf_get_func_ret(ctx, &result);
  v->result = configuration.result_pointer ? result != 0 : result & configuration.result_mask;
  if (b->count < SCALE_SAMPLES) ++b->count;
 }
 return 0;
}
char LICENSE[] SEC("license") = "GPL";
