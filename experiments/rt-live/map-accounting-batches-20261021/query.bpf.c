// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <stdbool.h>
#include <bpf/bpf_helpers.h>
#include "state.h"
extern bool bpf_dynptr_is_rdonly(const struct bpf_dynptr*) __ksym;
extern __u64 bpf_dynptr_size(const struct bpf_dynptr*) __ksym;
struct {__uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);__type(key,__u32);__type(value,struct request);} requests SEC(".maps");
struct {__uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);__type(key,__u32);__type(value,struct response);} responses SEC(".maps");
SEC("raw_tracepoint/sys_enter") int observe(struct bpf_raw_tracepoint_args*ctx)
{
 if(ctx->args[1]!=110)return 0;
 __u32 key=0;struct request*q=bpf_map_lookup_elem(&requests,&key);struct response*r=bpf_map_lookup_elem(&responses,&key);
 if(!q||!r||q->pid!=(bpf_get_current_pid_tgid()>>32))return 0;
 void*buffer=q->buffer;struct bpf_dynptr pointer;
 switch(q->variant){
 case 0:r->result=bpf_dynptr_from_mem(buffer,0,0,&pointer);break;
 case 1:r->result=bpf_dynptr_from_mem(buffer,1,0,&pointer);break;
 case 2:r->result=bpf_dynptr_from_mem(buffer,16,0,&pointer);break;
 case 3:r->result=bpf_dynptr_from_mem(buffer,32,0,&pointer);break;
 default:r->result=bpf_dynptr_from_mem(buffer,32,1,&pointer);break;
 }
 r->is_rdonly=bpf_dynptr_is_rdonly(&pointer);r->size=bpf_dynptr_size(&pointer);r->calls++;return 0;
}
char LICENSE[] SEC("license")="GPL";
