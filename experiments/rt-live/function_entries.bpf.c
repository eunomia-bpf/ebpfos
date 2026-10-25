// SPDX-License-Identifier: GPL-2.0-only
/* Set-wide cold policy. Native source calls never execute this program. */
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "function_entries.h"
#ifdef RT_MEASURE_FUNCTION_SWITCH
#include "../../runtime/link/include/function_switch_timing.h"
struct {__uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);
 __type(key,__u32);__type(value,struct rt_function_switch_timing);} entry_sw_times SEC(".maps");
#endif
#ifdef RT_INDEPENDENT_OBJECTS
extern int bpf_ebpfos_function_entries_open_many(
 const struct ebpfos_function_link *entries, __u32 entries__sz) __ksym;
#else
extern int bpf_ebpfos_function_entries_open(__u32 first, __u32 second,
 const struct ebpfos_function_entry *entries, __u32 entries__sz) __ksym;
#endif
extern int bpf_ebpfos_function_entries_switch(__u32 fd, __u32 from, __u32 to) __ksym;
extern int bpf_ebpfos_function_entries_state(__u32 fd) __ksym;
#ifdef RT_INDEPENDENT_OBJECTS
extern int bpf_ebpfos_function_entries_prepare(__u32 fd, __u32 from,
 const struct ebpfos_function_link *entries, __u32 entries__sz) __ksym __weak;
#endif
struct { __uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);
 __type(key,__u32);__type(value,struct rt_entry_request); } requests SEC(".maps");
static int resident = -1;
SEC("syscall") int manage(void *context)
{
 __u32 key=0;struct rt_entry_request *r=bpf_map_lookup_elem(&requests,&key);
 int result=-22,state=-1,recovery=0;
 if(!r)return 0;
 if(r->operation==0){
  __u32 count=r->count;
  if(resident>=0)result=-16;
  else if(count && count<=RT_ENTRY_CAPACITY){
#ifdef RT_INDEPENDENT_OBJECTS
   result=bpf_ebpfos_function_entries_open_many(r->entries,count*sizeof(r->entries[0]));
#else
   result=bpf_ebpfos_function_entries_open(r->first,r->second,r->entries,count*sizeof(r->entries[0]));
#endif
   if(result>=0){resident=result;result=0;}
  }
 }else if(resident<0)result=-9;
 else if(r->operation==1){
  __u32 from=r->from,to=r->to;
  state=bpf_ebpfos_function_entries_state(resident);
#ifdef RT_MEASURE_FUNCTION_SWITCH
  __u64 clock_begin=bpf_ktime_get_ns(),clock_end=bpf_ktime_get_ns();
  __u64 begin=bpf_ktime_get_ns();
#endif
  result=bpf_ebpfos_function_entries_switch(resident,from,to);
#ifdef RT_MEASURE_FUNCTION_SWITCH
  __u64 end=bpf_ktime_get_ns();
  struct rt_function_switch_timing *t=bpf_map_lookup_elem(&entry_sw_times,&key);
  if(t){t->sequence++;t->begin_ns=begin;t->end_ns=end;
   t->clock_begin_ns=clock_begin;t->clock_end_ns=clock_end;
   t->descriptor=resident;t->from=from;t->to=to;t->result=result;}
#endif
  if(result && state>=0){
   int actual=bpf_ebpfos_function_entries_state(resident);
   if(actual>=0 && actual!=state)
    recovery=bpf_ebpfos_function_entries_switch(resident,actual,state);
  }
 }
#ifdef RT_INDEPENDENT_OBJECTS
 else if(r->operation==6){
  __u32 count=r->count;
  if(!bpf_ksym_exists(bpf_ebpfos_function_entries_prepare))result=-95;
  else if(count && count<=RT_ENTRY_CAPACITY)
   result=bpf_ebpfos_function_entries_prepare(resident,r->from,
    r->entries,count*sizeof(r->entries[0]));
 }
#endif
 else if(r->operation==5){
  result=bpf_probe_read_kernel(&r->probe_first,16,(const void *)r->probe_address);
  r->probe_result=result;
 }else if(r->operation==4){
  state=bpf_ebpfos_function_entries_state(resident);
  result=state<0?state:bpf_ebpfos_function_entries_switch(resident,state,0);
 }else if(r->operation==2)result=0;
 else if(r->operation==3){
  state=bpf_ebpfos_function_entries_state(resident);
  result=state<0?state:bpf_ebpfos_function_entries_switch(resident,state,0);
  if(!result){result=bpf_sys_close(resident);if(!result)resident=-1;}
 }
 r->result=result;r->recovery=recovery;r->descriptor=resident;
 r->state=resident<0?-1:bpf_ebpfos_function_entries_state(resident);
 return 0;
}
char LICENSE[] SEC("license")="GPL";
#ifdef RT_PROCESS_VIEWS
#define RT_VIEWS_EMBEDDED
#include "function_views.bpf.c"
#endif
