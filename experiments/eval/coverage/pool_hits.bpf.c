// SPDX-License-Identifier: GPL-2.0-only
// Timed pool cases only; classify the real VMA count and bool return.
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_core_read.h>
#include "../../rt-live/function_entries.h"
const volatile __u32 which;
struct mm_struct {int map_count;} __attribute__((preserve_access_index));
struct vma_merge_struct {struct mm_struct *mm;} __attribute__((preserve_access_index));
struct {__uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);__type(key,__u32);__type(value,__u32);} phase SEC(".maps");
struct {__uint(type,BPF_MAP_TYPE_PERCPU_ARRAY);__uint(max_entries,RT_ENTRY_CAPACITY*2*4);__type(key,__u32);__type(value,__u64);} hits SEC(".maps");
struct {__uint(type,BPF_MAP_TYPE_PERCPU_ARRAY);__uint(max_entries,257);__type(key,__u32);__type(value,__u64);} decisions SEC(".maps");
static __always_inline int selected(__u32 *c,__u32 *p){
 char n[16]={};if(bpf_get_current_comm(n,sizeof(n)))return 0;
 if(n[0]!='e'||n[1]!='v'||n[2]!='-'||n[3]!='p'||n[4]!='o'||n[5]!='o'||n[6]!='l'||n[7]!='-'||n[8]<'0'||n[8]>'7'||n[9])return 0;
 *c=n[8]-'0';__u32 zero=0,*value=bpf_map_lookup_elem(&phase,&zero);if(!value||*value>=4)return 0;*p=*value;return 1;
}
SEC("fentry") int count(void *context){__u32 c=0,p=0;if(!selected(&c,&p))return 0;__u32 key=p*(RT_ENTRY_CAPACITY*2)+which;__u64 *v=bpf_map_lookup_elem(&hits,&key);if(v)++*v;return 0;}
SEC("fexit") int decision(void *context){
 __u32 c=0,p=0;if(!selected(&c,&p))return 0;
 __u64 arg=0,result=0;struct mm_struct *mm=0;int count=-1;__u32 key=256;
 if(!bpf_get_func_arg(context,0,&arg)&&!bpf_get_func_ret(context,&result)&&
    !bpf_core_read(&mm,sizeof(mm),&((struct vma_merge_struct *)arg)->mm)&&mm&&
    !bpf_core_read(&count,sizeof(count),&mm->map_count)&&count>=0&&(result&0xff)<=1)
  key=((p*2+which/RT_ENTRY_CAPACITY)*8+c)*4+(count>=128)*2+(result&0xff);
 __u64 *v=bpf_map_lookup_elem(&decisions,&key);if(v)++*v;return 0;
}
char LICENSE[] SEC("license")="GPL";
