// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#define INTERNAL __attribute__((noinline))
#define ENTRY __attribute__((noinline))
#include "minimal_functions.h"
SEC("component/rt_min_a") int first(unsigned long *ctx) { return rt_min_a(ctx[0]); }
SEC("component/rt_min_b") int second(unsigned long *ctx) { return rt_min_b(ctx[0]); }
SEC("component/rt_min_c") int third(unsigned long *ctx) { return rt_min_c(ctx[0]); }
char LICENSE[] SEC("license") = "GPL";
