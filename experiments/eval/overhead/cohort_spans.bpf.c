// SPDX-License-Identifier: GPL-2.0-only
/* Evaluation observer: reservoir sampling only during fixed-workload windows.
 * A per-CPU timestamp cannot pair preemptible calls. */
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_core_read.h>
#include "../../rt-live/function_entries.h"
#include "../../rt-live/function_entries_observe.h"
const volatile struct rt_observer_config configuration={};
extern const void __per_cpu_offset __ksym;
extern const void __preempt_count __ksym;
struct task_struct {unsigned long nvcsw,nivcsw;} __attribute__((preserve_access_index));
struct call_key {__u64 task;__u32 which,context;};
struct call_start {__u64 begin,epoch;__u32 cpu,valid;};
struct { __uint(type,BPF_MAP_TYPE_LRU_HASH);__uint(max_entries,8192);
 __type(key,struct call_key);__type(value,struct call_start); } starts SEC(".maps");
struct { __uint(type,BPF_MAP_TYPE_PERCPU_ARRAY);__uint(max_entries,RT_ENTRY_CAPACITY*2);
 __type(key,__u32);__type(value,struct rt_cell_samples); } samples SEC(".maps");
struct { __uint(type,BPF_MAP_TYPE_HASH);__uint(max_entries,65536);
 __type(key,struct rt_record_key);__type(value,struct rt_scalar_event); } records SEC(".maps");
struct { __uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);
 __type(key,__u32);__type(value,__u32); } span_phase SEC(".maps");
static __always_inline int selected(void) {
 __u32 zero=0,*phase=bpf_map_lookup_elem(&span_phase,&zero);return phase&&*phase==2;
}
static __always_inline int identity(struct call_key *key,__u32 cpu)
{
 __u64 offset=0;__u32 context=0;
 if(bpf_probe_read_kernel(&offset,sizeof(offset),(const char *)&__per_cpu_offset+cpu*sizeof(offset)))return -1;
 if(bpf_probe_read_kernel(&context,sizeof(context),(const void *)((__u64)&__preempt_count+offset)))return -1;
 key->task=bpf_get_current_task();key->which=configuration.which;
 // Keep IRQ/softirq/NMI nesting, but exclude PREEMPT_MASK (the low eight
 // bits) and inverted NEED_RESCHED. Lock/unlock functions can legitimately
 // change preemption depth between their own entry and return.
 key->context=context&0x7fffff00;return 0;
}
static __always_inline int epoch(__u64 task,__u64 *value)
{
 struct task_struct *p=(void *)task;unsigned long voluntary=0,involuntary=0;
 if(bpf_core_read(&voluntary,sizeof(voluntary),&p->nvcsw) ||
    bpf_core_read(&involuntary,sizeof(involuntary),&p->nivcsw))return -1;
 *value=voluntary+involuntary;return 0;
}
SEC("fentry") int enter(void *context)
{
 if(!selected())return 0;
 __u32 slot=configuration.which,cpu=bpf_get_smp_processor_id();
 struct rt_cell_samples *s=bpf_map_lookup_elem(&samples,&slot);
 struct call_key key={};struct call_start empty={};__u64 sequence=0;
 if(!s)return 0;++s->entries;
 if(identity(&key,cpu)){++s->entry_lost;return 0;}
 struct call_start *start=bpf_map_lookup_elem(&starts,&key);
 if(!start){bpf_map_update_elem(&starts,&key,&empty,BPF_NOEXIST);start=bpf_map_lookup_elem(&starts,&key);}
 if(!start){++s->entry_lost;return 0;}
 // A fresh entry replaces an unmatched prior event; it is never a ticket on
 // the source call. Context-switch epochs reject stale or interrupted spans.
 start->valid=0;
 if(epoch(key.task,&sequence)){++s->entry_lost;return 0;}
 start->cpu=cpu;start->epoch=sequence;start->begin=bpf_ktime_get_ns();start->valid=1;
 return 0;
}
SEC("fexit") int leave(void *context)
{
 __u64 end=bpf_ktime_get_ns(),sequence=0;
 if(!selected())return 0;
 __u32 slot=configuration.which,cpu=bpf_get_smp_processor_id();
 struct rt_cell_samples *s=bpf_map_lookup_elem(&samples,&slot);
 struct call_key key={};
 if(!s)return 0;++s->exits;
 if(identity(&key,cpu)){++s->unpaired;return 0;}
 struct call_start *start=bpf_map_lookup_elem(&starts,&key);
 if(!start || !start->valid || !start->begin){++s->unpaired;return 0;}
 __u64 begin=start->begin,original=start->epoch;__u32 initial_cpu=start->cpu;start->valid=0;
 if(initial_cpu!=cpu){++s->migrated;return 0;}
 if(epoch(key.task,&sequence) || sequence!=original || end<begin){++s->switched;return 0;}
 // Keep a reservoir over every completed span, rather than only the startup prefix.
 // Per-CPU counts and exclusions retain the original measurement contract.
 __u64 seen=++s->total,index=s->count;
 if(index>=RT_CELL_TIMING_SAMPLES){++s->omitted;index=seen?((__u64)bpf_get_prandom_u32())%seen:0;}
 if(index<RT_CELL_TIMING_SAMPLES){s->duration[index]=end-begin;if(s->count<RT_CELL_TIMING_SAMPLES)++s->count;}
 if(configuration.scalar_differential){
  __u32 arguments=bpf_get_func_arg_cnt(context);
  if(s->recorded>=8192 || (!arguments && s->recorded))return 0;
  struct rt_scalar_event value={};struct rt_scalar_event *event=&value;
  struct rt_record_key key={slot,cpu,(__u32)s->recorded};
  event->slot=slot;event->cpu=cpu;event->arguments_count=arguments;event->duration=end-begin;event->argument_status=0;event->reserved=0;
  #pragma unroll
  for(int i=0;i<5;++i){event->arguments[i]=0;if(i<arguments){int rc=bpf_get_func_arg(context,i,&event->arguments[i]);if(rc)event->argument_status=rc;}}
  event->result=0;event->result_status=0;
  if(configuration.result_bits)event->result_status=bpf_get_func_ret(context,&event->result);
  if(bpf_map_update_elem(&records,&key,event,BPF_NOEXIST))++s->record_omitted;else ++s->recorded;
 }
 return 0;
}
char LICENSE[] SEC("license")="GPL";
