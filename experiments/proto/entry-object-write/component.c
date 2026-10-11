/* SPDX-License-Identifier: GPL-2.0-only */
#include <linux/bpf.h>
#include <stddef.h>
#include "abi.h"
struct answer counts;
static struct answer *body_answer(void) { return &counts; }
void entry_write_pause(void) __attribute__((section(".ksyms")));
#include "object.h"
#include "step.h"
__attribute__((noinline)) unsigned version_a(__u64 value) { return step_effect(value, 0, 0); }
__attribute__((noinline)) unsigned version_b(__u64 value) { return step_effect(value, 1, 0); }
static unsigned call_a(__u64 value) { return version_a(value); }
static unsigned call_b(__u64 value) { return version_b(value); }
#define BODY_NOINLINE __attribute__((noinline))
#define BODY_UNROLL _Pragma("clang loop unroll(full)")
#define BODY_READ(x) (*(volatile __u64 *)&(x))
#include "body.h"
__attribute__((section("tc"), used)) unsigned component(struct __sk_buff *ctx) {
 return entry_body((__u64)ctx->cb[0] | ((__u64)ctx->cb[1] << 32), ctx->mark, ctx->priority);
}
__attribute__((section("license"), used)) char component_license[] = "GPL";
