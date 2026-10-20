// SPDX-License-Identifier: GPL-2.0-only
#include "types.h"
typedef int __s32;
typedef __u16 __be16;
typedef __u32 __be32;
typedef __u32 __wsum;
#include <bpf/bpf_helpers.h>
#if WIDTH==8
typedef __u8 result_type;
#elif WIDTH==16
typedef __u16 result_type;
#elif WIDTH==32
typedef __u32 result_type;
#else
typedef __u64 result_type;
#endif
struct bpf_iter_num { __u64 opaque[1]; } __attribute__((aligned(8)));
struct {__uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);__type(key,unsigned);__type(value,unsigned);} results SEC(".maps");
#if WRONG
__attribute__((noinline)) result_type inspect(struct vm_area_struct *object __attribute__((btf_decl_tag("arg:trusted"))))
{return object->vm_start+0x12345678;}
#else
__attribute__((noinline)) result_type inspect(struct task_struct *object __attribute__((btf_decl_tag("arg:trusted"))))
{return object->pid+0x12345678;}
#endif
SEC("syscall") int widths_test(void *context)
{
 (void)context;unsigned key=0,*result=bpf_map_lookup_elem(&results,&key);if(!result)return 1;
 struct task_struct *task=bpf_get_current_task_btf();
#if WRONG
 *result=inspect((struct vm_area_struct *)task)!=0;
#else
 struct bpf_iter_num iterator;
 int initialized=bpf_iter_num_new(&iterator,0,0);bpf_iter_num_destroy(&iterator);
 if(initialized)return 2;
 __u64 expected=(__u32)bpf_get_current_pid_tgid()+0x12345678;
#if WIDTH<64
 expected&=(1ULL<<WIDTH)-1;
#endif
 *result=inspect(task)==expected;
#endif
 return 0;
}
char widths_license[] SEC("license")="GPL";
