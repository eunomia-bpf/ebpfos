// SPDX-License-Identifier: GPL-2.0
#include <linux/bpf.h>
#include "abi.h"
struct task_struct {int pid;} __attribute__((preserve_access_index));
static void *(*task_btf)(void)=(void *)BPF_FUNC_get_current_task_btf;
static __u64 (*time_ns)(void)=(void *)BPF_FUNC_ktime_get_ns;
static __u32 (*cpu_id)(void)=(void *)BPF_FUNC_get_smp_processor_id;
struct px3_stats counts;
__attribute__((section("raw_tp/px3_context_nmi_tp"),used))
unsigned component(struct bpf_raw_tracepoint_args *ctx){
 __u64 seed=ctx->args[0],expected_pid=ctx->args[1],expected_cpu=ctx->args[2];
 volatile __u64 words[16];
#pragma clang loop unroll(full)
 for(unsigned i=0;i<16;i++)words[i]=seed+i;
 struct task_struct *task=task_btf();unsigned pid=task->pid,cpu=cpu_id();__u64 now=time_ns();unsigned bad=0;
#pragma clang loop unroll(full)
 for(unsigned i=0;i<16;i++)bad|=words[i]!=seed+i;
 if(cpu<4){struct px3_cell *c=&counts.cpu[cpu];__sync_fetch_and_add(&c->calls,1);__sync_fetch_and_add(&c->local_errors,bad!=0);__sync_fetch_and_add(&c->pid_errors,pid!=expected_pid);__sync_fetch_and_add(&c->cpu_errors,cpu!=expected_cpu);c->last_ns=now;c->last_pid=pid;c->last_cpu=cpu;}
 return 0;
}
__attribute__((section("license"),used)) char component_license[]="GPL";
