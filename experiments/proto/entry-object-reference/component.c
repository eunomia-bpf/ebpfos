// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include "abi.h"
struct publication_answer counts;
void entry_object_pause(void) __attribute__((section(".ksyms")));
static struct publication_answer *body_answer(){return &counts;}
#include <stddef.h>
#include "object.h"
#include "step.h"
__attribute__((noinline)) unsigned version_a(__u64 seed){return step_effect(seed,0,0);}
__attribute__((noinline)) unsigned version_b(__u64 seed){return step_effect(seed,1,0);}
static unsigned call_a(__u64 seed){return version_a(seed);}
static unsigned call_b(__u64 seed){return version_b(seed);}
#define BODY_NOINLINE __attribute__((noinline))
#define BODY_UNROLL _Pragma("clang loop unroll(full)")
#include "body.h"
__attribute__((section("tc"),used))
unsigned component(struct __sk_buff *ctx){return publication_body((__u64)ctx->cb[0]|((__u64)ctx->cb[1]<<32),ctx->mark,ctx->priority);}
__attribute__((section("license"),used)) char component_license[]="GPL";
