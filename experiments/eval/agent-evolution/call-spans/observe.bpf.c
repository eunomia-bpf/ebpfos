// SPDX-License-Identifier: GPL-2.0-only
// Input reads precede the timestamp. Spans include tracing and real body work.
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_core_read.h>
#include "observe.h"
struct task_struct {unsigned long nvcsw,nivcsw;} __attribute__((preserve_access_index));
struct anon_vma;
struct vm_area_struct {struct anon_vma *anon_vma;} __attribute__((preserve_access_index));
struct vma_merge_struct {struct vm_area_struct *prev,*next;struct anon_vma *anon_vma;} __attribute__((preserve_access_index));
extern const void __per_cpu_offset __ksym;
extern const void __preempt_count __ksym;
struct key {__u64 task;__u32 context,pad;};
struct start {__u64 begin,epoch;__u32 cpu,state,valid,pad;};
struct {__uint(type,BPF_MAP_TYPE_LRU_HASH);__uint(max_entries,128);__type(key,struct key);__type(value,struct start);} starts SEC(".maps");
struct {__uint(type,BPF_MAP_TYPE_PERCPU_ARRAY);__uint(max_entries,SPAN_STATES);__type(key,__u32);__type(value,struct span_bucket);} buckets SEC(".maps");
struct {__uint(type,BPF_MAP_TYPE_PERCPU_ARRAY);__uint(max_entries,1);__type(key,__u32);__type(value,struct span_counters);} counters SEC(".maps");
struct {__uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);__type(key,__u32);__type(value,__u32);} enabled SEC(".maps");
static __always_inline int selected(void){__u32 key=0,*value=bpf_map_lookup_elem(&enabled,&key);return value&&*value&&(bpf_get_current_pid_tgid()>>32)==1;}
static __always_inline int identity(struct key *key,__u32 cpu){
 __u64 offset=0;__u32 context=0;
 if(bpf_probe_read_kernel(&offset,sizeof(offset),(const char*)&__per_cpu_offset+cpu*sizeof(offset)))return -1;
 if(bpf_probe_read_kernel(&context,sizeof(context),(void*)((__u64)&__preempt_count+offset)))return -1;
 key->task=bpf_get_current_task();key->context=context&0x7fffff00;return 0;
}
static __always_inline int epoch(__u64 address,__u64 *value){struct task_struct *p=(void*)address;unsigned long a=0,b=0;if(bpf_core_read(&a,sizeof(a),&p->nvcsw)||bpf_core_read(&b,sizeof(b),&p->nivcsw))return -1;*value=a+b;return 0;}
static __always_inline int input_state(void *context,__u32 *state){
 __u64 arg=0,next=0;struct vm_area_struct *tgt=0;struct anon_vma *left=0,*right=0;
 if(bpf_get_func_arg(context,0,&arg)||bpf_get_func_arg(context,1,&next))return -1;
 struct vma_merge_struct *vmg=(void*)arg;
 if((next?bpf_core_read(&tgt,sizeof(tgt),&vmg->next):bpf_core_read(&tgt,sizeof(tgt),&vmg->prev))||bpf_core_read(&left,sizeof(left),&tgt->anon_vma)||bpf_core_read(&right,sizeof(right),&vmg->anon_vma))return -1;
 *state=(!left?(!right?0:1):(!right?2:(left==right?3:4)))*2+(next!=0);return 0;
}
SEC("fentry") int enter(void *context){
 if(!selected())return 0;__u32 zero=0,cpu=bpf_get_smp_processor_id();struct span_counters *c=bpf_map_lookup_elem(&counters,&zero);if(!c)return 0;++c->entries;
 struct key key={};struct start empty={};if(identity(&key,cpu)){++c->entry_lost;return 0;}
 struct start *s=bpf_map_lookup_elem(&starts,&key);if(!s){bpf_map_update_elem(&starts,&key,&empty,BPF_NOEXIST);s=bpf_map_lookup_elem(&starts,&key);}if(!s){++c->entry_lost;return 0;}s->valid=0;
 __u64 sequence=0;__u32 state=0;if(epoch(key.task,&sequence)||input_state(context,&state)){++c->entry_lost;return 0;}
 s->cpu=cpu;s->epoch=sequence;s->state=state;s->begin=bpf_ktime_get_ns();s->valid=1;return 0;
}
SEC("fexit") int leave(void *context){
 __u64 end=bpf_ktime_get_ns();if(!selected())return 0;__u32 zero=0,cpu=bpf_get_smp_processor_id();struct span_counters *c=bpf_map_lookup_elem(&counters,&zero);if(!c)return 0;++c->exits;
 struct key key={};if(identity(&key,cpu)){++c->unpaired;return 0;}struct start *s=bpf_map_lookup_elem(&starts,&key);if(!s||!s->valid){++c->unpaired;return 0;}
 __u64 begin=s->begin,before=s->epoch,after=0;__u32 initial_cpu=s->cpu,state=s->state;s->valid=0;
 if(cpu!=initial_cpu){++c->migrated;return 0;}if(epoch(key.task,&after)||after!=before||end<begin){++c->switched;return 0;}
 __u64 result=0;if(bpf_get_func_ret(context,&result)){++c->entry_lost;return 0;}state=state*2+(result!=0);
 struct span_bucket *b=bpf_map_lookup_elem(&buckets,&state);if(!b)return 0;__u64 seen=++b->total,index=b->count;
 if(index>=SPAN_SAMPLES){++b->omitted;index=((__u64)bpf_get_prandom_u32())%seen;}if(index<SPAN_SAMPLES){b->ns[index]=end-begin;if(b->count<SPAN_SAMPLES)++b->count;}return 0;
}
char LICENSE[] SEC("license")="GPL";
