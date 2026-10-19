// SPDX-License-Identifier: GPL-2.0-only
// Removable call observer. Both timestamps use the monotonic kernel clock.
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_core_read.h>
#include "scale_observe.h"
const volatile struct scale_config configuration = {};
struct task_struct { unsigned long nvcsw, nivcsw; } __attribute__((preserve_access_index));
extern const void __per_cpu_offset __ksym;
extern const void __preempt_count __ksym;
struct key { __u64 task; __u32 context, reserved; };
struct start { __u64 begin, epoch, args[5]; __u32 cpu, window, valid, reserved; };
struct { __uint(type, BPF_MAP_TYPE_LRU_HASH); __uint(max_entries, 1024);
 __type(key, struct key); __type(value, struct start); } starts SEC(".maps");
struct { __uint(type, BPF_MAP_TYPE_ARRAY); __uint(max_entries, 1);
 __type(key, __u32); __type(value, struct scale_control); } control SEC(".maps");
struct { __uint(type, BPF_MAP_TYPE_PERCPU_ARRAY); __uint(max_entries, 1);
 __type(key, __u32); __type(value, struct scale_bucket); } buckets SEC(".maps");
static __always_inline int identity(struct key *k, __u32 cpu) {
 __u64 offset = 0; __u32 context = 0;
 if (bpf_probe_read_kernel(&offset, sizeof(offset), (const char *)&__per_cpu_offset + cpu * 8) ||
     bpf_probe_read_kernel(&context, sizeof(context), (void *)((__u64)&__preempt_count + offset))) return -1;
 k->task = bpf_get_current_task(); k->context = context & 0x7fffff00; return 0;
}
static __always_inline int epoch(__u64 address, __u64 *out) {
 struct task_struct *p = (void *)address; unsigned long a = 0, b = 0;
 if (bpf_core_read(&a, sizeof(a), &p->nvcsw) || bpf_core_read(&b, sizeof(b), &p->nivcsw)) return -1;
 *out = a + b; return 0;
}
SEC("fentry") int enter(void *ctx) {
 __u32 zero = 0, cpu = bpf_get_smp_processor_id();
 struct scale_control *ctl = bpf_map_lookup_elem(&control, &zero);
 if (!ctl || !ctl->enabled) return 0;
 struct scale_bucket *b = bpf_map_lookup_elem(&buckets, &zero); if (!b) return 0;
 ++b->entries;
 struct key k = {}; if (identity(&k, cpu)) { ++b->read_failed; return 0; }
 struct start empty = {}, *s = bpf_map_lookup_elem(&starts, &k);
 if (!s) { bpf_map_update_elem(&starts, &k, &empty, BPF_NOEXIST); s = bpf_map_lookup_elem(&starts, &k); }
 if (!s) { ++b->read_failed; return 0; }
 if (s->valid && s->window == ctl->window) ++b->overwritten;
 s->valid = 0;
 if (configuration.period > 1 && bpf_get_prandom_u32() % configuration.period) return 0;
 ++b->selected;
 if (epoch(k.task, &s->epoch)) { ++b->read_failed; return 0; }
 #pragma unroll
 for (int i = 0; i < 5; ++i) {
  __u64 value = 0;
  if (i < configuration.argc && bpf_get_func_arg(ctx, i, &value)) { ++b->read_failed; return 0; }
  s->args[i] = configuration.pointers & (1u << i) ? value != 0 : value & configuration.masks[i];
 }
 s->window = ctl->window; s->cpu = cpu; s->begin = bpf_ktime_get_ns(); s->valid = 1;
 return 0;
}
SEC("fexit") int leave(void *ctx) {
 __u64 end = bpf_ktime_get_ns(); __u32 zero = 0, cpu = bpf_get_smp_processor_id();
 struct scale_control *ctl = bpf_map_lookup_elem(&control, &zero);
 if (!ctl || !ctl->enabled) return 0;
 struct scale_bucket *b = bpf_map_lookup_elem(&buckets, &zero); if (!b) return 0;
 ++b->exits;
 struct key k = {}; if (identity(&k, cpu)) { ++b->read_failed; return 0; }
 struct start *s = bpf_map_lookup_elem(&starts, &k);
 // Unsampled calls normally have no timestamp. They are not lost samples.
 if (!s || !s->valid) return 0;
 s->valid = 0;
 if (s->window != ctl->window) { ++b->unpaired; return 0; }
 if (s->cpu != cpu) { ++b->migrated; return 0; }
 __u64 after = 0;
 if (end < s->begin || epoch(k.task, &after)) { ++b->read_failed; return 0; }
 __u64 seen = ++b->completed, index = b->count;
 if (index >= SCALE_SAMPLES) { ++b->omitted; index = ((__u64)bpf_get_prandom_u32()) % seen; }
 if (index < SCALE_SAMPLES) {
  struct scale_sample *v = &b->sample[index];
  v->ns = end - s->begin; v->switched = after != s->epoch; v->pid_tgid = bpf_get_current_pid_tgid();
  #pragma unroll
  for (int i = 0; i < 5; ++i) v->args[i] = s->args[i];
  __u64 result = 0; bpf_get_func_ret(ctx, &result);
  v->result = configuration.result_pointer ? result != 0 : result & configuration.result_mask;
  if (b->count < SCALE_SAMPLES) ++b->count;
 }
 return 0;
}
char LICENSE[] SEC("license") = "GPL";
