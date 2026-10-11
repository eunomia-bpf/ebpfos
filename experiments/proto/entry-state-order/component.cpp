// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include "abi.h"
extern "C" { struct publication_answer counts; void entry_state_pause() __attribute__((section(".ksyms"))); }
static publication_answer *body_answer(){return &counts;}
#include "step.h"
extern "C" {
__attribute__((noinline)) unsigned version_a(__u64 seed){return step_effect(seed,0,0);}
__attribute__((noinline)) unsigned version_b(__u64 seed){return step_effect(seed,1,0);}
}
static unsigned call_a(__u64 seed){return version_a(seed);}
static unsigned call_b(__u64 seed){return version_b(seed);}
#define BODY_NOINLINE __attribute__((noinline))
#define BODY_UNROLL _Pragma("clang loop unroll(full)")
#include "body.h"
extern "C" {
__attribute__((section("raw_tp/entry_state_tp"),used))
unsigned component(struct bpf_raw_tracepoint_args *ctx){return publication_body(ctx->args[0],ctx->args[1],ctx->args[2]);}
__attribute__((section("license"),used)) char component_license[]="GPL";
}
