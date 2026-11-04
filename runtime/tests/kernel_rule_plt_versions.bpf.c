// SPDX-License-Identifier: GPL-2.0-only
#ifndef L6_PLT_BIAS
#define L6_PLT_BIAS 94
#endif
__attribute__((noinline)) long l6_plt_target(long value) { return value + L6_PLT_BIAS; }
__attribute__((section("socket")))
int load(unsigned long *context) { return l6_plt_target(context[0]); }
char _license[] __attribute__((section("license"))) = "GPL";
