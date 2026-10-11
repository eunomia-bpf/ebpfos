// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include "abi.h"
struct timespec64 { __s64 tv_sec, tv_nsec; };
extern "C" void *bpf_rdonly_cast(const void *,__u32) __attribute__((section(".ksyms")));
static long (*probe_read)(void *,__u32,const void *)=
 reinterpret_cast<long (*)(void *,__u32,const void *)>(BPF_FUNC_probe_read_kernel);
extern "C" {struct read_counts counts;}
static read_cell *body_cell(unsigned index){return &counts.cell[index];}
static __u64 expected_value(unsigned i){return i>=2?0:i==0?0xa5a5a5a5a5a5a5a5ULL:0;}
static __s64 expected_status(unsigned i){return READ_MODE==1&&i>=2?-14:0;}
static void read_one(const void *address,read_answer *answer){
#if READ_MODE == 1
 answer->status=probe_read(&answer->value,8,address);
#else
 auto *typed=static_cast<const timespec64 *>(bpf_rdonly_cast(address,TIMESPEC_TYPE));
 answer->value=*reinterpret_cast<const volatile __s64 *>(&typed->tv_sec);
 answer->status=0; // The untrusted load supplies no fault-status result.
#endif
}
#define BODY_NOINLINE __attribute__((noinline))
#define BODY_UNROLL _Pragma("clang loop unroll(full)")
#include "body.h"
extern "C" {
__attribute__((section("raw_tp/nmi_fault_read_tp"),used))
unsigned component(struct bpf_raw_tracepoint_args *ctx){
 unsigned index=ctx->args[1];if(index>=READ_CASES)return 0;
 read_body(reinterpret_cast<const void *>(ctx->args[0]),index,ctx->args[2]);return 0;
}
__attribute__((section("license"),used)) char component_license[]="GPL";
}
