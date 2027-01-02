// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#ifndef CASE
#define CASE 0
#endif
struct ranged { __u32 limit; void *link; };
#if CASE == 1 || CASE == 3
static struct ranged source_object={8,0};
#else
static const struct ranged source_object={7,0};
#endif
#if CASE == 1 || CASE == 3
static __attribute__((used,noinline)) void static_writer(__u32 value)
{
#if CASE == 1
 source_object.limit=value & 15;
#else
 source_object.limit=value;
#endif
}
#endif
#if CASE == 2
static __attribute__((used,noinline)) void unknown_writer(struct ranged *p,__u32 value)
{
 p->limit=value;
}
#endif
static __attribute__((noinline)) __u32 read_limit(const struct ranged *p)
{
 return *(const volatile __u32 *)&p->limit;
}
SEC("syscall") int control(void) { return read_limit(&source_object); }
char LICENSE[] SEC("license")="GPL";
