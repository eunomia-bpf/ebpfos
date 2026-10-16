// SPDX-License-Identifier: GPL-2.0-only
// Removable case/direction timing for independently exec-started callers.
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_core_read.h>
#include "../../rt-live/function_entries.h"
#include "../../rt-live/function_entries_observe.h"
#include "memory_states.h"
const volatile struct rt_observer_config configuration={};
extern const void __per_cpu_offset __ksym;
extern const void __preempt_count __ksym;
struct task_struct {unsigned long nvcsw,nivcsw;} __attribute__((preserve_access_index));
typedef struct {int counter;} __attribute__((preserve_access_index)) atomic_t;
struct mm_struct {int map_count;atomic_t mm_users;} __attribute__((preserve_access_index));
struct anon_vma;
struct vm_area_struct {struct anon_vma *anon_vma;} __attribute__((preserve_access_index));
struct vma_merge_struct {struct mm_struct *mm;struct vm_area_struct *prev,*next;struct anon_vma *anon_vma;} __attribute__((preserve_access_index));
struct call_key {__u64 task;__u32 which,context;};
struct call_start {__u64 begin,epoch;__u32 cpu,valid,state;};
struct {__uint(type,BPF_MAP_TYPE_LRU_HASH);__uint(max_entries,8192);
 __type(key,struct call_key);__type(value,struct call_start);} starts SEC(".maps");
struct {__uint(type,BPF_MAP_TYPE_PERCPU_ARRAY);__uint(max_entries,RT_ENTRY_CAPACITY*2);
 __type(key,__u32);__type(value,struct rt_cell_samples);} samples SEC(".maps");
struct {__uint(type,BPF_MAP_TYPE_PERCPU_ARRAY);__uint(max_entries,EV_MEMORY_STATE_SLOTS);
 __type(key,__u32);__type(value,struct rt_cell_samples);} state_samples SEC(".maps");
struct {__uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);
 __type(key,__u32);__type(value,__u32);} span_phase SEC(".maps");
