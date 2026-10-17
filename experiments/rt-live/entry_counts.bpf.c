// SPDX-License-Identifier: GPL-2.0-only
/* Removable diagnostic: real entry counts only, no clocks or argument copies. */
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "function_entries_observe.h"
const volatile struct rt_observer_config config={};
struct {
 __uint(type,BPF_MAP_TYPE_PERCPU_ARRAY);
 __uint(max_entries,32);
 __type(key,__u32);
 __type(value,__u64);
} calls SEC(".maps");
SEC("fentry") int observe(void *context)
{
 __u32 key=config.which;
 __u64 *value=bpf_map_lookup_elem(&calls,&key);
 if(value)++*value;
 return 0;
}
char LICENSE[] SEC("license")="GPL";
