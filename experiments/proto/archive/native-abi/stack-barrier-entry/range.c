// SPDX-License-Identifier: GPL-2.0
#include <linux/bpf.h>
#ifndef WITH_ATOMIC
#define WITH_ATOMIC 1
#endif
volatile unsigned char values[8] = {1, 2, 3, 4, 5, 6, 7, 8};
__attribute__((section("socket"), used))
unsigned range_control(struct __sk_buff *ctx)
{
 unsigned long long index = ctx->len & 7;
#if WITH_ATOMIC
 __sync_fetch_and_add(&index, 0);
#endif
 return values[index];
}
__attribute__((section("license"), used)) char range_license[] = "GPL";
