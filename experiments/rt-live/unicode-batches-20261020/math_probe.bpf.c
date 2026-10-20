// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
struct math_case {__u64 base;__u32 exponent,padding;__u64 result;};
struct {__uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);__type(key,__u32);__type(value,struct math_case);} cases SEC(".maps");
extern __u64 int_pow(__u64 base,unsigned exponent);
SEC("syscall") int math_probe(void *ctx)
{
 (void)ctx;__u32 key=0;struct math_case *value=bpf_map_lookup_elem(&cases,&key);if(!value)return 1;
 value->result=int_pow(value->base,value->exponent);return 0;
}
char math_license[] SEC("license")="GPL";
