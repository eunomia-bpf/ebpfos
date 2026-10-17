// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include "abi.h"
extern "C" void gate_fire(unsigned phase) __attribute__((section(".ksyms")));
extern "C" {struct gate_stats counts;}
static gate_stats *body_stats(){return &counts;}
static __u64 gate_cas(__u64 *word,__u64 expected,__u64 value){return __sync_val_compare_and_swap(word,expected,value);}
#define BODY_NOINLINE __attribute__((noinline))
#define BODY_UNROLL _Pragma("clang loop unroll(full)")
#include "body.h"
extern "C" {
__attribute__((section("raw_tp/nmi_gate_task_tp"),used))
unsigned task_entry(struct bpf_raw_tracepoint_args *ctx){return gate_outer(ctx->args[0]);}
__attribute__((section("raw_tp/nmi_gate_entry_tp"),used))
unsigned nmi_entry(struct bpf_raw_tracepoint_args *ctx){
 unsigned index=ctx->args[1],phase=ctx->args[2];if(index>2||phase>1)return 0;
 return gate_inner(ctx->args[0],index,phase);
}
__attribute__((section("license"),used)) char component_license[]="GPL";
}
