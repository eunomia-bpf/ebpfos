// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "state.h"
struct bpf_iter_bits {__u64 __opaque[2];} __attribute__((aligned(8)));
extern int bpf_iter_bits_new(struct bpf_iter_bits*,const __u64*,__u32) __ksym;
extern int *bpf_iter_bits_next(struct bpf_iter_bits*) __ksym;
extern void bpf_iter_bits_destroy(struct bpf_iter_bits*) __ksym;
struct {__uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);__type(key,__u32);__type(value,struct request);} requests SEC(".maps");
struct {__uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);__type(key,__u32);__type(value,struct response);} responses SEC(".maps");
SEC("raw_tracepoint/sys_enter") int observe(struct bpf_raw_tracepoint_args*ctx)
{
 if(ctx->args[1]!=110)return 0; /* x86-64 getppid */
 __u32 key=0;struct request*q=bpf_map_lookup_elem(&requests,&key);struct response*r=bpf_map_lookup_elem(&responses,&key);
 if(!q||!r||q->pid!=(bpf_get_current_pid_tgid()>>32))return 0;
 struct bpf_iter_bits it;r->count=0;r->calls++;r->result=bpf_iter_bits_new(&it,q->bits,q->words);
 if(!r->result){
  #pragma unroll
  for(unsigned i=0;i<4;i++){int*bit=bpf_iter_bits_next(&it);if(bit){r->seen[i]=*bit;r->count++;}}
 }
 bpf_iter_bits_destroy(&it);return 0;
}
char LICENSE[] SEC("license")="GPL";
