// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "state.h"
extern int bpf_iter_num_new(struct bpf_iter_num*,int,int) __ksym;
extern int *bpf_iter_num_next(struct bpf_iter_num*) __ksym;
extern void bpf_iter_num_destroy(struct bpf_iter_num*) __ksym;
extern void *bpf_arena_alloc_pages(void*,void*,__u32,int,__u64) __ksym;
extern void bpf_arena_free_pages(void*,void*,__u32) __ksym;
struct {__uint(type,BPF_MAP_TYPE_ARENA);__uint(max_entries,64);__uint(map_flags,BPF_F_MMAPABLE);} arena SEC(".maps");
struct {__uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);__type(key,__u32);__type(value,struct request);} requests SEC(".maps");
struct {__uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);__type(key,__u32);__type(value,struct response);} responses SEC(".maps");
SEC("raw_tracepoint/sys_enter") int observe(struct bpf_raw_tracepoint_args*ctx)
{
 if(ctx->args[1]!=110)return 0;
 __u32 key=0;struct request*q=bpf_map_lookup_elem(&requests,&key);struct response*r=bpf_map_lookup_elem(&responses,&key);
 if(!q||!r||q->pid!=(bpf_get_current_pid_tgid()>>32))return 0;
 r->calls++;
 if(q->mode==1){r->address=(__u64)bpf_arena_alloc_pages(&arena,0,1,-1,0);return 0;}
 if(q->mode==2){bpf_arena_free_pages(&arena,(void*)q->address,1);return 0;}
 struct bpf_iter_num it;r->count=0;r->result=bpf_iter_num_new(&it,q->start,q->end);
 if(!r->result){
  #pragma unroll
  for(unsigned i=0;i<4;i++){int*number=bpf_iter_num_next(&it);if(number){r->seen[i]=*number;r->count++;}}
 }
 bpf_iter_num_destroy(&it);return 0;
}
char LICENSE[] SEC("license")="GPL";
