// SPDX-License-Identifier: GPL-2.0-only
// Removable counts for the named, single-threaded libsodium worker only.
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "../../rt-live/function_entries.h"
const volatile __u32 which;
struct { __uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);
 __type(key,__u32);__type(value,__u32); } phase SEC(".maps");
struct { __uint(type,BPF_MAP_TYPE_PERCPU_ARRAY);__uint(max_entries,RT_ENTRY_CAPACITY*2*4);
 __type(key,__u32);__type(value,__u64); } hits SEC(".maps");
SEC("fentry") int count(void *context) {
 char name[16]={};if(bpf_get_current_comm(name,sizeof(name)))return 0;
 if(name[0]!='e'||name[1]!='v'||name[2]!='-'||name[3]!='s'||name[4]!='o'||name[5]!='d'||name[6]!='i'||name[7]!='u'||name[8]!='m'||name[9])return 0;
 __u32 zero=0,*current=bpf_map_lookup_elem(&phase,&zero);
 if(!current||*current>=4)return 0;
 __u32 key=*current*(RT_ENTRY_CAPACITY*2)+which;
 __u64 *value=bpf_map_lookup_elem(&hits,&key);if(value)++*value;return 0;
}
char LICENSE[] SEC("license")="GPL";
