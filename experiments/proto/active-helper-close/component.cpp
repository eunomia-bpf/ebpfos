// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include "abi.h"
extern "C" {
struct rebind_answer counts;
__attribute__((noinline)) unsigned version_step(__u64 seed){counts.helper_result=step_value(seed,0);counts.helper_calls++;return 0;}
}
static rebind_answer *body_answer(){return &counts;}
static unsigned call_step(__u64 seed){return version_step(seed);}
#define BODY_NOINLINE __attribute__((noinline))
#define BODY_UNROLL _Pragma("clang loop unroll(full)")
#include "body.h"
extern "C" {
__attribute__((section("raw_tp/active_close_tp"),used))
unsigned component(struct bpf_raw_tracepoint_args *ctx){return rebind_body(ctx->args[0]);}
__attribute__((section("license"),used)) char component_license[]="GPL";
}
