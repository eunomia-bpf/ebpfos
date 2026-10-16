// SPDX-License-Identifier: GPL-2.0-only
// Removable counts of the real permission function's return and scalar level.
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "../../rt-live/function_entries.h"
#define CASES 16
#define LEVELS 8
#define RETURNS 4
const volatile __u32 which;
struct {__uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);__type(key,__u32);__type(value,__u32);} phase SEC(".maps");
struct {__uint(type,BPF_MAP_TYPE_PERCPU_ARRAY);__uint(max_entries,RT_ENTRY_CAPACITY*2*4);__type(key,__u32);__type(value,__u64);} hits SEC(".maps");
struct {__uint(type,BPF_MAP_TYPE_PERCPU_ARRAY);__uint(max_entries,RT_ENTRY_CAPACITY*2*4*CASES*LEVELS*RETURNS);__type(key,__u32);__type(value,__u64);} decisions SEC(".maps");
static __always_inline int selected(__u32 *case_id,__u32 *current){
 char n[16]={};if(bpf_get_current_comm(n,sizeof(n)))return 0;
 if(n[0]!='e'||n[1]!='v'||n[2]!='-'||n[3]!='p'||n[4]!='r'||n[5]!='o'||n[6]!='c'||n[7]!='-'||n[8]<'0'||n[8]>'1'||n[9]<'0'||n[9]>'9'||n[10])return 0;
 *case_id=(n[8]-'0')*10+n[9]-'0';if(*case_id>=CASES)return 0;
 __u32 zero=0,*p=bpf_map_lookup_elem(&phase,&zero);if(!p||*p>=4)return 0;*current=*p;return 1;
}
SEC("fentry") int count(void *context){
 __u32 c=0,p=0;if(!selected(&c,&p))return 0;
 __u32 key=p*(RT_ENTRY_CAPACITY*2)+which;__u64 *v=bpf_map_lookup_elem(&hits,&key);if(v)++*v;return 0;
}
SEC("fexit") int decision(void *context){
 __u32 c=0,p=0;if(!selected(&c,&p))return 0;
 __u64 level=0,result=0;if(bpf_get_func_arg(context,2,&level)||bpf_get_func_ret(context,&result))return 0;
 // Native BTF declares a 32-bit enum argument and an 8-bit C bool result.
 // Upper return-register bits are outside that ABI, and are retained as a
 // separate observation rather than silently dropping legitimate returns.
 level&=0xffffffffULL;__u32 low=result&0xff;
 if(level>=LEVELS||low>1)return 0;
 __u32 encoding=low+((result&~0xffULL)?2:0);
 __u32 key=(((p*(RT_ENTRY_CAPACITY*2)+which)*CASES+c)*LEVELS+level)*RETURNS+encoding;
 __u64 *v=bpf_map_lookup_elem(&decisions,&key);if(v)++*v;return 0;
}
char LICENSE[] SEC("license")="GPL";
