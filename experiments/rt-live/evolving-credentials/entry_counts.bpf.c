// SPDX-License-Identifier: GPL-2.0-only
/* Removable shared-object witness, never used for selection or permissions. */
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_core_read.h>
#include "../function_entries_observe.h"
const volatile struct rt_observer_config config={};
struct group_info;
struct user_namespace;
struct cred {struct group_info *group_info;struct user_namespace *user_ns;} __attribute__((preserve_access_index));
struct task_struct {const struct cred *cred;} __attribute__((preserve_access_index));
struct {__uint(type,BPF_MAP_TYPE_PERCPU_ARRAY);__uint(max_entries,64);__type(key,__u32);__type(value,__u64);} calls SEC(".maps");
struct {__uint(type,BPF_MAP_TYPE_HASH);__uint(max_entries,16384);__type(key,struct rt_pid_count_key);__type(value,__u64);} pid_calls SEC(".maps");
struct {__uint(type,BPF_MAP_TYPE_HASH);__uint(max_entries,16384);__type(key,struct rt_pid_count_key);__type(value,__u64);} object_ids SEC(".maps");
SEC("fentry") int observe(void *context){
 __u32 slot=config.which;__u64 *total=bpf_map_lookup_elem(&calls,&slot);if(total)++*total;
 struct rt_pid_count_key key={bpf_get_current_pid_tgid(),slot,0};__u64 *count=bpf_map_lookup_elem(&pid_calls,&key);
 if(!count){__u64 zero=0;bpf_map_update_elem(&pid_calls,&key,&zero,BPF_NOEXIST);count=bpf_map_lookup_elem(&pid_calls,&key);}if(count)__sync_fetch_and_add(count,1);
 struct task_struct *task=(void*)bpf_get_current_task();const struct cred *cred=NULL;struct group_info *groups=NULL;struct user_namespace *ns=NULL;
 if(bpf_core_read(&cred,sizeof(cred),&task->cred)||!cred)return 0;
 if(bpf_core_read(&groups,sizeof(groups),&cred->group_info)||bpf_core_read(&ns,sizeof(ns),&cred->user_ns))return 0;
 __u64 value=(__u64)groups;key.reserved=4;bpf_map_update_elem(&object_ids,&key,&value,BPF_NOEXIST);
 key.reserved=1;bpf_map_update_elem(&object_ids,&key,&value,BPF_ANY);
 value=(__u64)cred;key.reserved=5;bpf_map_update_elem(&object_ids,&key,&value,BPF_NOEXIST);
 key.reserved=2;bpf_map_update_elem(&object_ids,&key,&value,BPF_ANY);
 value=(__u64)ns;key.reserved=3;bpf_map_update_elem(&object_ids,&key,&value,BPF_ANY);return 0;
}
char LICENSE[] SEC("license")="GPL";
