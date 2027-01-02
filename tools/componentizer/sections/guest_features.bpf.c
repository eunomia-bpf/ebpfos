// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include "vmlinux.h"
#include <bpf/bpf_helpers.h>

struct feature_words {
  __u32 words[24]; // NCAPINTS + NBUGINTS in pinned cpufeatures.h
  __s32 status;
};

struct {
  __uint(type, BPF_MAP_TYPE_ARRAY);
  __uint(max_entries, 1);
  __type(key, __u32);
  __type(value, struct feature_words);
} feature_map SEC(".maps");

struct {
  __uint(type, BPF_MAP_TYPE_ARRAY);
  __uint(max_entries, 1);
  __type(key, __u32);
  __type(value, __u64);
} address_map SEC(".maps");

SEC("raw_tp/sched_switch")
int capture_features(void *context)
{
  __u32 key = 0;
  struct feature_words *value = bpf_map_lookup_elem(&feature_map, &key);
  __u64 *address = bpf_map_lookup_elem(&address_map, &key);
  if (value && address)
    value->status = bpf_probe_read_kernel(value->words, sizeof(value->words),
        (const void *)(unsigned long)(*address +
            __builtin_offsetof(struct cpuinfo_x86, x86_capability)));
  return 0;
}

char LICENSE[] SEC("license") = "GPL";
