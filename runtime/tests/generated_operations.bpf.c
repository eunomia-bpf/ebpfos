// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#ifndef STEP
#define STEP 330
#endif
__attribute__((noinline)) long v_ops_step(long value) { return value+STEP; }
__attribute__((noinline)) long v_ops_other(long value) { return value+440; }
#ifdef SOURCE_TABLE
struct v_operations {long (*step)(long);long (*other)(long);};
const struct v_operations v_ops_callbacks __attribute__((used)) = {v_ops_step,v_ops_other};
#endif
SEC("component/v_ops_step") int step(unsigned long *ctx) { return v_ops_step(ctx[0]); }
SEC("component/v_ops_other") int other(unsigned long *ctx) { return v_ops_other(ctx[0]); }
char LICENSE[] SEC("license") = "GPL";