static __always_inline int selected(__u32 *case_id) {
 __u32 zero=0,*phase=bpf_map_lookup_elem(&span_phase,&zero);
 char name[16]={};if(!phase||*phase!=2||bpf_get_current_comm(name,sizeof(name)))return 0;
 if(name[0]!='e'||name[1]!='v'||name[2]!='-'||name[3]!='e'||name[4]!='x'||name[5]!='c'||name[6]!='-'||name[7]<'0'||name[7]>'3'||name[8])return 0;
 *case_id=name[7]-'0';return 1;
}
static __always_inline int identity(struct call_key *key,__u32 cpu) {
 __u64 offset=0;__u32 context=0;
 if(bpf_probe_read_kernel(&offset,sizeof(offset),(const char *)&__per_cpu_offset+cpu*sizeof(offset)))return -1;
 if(bpf_probe_read_kernel(&context,sizeof(context),(const void *)((__u64)&__preempt_count+offset)))return -1;
 key->task=bpf_get_current_task();key->which=configuration.which;key->context=context&0x7fffff00;return 0;
}
static __always_inline int epoch(__u64 task,__u64 *value) {
 struct task_struct *p=(void *)task;unsigned long voluntary=0,involuntary=0;
 if(bpf_core_read(&voluntary,sizeof(voluntary),&p->nvcsw)||bpf_core_read(&involuntary,sizeof(involuntary),&p->nivcsw))return -1;
 *value=voluntary+involuntary;return 0;
}
static __always_inline int input_state(void *context,__u32 case_id,__u32 *state) {
 __u64 arg=0,next=0;struct vm_area_struct *tgt=0;struct anon_vma *left=0,*right=0;
 if(bpf_get_func_arg(context,0,&arg)||bpf_get_func_arg(context,1,&next))return -1;
 next&=0xff;if(next>1)return -1;
 struct vma_merge_struct *vmg=(void *)arg;
 int rc=next?bpf_core_read(&tgt,sizeof(tgt),&vmg->next):bpf_core_read(&tgt,sizeof(tgt),&vmg->prev);
 if(rc||bpf_core_read(&left,sizeof(left),&tgt->anon_vma)||bpf_core_read(&right,sizeof(right),&vmg->anon_vma))return -1;
 struct mm_struct *mm=0;int maps=-1,users=0;
 if(bpf_core_read(&mm,sizeof(mm),&vmg->mm)||!mm||bpf_core_read(&maps,sizeof(maps),&mm->map_count)||bpf_core_read(&users,sizeof(users),&mm->mm_users.counter))return -1;
 // Cases 0..3 retain their worker configuration only for the intended inputs.
 // Case 4 retains other readable input regimes instead of discarding them.
 if(!left||left!=right||users!=1||maps<0||maps>=128)case_id=4;
 *state=case_id*2+(next!=0);return 0;
}
SEC("fentry") int enter(void *context) {
 __u32 case_id=0;if(!selected(&case_id))return 0;
 __u32 slot=configuration.which,cpu=bpf_get_smp_processor_id();
 struct rt_cell_samples *s=bpf_map_lookup_elem(&samples,&slot);if(!s)return 0;++s->entries;
 struct call_key key={};struct call_start empty={};__u64 sequence=0;__u32 state=0;
 if(identity(&key,cpu)){++s->entry_lost;return 0;}
 struct call_start *start=bpf_map_lookup_elem(&starts,&key);
 if(!start){bpf_map_update_elem(&starts,&key,&empty,BPF_NOEXIST);start=bpf_map_lookup_elem(&starts,&key);}
 if(!start){++s->entry_lost;return 0;}start->valid=0;
 if(epoch(key.task,&sequence)||input_state(context,case_id,&state)){++s->entry_lost;return 0;}
 start->cpu=cpu;start->epoch=sequence;start->state=state;
 start->begin=bpf_ktime_get_ns();start->valid=1;return 0;
}
static __always_inline void record(struct rt_cell_samples *s,__u64 duration) {
 __u64 seen=++s->total,index=s->count;
 if(index>=RT_CELL_TIMING_SAMPLES){++s->omitted;index=seen?((__u64)bpf_get_prandom_u32())%seen:0;}
 if(index<RT_CELL_TIMING_SAMPLES){s->duration[index]=duration;if(s->count<RT_CELL_TIMING_SAMPLES)++s->count;}
}
SEC("fexit") int leave(void *context) {
 __u64 end=bpf_ktime_get_ns(),sequence=0;
 __u32 case_id=0;if(!selected(&case_id))return 0;
 __u32 slot=configuration.which,cpu=bpf_get_smp_processor_id();
 struct rt_cell_samples *s=bpf_map_lookup_elem(&samples,&slot);if(!s)return 0;++s->exits;
 struct call_key key={};if(identity(&key,cpu)){++s->unpaired;return 0;}
 struct call_start *start=bpf_map_lookup_elem(&starts,&key);
 if(!start||!start->valid||!start->begin){++s->unpaired;return 0;}
 __u64 begin=start->begin,original=start->epoch;__u32 initial_cpu=start->cpu,state=start->state;start->valid=0;
 if(initial_cpu!=cpu){++s->migrated;return 0;}
 if(epoch(key.task,&sequence)||sequence!=original||end<begin){++s->switched;return 0;}
 __u64 result=0;if(bpf_get_func_ret(context,&result)){++s->entry_lost;return 0;}
 result&=0xff;if(result>1){++s->entry_lost;return 0;}
 record(s,end-begin);
 __u32 group=(configuration.which/RT_ENTRY_CAPACITY)*EV_MEMORY_STATES+state*2+(result!=0);
 struct rt_cell_samples *bucket=bpf_map_lookup_elem(&state_samples,&group);
 if(bucket)record(bucket,end-begin);return 0;
}
char LICENSE[] SEC("license")="GPL";
