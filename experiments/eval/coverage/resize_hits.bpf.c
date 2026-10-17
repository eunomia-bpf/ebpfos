// SPDX-License-Identifier: GPL-2.0-only
// Timed dynamic-pool parent only; low-byte Boolean return and post-call guards.
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_core_read.h>
#include "../../rt-live/function_entries.h"
const volatile __u32 which;
typedef struct {int counter;} __attribute__((preserve_access_index)) atomic_t;
struct mm_struct {int map_count;atomic_t mm_users;} __attribute__((preserve_access_index));
struct vma_merge_struct {struct mm_struct *mm;} __attribute__((preserve_access_index));
struct {__uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);__type(key,__u32);__type(value,__u32);} phase SEC(".maps");
struct {__uint(type,BPF_MAP_TYPE_PERCPU_ARRAY);__uint(max_entries,RT_ENTRY_CAPACITY*2*4);__type(key,__u32);__type(value,__u64);} hits SEC(".maps");
struct {__uint(type,BPF_MAP_TYPE_PERCPU_ARRAY);__uint(max_entries,1025);__type(key,__u32);__type(value,__u64);} decisions SEC(".maps");
static __always_inline int selected(__u32 *c,__u32 *p){
 char n[16]={};if(bpf_get_current_comm(n,sizeof(n)))return 0;
 if(n[0]!='e'||n[1]!='v'||n[2]!='-'||n[3]!='d'||n[4]!='y'||n[5]!='n'||n[6]!='-'||n[7]<'a'||n[7]>'l'||n[8])return 0;
 *c=n[7]-'a';__u32 zero=0,*v=bpf_map_lookup_elem(&phase,&zero);if(!v||*v>=4)return 0;*p=*v;return 1;
}
SEC("fentry") int count(void *ctx){__u32 c=0,p=0;if(!selected(&c,&p))return 0;__u32 key=p*(RT_ENTRY_CAPACITY*2)+which;__u64 *v=bpf_map_lookup_elem(&hits,&key);if(v)++*v;return 0;}
SEC("fexit") int decision(void *ctx){
 __u32 c=0,p=0;if(!selected(&c,&p))return 0;
 __u64 arg=0,result=0;struct mm_struct *mm=0;int maps=-1,users=0;__u32 key=1024;
 if(!bpf_get_func_arg(ctx,0,&arg)&&!bpf_get_func_ret(ctx,&result)&&!bpf_core_read(&mm,sizeof(mm),&((struct vma_merge_struct *)arg)->mm)&&mm&&
    !bpf_core_read(&maps,sizeof(maps),&mm->map_count)&&!bpf_core_read(&users,sizeof(users),&mm->mm_users.counter)&&maps>=0&&users>=1&&(result&0xff)<=1)
  key=((p*2+which/RT_ENTRY_CAPACITY)*16+c)*8+(maps>=128)*4+(users>1)*2+(result&0xff);
 __u64 *v=bpf_map_lookup_elem(&decisions,&key);if(v)++*v;return 0;
}
char LICENSE[] SEC("license")="GPL";
