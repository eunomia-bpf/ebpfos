// SPDX-License-Identifier: GPL-2.0-only
typedef unsigned long long __u64;
typedef unsigned int __u32;
typedef unsigned short __u16;
typedef unsigned char __u8;
typedef int __s32;
typedef long long __s64;
typedef __u16 __be16;
typedef __u32 __be32;
typedef __u32 __wsum;
#include <bpf/bpf_helpers.h>
#include "state.h"
struct bpf_iter_num { __u64 opaque[1]; } __attribute__((aligned(8)));
struct bpf_dynptr { __u64 opaque[2]; } __attribute__((aligned(8)));
extern void *bpf_dynptr_slice(const struct bpf_dynptr *,__u64,void *,__u64) __ksym;
struct {__uint(type,2);__uint(max_entries,1);__type(key,unsigned);__type(value,struct parameter_case);} cases SEC(".maps");
struct {__uint(type,2);__uint(max_entries,1);__type(key,unsigned);__type(value,struct parameter_payload);} payloads SEC(".maps");
SEC("syscall") int arguments(void *context)
{
 (void)context;unsigned key=0;struct parameter_case *v=bpf_map_lookup_elem(&cases,&key);if(!v)return 1;
 struct bpf_iter_num iterator;
#if WRONG==1
 int *bad=bpf_iter_num_next(&iterator);return bad?*bad:0;
#else
 v->initialization=bpf_iter_num_new(&iterator,v->start,v->end);
 v->sum=0;v->visits=0;int *next;
 while((next=bpf_iter_num_next(&iterator))){v->sum+=*next;v->visits++;}
 bpf_iter_num_destroy(&iterator);
 struct parameter_payload *payload=bpf_map_lookup_elem(&payloads,&key);if(!payload)return 2;
 unsigned char scratch[8];
 struct bpf_dynptr pointer;
 if(bpf_dynptr_from_mem(payload->bytes,sizeof(payload->bytes),0,&pointer))return 2;
#if WRONG==2
 unsigned char *slice=bpf_dynptr_slice(&pointer,v->offset,scratch,(v->offset&7)+1);
#else
 unsigned char *slice=bpf_dynptr_slice(&pointer,v->offset,scratch,sizeof(scratch));
#endif
 v->slice=slice?1U+slice[0]+slice[7]:0;
 return 0;
#endif
}
char arguments_license[] SEC("license")="GPL";
