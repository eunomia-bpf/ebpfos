// SPDX-License-Identifier: GPL-2.0-only
// Removable entry counts for the retained-state parent only; no argument reads.
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "../../rt-live/function_entries.h"
const volatile __u32 which;
struct { __uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);
 __type(key,__u32);__type(value,__u32); } phase SEC(".maps");
struct { __uint(type,BPF_MAP_TYPE_PERCPU_ARRAY);__uint(max_entries,RT_ENTRY_CAPACITY*2*4);
 __type(key,__u32);__type(value,__u64); } hits SEC(".maps");
SEC("fentry") int count(void *context) {
 char comm[16];if(bpf_get_current_comm(comm,sizeof(comm))||__builtin_memcmp(comm,"ev-state",9))return 0;
 __u32 zero=0,*current=bpf_map_lookup_elem(&phase,&zero);
 if(!current||*current>=4)return 0;
 __u32 key=*current*(RT_ENTRY_CAPACITY*2)+which;
 __u64 *value=bpf_map_lookup_elem(&hits,&key);if(value)++*value;return 0;
}
char LICENSE[] SEC("license")="GPL";
