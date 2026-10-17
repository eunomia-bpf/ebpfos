// SPDX-License-Identifier: GPL-2.0
#include <linux/bpf.h>
#include "abi.h"
extern void px3_subnmi_fire(void) __attribute__((section(".ksyms")));
struct px3_stats counts;
static __attribute__((noinline)) void child(unsigned long long seed, unsigned kind,
                                           volatile unsigned long long *parent)
{
 volatile unsigned long long scratch[16];
#pragma clang loop unroll(full)
 for (unsigned i = 0; i < 16; i++) scratch[i] = seed + 0x100 + i;
 if (!kind) px3_subnmi_fire();
 unsigned bad = 0, parent_bad = 0;
#pragma clang loop unroll(full)
 for (unsigned i = 0; i < 16; i++) {
  bad |= scratch[i] != seed + 0x100 + i;
  parent_bad |= parent[i] != seed + i;
 }
 counts.child_calls[kind]++;
 counts.child_errors[kind] += bad != 0;
 counts.parent_errors[kind] += parent_bad != 0;
}
__attribute__((section("raw_tp/px3_subnmi_task_tp"), used))
unsigned component(struct bpf_raw_tracepoint_args *ctx)
{
 unsigned long long seed = ctx->args[0];
 unsigned kind = ctx->args[1] & 1;
 volatile unsigned long long scratch[16];
#pragma clang loop unroll(full)
 for (unsigned i = 0; i < 16; i++) scratch[i] = seed + i;
 child(seed, kind, scratch);
 unsigned bad = 0;
#pragma clang loop unroll(full)
 for (unsigned i = 0; i < 16; i++) bad |= scratch[i] != seed + i;
 counts.calls[kind]++;
 counts.errors[kind] += bad != 0;
 return 0;
}
__attribute__((section("license"), used)) char component_license[] = "GPL";
