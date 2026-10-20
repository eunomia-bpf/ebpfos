// SPDX-License-Identifier: GPL-2.0-only
#include "types.h"
typedef int __s32;
typedef __u16 __be16;
typedef __u32 __be32;
typedef __u32 __wsum;
#include <bpf/bpf_helpers.h>
struct {__uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);__type(key,unsigned);__type(value,unsigned);} results SEC(".maps");
#if WRONG
__attribute__((noinline)) unsigned long inspect(struct vm_area_struct *object __attribute__((btf_decl_tag("arg:trusted")))) { return object->vm_start; }
#else
__attribute__((noinline)) unsigned long inspect(struct task_struct *object __attribute__((btf_decl_tag("arg:trusted")))) { return object->pid; }
#endif
SEC("syscall") int typed_test(void *context)
{
 (void)context;unsigned key=0,*result=bpf_map_lookup_elem(&results,&key);if(!result)return 1;
 struct task_struct *task=bpf_get_current_task_btf();
#if WRONG
 *result=inspect((struct vm_area_struct *)task)!=0;
#else
 *result=inspect(task)==(__u32)bpf_get_current_pid_tgid();
#endif
 return 0;
}
char typed_license[] SEC("license")="GPL";
