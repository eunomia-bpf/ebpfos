// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_core_read.h>
#include "../function_entries_observe.h"
const volatile struct rt_observer_config config={};
struct task_struct {int tgid;struct task_struct *real_parent;} __attribute__((preserve_access_index));
struct {__uint(type,BPF_MAP_TYPE_PERCPU_ARRAY);__uint(max_entries,64);__type(key,__u32);__type(value,__u64);} calls SEC(".maps");
/* The reserved diagnostic key word records the UID; ordinary bindings omit this observer. */
struct {__uint(type,BPF_MAP_TYPE_HASH);__uint(max_entries,16384);__type(key,struct rt_pid_count_key);__type(value,__u64);} pid_calls SEC(".maps");
struct {__uint(type,BPF_MAP_TYPE_HASH);__uint(max_entries,16384);__type(key,__u32);__type(value,__u32);} pid_parents SEC(".maps");
SEC("fentry") int observe(void *ctx){
 __u32 slot=config.which;__u64 *total=bpf_map_lookup_elem(&calls,&slot);if(total)++*total;
 struct rt_pid_count_key key={bpf_get_current_pid_tgid(),slot,(__u32)bpf_get_current_uid_gid()};
 __u64 *count=bpf_map_lookup_elem(&pid_calls,&key);
 if(!count){__u64 zero=0;bpf_map_update_elem(&pid_calls,&key,&zero,BPF_NOEXIST);count=bpf_map_lookup_elem(&pid_calls,&key);}if(count)__sync_fetch_and_add(count,1);
 struct task_struct *task=(void*)bpf_get_current_task();
 #pragma unroll
 for(int i=0;i<3;++i){
  struct task_struct *parent=0;__u32 pid=0,ppid=0;
  if(bpf_core_read(&pid,sizeof(pid),&task->tgid)||bpf_core_read(&parent,sizeof(parent),&task->real_parent)||!parent||bpf_core_read(&ppid,sizeof(ppid),&parent->tgid))break;
  if(!pid||!ppid)break;__u32 *old=bpf_map_lookup_elem(&pid_parents,&pid);
  if(!old){bpf_map_update_elem(&pid_parents,&pid,&ppid,BPF_NOEXIST);old=bpf_map_lookup_elem(&pid_parents,&pid);}if(old&&*old!=ppid)__sync_fetch_and_and(old,0);task=parent;
 }
 return 0;
}
char _license[] SEC("license")="GPL";
