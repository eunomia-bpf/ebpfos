// SPDX-License-Identifier: GPL-2.0-only
/* Removable diagnostic: real entry counts only, no clocks or argument copies. */
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "function_entries_observe.h"
const volatile struct rt_observer_config config={};
struct {
 __uint(type,BPF_MAP_TYPE_PERCPU_ARRAY);
 __uint(max_entries,64);
 __type(key,__u32);
 __type(value,__u64);
} calls SEC(".maps");
struct {
 __uint(type,BPF_MAP_TYPE_HASH);
 __uint(max_entries,16384);
 __type(key,struct rt_pid_count_key);
 __type(value,__u64);
} pid_calls SEC(".maps");
SEC("fentry") int observe(void *context)
{
 __u32 key=config.which;
 __u64 *value=bpf_map_lookup_elem(&calls,&key);
 if(value)++*value;
 struct rt_pid_count_key pid={bpf_get_current_pid_tgid(),key,0};
 __u64 *count=bpf_map_lookup_elem(&pid_calls,&pid);
 if(!count){__u64 zero=0;bpf_map_update_elem(&pid_calls,&pid,&zero,BPF_NOEXIST);count=bpf_map_lookup_elem(&pid_calls,&pid);}
 if(count)__sync_fetch_and_add(count,1);
 return 0;
}
char LICENSE[] SEC("license")="GPL";
