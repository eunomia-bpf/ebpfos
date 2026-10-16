// SPDX-License-Identifier: GPL-2.0-only
// Count only the case's named parent/workers; keep actual CPU and function.
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "../../rt-live/function_entries.h"
const volatile __u32 which;
struct {__uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);__type(key,__u32);__type(value,__u32);} phase SEC(".maps");
struct {__uint(type,BPF_MAP_TYPE_PERCPU_ARRAY);__uint(max_entries,RT_ENTRY_CAPACITY*2*4);__type(key,__u32);__type(value,__u64);} hits SEC(".maps");
struct {__uint(type,BPF_MAP_TYPE_PERCPU_ARRAY);__uint(max_entries,RT_ENTRY_CAPACITY*2*4*4);__type(key,__u32);__type(value,__u64);} decisions SEC(".maps");
SEC("fentry") int count(void *context){
 char n[16]={};if(bpf_get_current_comm(n,sizeof(n)))return 0;
 if(n[0]!='e'||n[1]!='v'||n[2]!='-'||n[3]!='i'||n[4]!='n'||n[5]!='o'||n[6]!='d'||n[7]!='e'||n[8]!='-'||n[9]<'0'||n[9]>'3'||n[10])return 0;
 __u32 zero=0,*p=bpf_map_lookup_elem(&phase,&zero);if(!p||*p>=4)return 0;
 __u32 key=*p*(RT_ENTRY_CAPACITY*2)+which;__u64 *v=bpf_map_lookup_elem(&hits,&key);if(v)++*v;
 key=key*4+n[9]-'0';v=bpf_map_lookup_elem(&decisions,&key);if(v)++*v;return 0;
}
char LICENSE[] SEC("license")="GPL";
