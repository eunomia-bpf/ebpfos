// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "state.h"
extern int bpf_dynptr_adjust(const struct bpf_dynptr*,__u64,__u64) __ksym;
extern int bpf_dynptr_clone(const struct bpf_dynptr*,struct bpf_dynptr*) __ksym;
extern __u64 bpf_dynptr_size(const struct bpf_dynptr*) __ksym;
struct {__uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);__type(key,__u32);__type(value,struct request);} requests SEC(".maps");
struct {__uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);__type(key,__u32);__type(value,struct response);} responses SEC(".maps");
SEC("raw_tracepoint/sys_enter") int observe(struct bpf_raw_tracepoint_args*ctx)
{
 if(ctx->args[1]!=110)return 0;
 __u32 key=0;struct request*q=bpf_map_lookup_elem(&requests,&key);struct response*r=bpf_map_lookup_elem(&responses,&key);
 if(!q||!r||q->pid!=(bpf_get_current_pid_tgid()>>32))return 0;r->calls++;
 if(q->mode){unsigned long value=0;r->parser_result=bpf_strtoul(q->buffer,64,q->flags,&value);r->parser_value=value;return 0;}
 __u32 variant=q->variant;struct bpf_dynptr original,copy;
 r->create_result=bpf_dynptr_from_mem(q->buffer,64,variant==6?1:0,&original);
 r->clone_result=bpf_dynptr_clone(&original,&copy);r->adjust_result=bpf_dynptr_adjust(&copy,q->start,q->end);
 if(variant==7&&bpf_dynptr_adjust(&original,0,32))return 0;
 r->source_size=bpf_dynptr_size(&original);r->clone_size=bpf_dynptr_size(&copy);
 if(variant!=6&&r->clone_size){
  unsigned char byte=0;r->read_result=bpf_dynptr_read(&byte,1,&copy,0,0);r->first=byte;byte=0xa0+variant;
  r->write_result=bpf_dynptr_write(&copy,0,&byte,1,0);
  __u64 offset=r->adjust_result?0:q->start;
  byte=0;r->read_result|=bpf_dynptr_read(&byte,1,&original,offset,0);r->source_after=byte;
 }
 return 0;
}
char LICENSE[] SEC("license")="GPL";
