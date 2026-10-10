// SPDX-License-Identifier: GPL-2.0
#include <linux/bpf.h>
#include "abi.h"
struct px3_memory scratch = PX3_MEMORY_INIT;
__attribute__((section("socket"), used))
unsigned component(struct __sk_buff *ctx)
{
 unsigned index = ctx->mark & 3;
 switch (ctx->len) {
 case 0: __sync_fetch_and_add(&scratch.common.value, 0); break;
 case 1: __sync_fetch_and_add(&scratch.packed[index], 0); break;
 case 2: __sync_fetch_and_add(&scratch.separate[index].value, 0); break;
 }
 return 0;
}
__attribute__((section("license"), used)) char component_license[] = "GPL";
