// SPDX-License-Identifier: GPL-2.0
#include <linux/bpf.h>
#ifndef VARIANT
#define VARIANT 0
#endif
#if VARIANT == 3
volatile unsigned long long shared_scratch;
#endif
__attribute__((section("socket"), used))
unsigned component(struct __sk_buff *ctx)
{
#if VARIANT == 3
 shared_scratch = ctx->len;
#define scratch shared_scratch
#elif VARIANT == 0
 unsigned long long scratch = ctx->len;
#else
 volatile unsigned long long scratch = ctx->len;
#endif
#if VARIANT >= 2
#pragma clang loop unroll(disable)
 for (unsigned i = 0; i < 256; i++)
  __sync_fetch_and_add(&scratch, 0);
#else
 __sync_fetch_and_add(&scratch, 0);
#endif
 return scratch;
}
__attribute__((section("license"), used)) char component_license[] = "GPL";
