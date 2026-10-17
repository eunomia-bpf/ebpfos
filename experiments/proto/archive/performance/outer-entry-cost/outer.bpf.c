// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
typedef unsigned long long U64;
struct regs {U64 r15,r14,r13,r12,bp,bx,r11,r10,r9,r8,ax,cx,dx,si,di,orig_ax,ip,cs,flags,sp,ss;};
struct pending {U64 begin,start,range;};
struct row {U64 task,start,range,value,begin,end;};
struct captured {U64 seen,missed;struct row rows[128];};
struct {__uint(type,BPF_MAP_TYPE_HASH);__uint(max_entries,256);__type(key,U64);__type(value,struct pending);} active SEC(".maps");
struct {__uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);__type(key,unsigned);__type(value,struct captured);} capture SEC(".maps");
SEC("kprobe/randomize_page") int before(struct regs *ctx){
 char comm[16]={0};bpf_get_current_comm(comm,sizeof(comm));
 if(__builtin_memcmp(comm,"busybox",8))return 0;
 U64 task=bpf_get_current_pid_tgid();struct pending p={.start=ctx->di,.range=ctx->si};
 if(bpf_map_update_elem(&active,&task,&p,BPF_ANY))return 0;
 struct pending *saved=bpf_map_lookup_elem(&active,&task);
 if(saved)saved->begin=bpf_ktime_get_ns();return 0;
}
SEC("kretprobe/randomize_page") int after(struct regs *ctx){
 U64 end=bpf_ktime_get_ns(),task=bpf_get_current_pid_tgid();
 struct pending *p=bpf_map_lookup_elem(&active,&task);if(!p)return 0;
 unsigned key=0;struct captured *out=bpf_map_lookup_elem(&capture,&key);
 if(out){U64 i=__sync_fetch_and_add(&out->seen,1);if(i<128)out->rows[i]=(struct row){task,p->start,p->range,ctx->ax,p->begin,end};else __sync_fetch_and_add(&out->missed,1);}
 bpf_map_delete_elem(&active,&task);return 0;
}
char probe_license[] SEC("license")="GPL";
