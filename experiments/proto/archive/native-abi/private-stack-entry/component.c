// SPDX-License-Identifier: GPL-2.0
#include <linux/bpf.h>
#include "abi.h"
struct px3_stats counts;
__attribute__((section("raw_tp/px3_private_task_tp"), used))
unsigned component(struct bpf_raw_tracepoint_args *ctx)
{
 unsigned long long seed = ctx->args[0];
 unsigned kind = ctx->args[1] & 1;
 volatile unsigned long long scratch[8];
#pragma clang loop unroll(full)
 for (unsigned i = 0; i < 8; i++) scratch[i] = seed + i;
#pragma clang loop unroll(disable)
 for (unsigned i = 0; i < 256; i++) __sync_fetch_and_add(&scratch[0], 0);
 unsigned bad = 0;
#pragma clang loop unroll(full)
 for (unsigned i = 0; i < 8; i++) bad |= scratch[i] != seed + i;
 counts.calls[kind]++;
 counts.errors[kind] += bad != 0;
 return 0;
}
__attribute__((section("license"), used)) char component_license[] = "GPL";
