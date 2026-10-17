// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "task_views.h"
extern int bpf_ebpfos_task_view_open(const struct rt_function_view_source *sources,
 __u32 sources__sz, __u64 generation) __ksym;
extern int bpf_ebpfos_task_view_select(int descriptor) __ksym;
struct {__uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);
 __type(key,__u32);__type(value,struct rt_task_request);} task_requests SEC(".maps");
SEC("syscall") int task_control(void *context)
{
 __u32 key=0;struct rt_task_request *r=bpf_map_lookup_elem(&task_requests,&key);
 if(!r)return 0;
 if(r->operation==1){
  __u32 bytes=r->count*sizeof(r->sources[0]);
  if(r->count>RT_TASK_EXPORTS){r->result=-22;return 0;}
  r->result=bpf_ebpfos_task_view_open(r->sources,bytes,r->generation);
 }else if(r->operation==2)r->result=bpf_ebpfos_task_view_select(r->descriptor);
 else if(r->operation==3){
  /* Derive one flat immutable component in verified cold runtime code.
   * Keep updates separate so compaction cannot erase a duplicate witness. */
  __u32 count=r->count,updates=r->update_count;
  if(count>RT_TASK_EXPORTS||updates>RT_TASK_EXPORTS){r->result=-7;return 0;}
  #pragma clang loop unroll(disable)
  for(__u32 i=0;i<RT_TASK_EXPORTS;++i){
   if(i>=count)break;
   #pragma clang loop unroll(disable)
   for(__u32 j=0;j<RT_TASK_EXPORTS;++j){
    if(j>=i)break;
    if(r->sources[i].native_function==r->sources[j].native_function){r->result=-76;return 0;}
   }
  }
  #pragma clang loop unroll(disable)
  for(__u32 i=0;i<RT_TASK_EXPORTS;++i){
   if(i>=updates)break;
   #pragma clang loop unroll(disable)
   for(__u32 j=0;j<RT_TASK_EXPORTS;++j){
    if(j>=i)break;
    if(r->updates[i].native_function==r->updates[j].native_function){r->result=-76;return 0;}
   }
   __u32 destination=count;
   #pragma clang loop unroll(disable)
   for(__u32 j=0;j<RT_TASK_EXPORTS;++j){
    if(j>=count)break;
    if(r->sources[j].native_function==r->updates[i].native_function){destination=j;break;}
   }
   if(destination>=RT_TASK_EXPORTS){r->result=-7;return 0;}
   r->sources[destination]=r->updates[i];
   if(destination==count)++count;
  }
  if(!count){r->result=-22;return 0;}
  r->count=count;
  r->result=bpf_ebpfos_task_view_open(r->sources,count*sizeof(r->sources[0]),r->generation);
 }
 else r->result=-22;
 return 0;
}
char LICENSE[] SEC("license")="GPL";
