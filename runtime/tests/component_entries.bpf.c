// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#ifndef HELPER_LINKAGE
#define HELPER_LINKAGE static
#endif
#ifndef STEP
#define STEP 1
#endif
HELPER_LINKAGE __attribute__((noinline)) long rt_member_helper(long value) { return value + STEP; }
__attribute__((noinline)) long rt_component_a(long value) { return rt_member_helper(value); }
__attribute__((noinline)) long rt_component_b(long value) { return rt_member_helper(value) + 1; }
SEC("component/rt_component_a") int first(unsigned long *ctx) { return rt_component_a(ctx[0]); }
SEC("component/rt_component_b") int second(unsigned long *ctx) { return rt_component_b(ctx[0]); }
#ifdef LEGACY_ROOT
SEC("component/rt_member_helper") int extra(unsigned long *ctx) { return rt_member_helper(ctx[0]); }
#endif
char LICENSE[] SEC("license") = "GPL";
