// SPDX-License-Identifier: GPL-2.0-only
// Removable observation, excluded from ordinary workload timing arms.
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_core_read.h>
#include "merge_observe.h"
struct anon_vma;
struct vm_area_struct {struct anon_vma *anon_vma;} __attribute__((preserve_access_index));
typedef struct {int counter;} __attribute__((preserve_access_index)) atomic_t;
struct mm_struct {int map_count;atomic_t mm_users;} __attribute__((preserve_access_index));
struct vma_merge_struct {
 struct mm_struct *mm;
 struct vm_area_struct *prev,*next;
 struct anon_vma *anon_vma;
} __attribute__((preserve_access_index));
const volatile __u32 version=0;
struct {__uint(type,BPF_MAP_TYPE_PERCPU_ARRAY);__uint(max_entries,3);
 __type(key,__u32);__type(value,struct ev_merge_stats);} merge_stats SEC(".maps");
SEC("fexit") int observe(void *context) {
 __u32 slot=version;struct ev_merge_stats *s=bpf_map_lookup_elem(&merge_stats,&slot);
 __u64 arg=0,next=0,result=0;if(!s)return 0;++s->calls;
 if(bpf_get_func_arg(context,0,&arg)||bpf_get_func_arg(context,1,&next)||bpf_get_func_ret(context,&result)){++s->read_failed;return 0;}
 struct vma_merge_struct *vmg=(void *)arg;struct vm_area_struct *tgt=0;
 struct anon_vma *left=0,*right=0;
 int rc=next?bpf_core_read(&tgt,sizeof(tgt),&vmg->next):bpf_core_read(&tgt,sizeof(tgt),&vmg->prev);
 if(rc||bpf_core_read(&left,sizeof(left),&tgt->anon_vma)||bpf_core_read(&right,sizeof(right),&vmg->anon_vma)){++s->read_failed;return 0;}
 if(result)++s->returned_true;
 if(left==right){++s->shared;if(!result)++s->shared_false;if(left){
  ++s->populated_shared;if(!result)++s->populated_false;
  struct mm_struct *mm=0;int count=0;
  if(bpf_core_read(&mm,sizeof(mm),&vmg->mm)||bpf_core_read(&count,sizeof(count),&mm->map_count)){++s->read_failed;return 0;}
  int users=0;
  if(bpf_core_read(&users,sizeof(users),&mm->mm_users.counter)){++s->read_failed;return 0;}
  if(users==1){++s->single_user;if(!result)++s->single_false;}
  else if(users>1){++s->multi_user;if(!result)++s->multi_false;}
  else ++s->other_user;
  if(count>=0&&count<128){++s->small_populated;if(!result)++s->small_false;}
  else{++s->large_populated;if(!result)++s->large_false;}
 }}else ++s->unequal;
 return 0;
}
char LICENSE[] SEC("license")="GPL";
