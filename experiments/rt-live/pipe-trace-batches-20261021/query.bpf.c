// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
struct request {__u32 pid,ready;__s64 result;__u32 calls;};
struct {__uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);__type(key,__u32);__type(value,struct request);} requests SEC(".maps");
SEC("syscall") int query(void*ctx)
{
 (void)ctx;
 __u32 key=0;struct request*r=bpf_map_lookup_elem(&requests,&key);if(!r||!r->ready||r->pid!=(bpf_get_current_pid_tgid()>>32))return 0;
 char name[]="task_struct";r->result=bpf_btf_find_by_name_kind(name,sizeof(name),4,0);r->calls++;r->ready=0;return 0;
}
char LICENSE[] SEC("license")="GPL";
