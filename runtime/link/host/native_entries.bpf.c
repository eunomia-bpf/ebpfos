// SPDX-License-Identifier: GPL-2.0-only
/* Cold native transactions. Native calls never execute this policy. */
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "../include/native_entries.h"
#ifdef RT_NATIVE_REQUIRE_RUNNING
#include <bpf/bpf_core_read.h>
#include "kernel-lifecycle-types.h"
static __always_inline int running_state(__u32 *actual,__u32 *required)
{
 enum system_states value;
 *required=bpf_core_enum_value(enum system_states,SYSTEM_RUNNING);
 int error=bpf_probe_read_kernel(&value,sizeof(value),&system_state);
 if(error)return error;
 *actual=value;
 return value==*required?0:-11;
}
#endif
extern int bpf_ebpfos_function_entries_open_native(const struct ebpfos_native_function_link *, __u32 entries__sz) __ksym;
extern int bpf_ebpfos_function_entries_open_native_btf(__u32 btf_fd,const struct ebpfos_native_function_link *, __u32 entries__sz) __ksym;
extern int bpf_ebpfos_function_entries_switch_atomic(__u32 fd, __u32 from, __u32 to) __ksym;
extern int bpf_ebpfos_function_entries_switch(__u32 fd, __u32 from, __u32 to) __ksym;
extern int bpf_ebpfos_function_entries_append_native(__u32 fd,__u32 btf_fd,const struct ebpfos_native_function_link *entries,__u32 entries__sz) __ksym;
extern int bpf_ebpfos_function_entries_retire(__u32 fd,__u32 generation) __ksym;
extern int bpf_ebpfos_function_entries_switch_atomic_sync(__u32 fd,__u32 from,__u32 to) __ksym;
extern int bpf_ebpfos_function_entries_state(__u32 fd) __ksym;
#ifdef RT_NATIVE_DIRECT_TARGETS
struct ebpfos_function_view_native_source { __u32 native_function,replacement; };
extern int bpf_ebpfos_function_view_open_native(
 const struct ebpfos_function_view_native_source *,__u32 sources__sz,__u64 generation) __ksym;
#endif
struct { __uint(type,BPF_MAP_TYPE_ARRAY); __uint(max_entries,1);
#ifdef RT_NATIVE_MAPPED_CONTROL
 __uint(map_flags,BPF_F_MMAPABLE);
#endif
 __type(key,__u32); __type(value,struct rt_native_request); } requests SEC(".maps");
/* Object sessions do not read kernel text; keep that diagnostic optional on
 * configurations without tracing probe-read helpers. */
#ifndef RT_NATIVE_READBACK
#define RT_NATIVE_READBACK 1
#endif
static int resident=-1;
SEC("syscall") int manage(void *context)
{
 __u32 key=0;struct rt_native_request *r=bpf_map_lookup_elem(&requests,&key);
 int result=-22;
 if(!r)return 0;
 __u32 count=r->count;
#ifdef RT_NATIVE_REQUIRE_RUNNING
 if(r->operation==8){result=running_state(&r->from,&r->generation);goto finish;}
#endif
 if((r->operation==0 || r->operation==6) && resident<0 && count && count<=RT_NATIVE_CAPACITY){
#ifdef RT_NATIVE_REQUIRE_RUNNING
  __u32 actual=0,required=0;
  result=running_state(&actual,&required);
  if(result)goto finish;
#endif
  result=r->operation==6?bpf_ebpfos_function_entries_open_native_btf(r->btf_fd,r->entries,count*sizeof(r->entries[0])):bpf_ebpfos_function_entries_open_native(r->entries,count*sizeof(r->entries[0]));
  if(result>=0){resident=result;result=0;}
 }else if(resident<0)result=-9;
 else if(r->operation==1){
  r->clock_begin=bpf_ktime_get_ns();r->clock_end=bpf_ktime_get_ns();
  r->begin=bpf_ktime_get_ns();
  if(r->atomic==2)result=bpf_ebpfos_function_entries_switch_atomic_sync(resident,r->from,r->to);
  else if(r->atomic)result=bpf_ebpfos_function_entries_switch_atomic(resident,r->from,r->to);
  else result=bpf_ebpfos_function_entries_switch(resident,r->from,r->to);
  r->end=bpf_ktime_get_ns();
 }else if(r->operation==2){
  int state=bpf_ebpfos_function_entries_state(resident);
  result=state<0?state:state?bpf_ebpfos_function_entries_switch(resident,state,0):0;
  if(!result){result=bpf_sys_close(resident);if(!result)resident=-1;}
 }else if(r->operation==4 && count && count<=RT_NATIVE_CAPACITY)result=bpf_ebpfos_function_entries_append_native(resident,r->btf_fd,r->entries,count*sizeof(r->entries[0]));
 else if(r->operation==5){r->begin=bpf_ktime_get_ns();result=bpf_ebpfos_function_entries_retire(resident,r->generation);r->end=bpf_ktime_get_ns();}
#ifdef RT_NATIVE_DIRECT_TARGETS
 else if(r->operation==7){
  struct ebpfos_function_view_native_source source={r->entries[0].native_function,
   r->to?r->entries[0].first_function:r->entries[0].native_function};
  result=bpf_ebpfos_function_view_open_native(&source,sizeof(source),0);
 }
#endif
#if RT_NATIVE_READBACK
 else if(r->operation==3)result=bpf_probe_read_kernel(r->bytes,sizeof(r->bytes),(void *)r->address);
#endif
#ifdef RT_NATIVE_REQUIRE_RUNNING
finish:
#endif
 r->result=result;r->descriptor=resident;
 r->state=resident<0?-1:bpf_ebpfos_function_entries_state(resident);
 return 0;
}
char LICENSE[] SEC("license")="GPL";
