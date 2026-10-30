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
#ifdef SOURCE_NESTED_TABLE
struct callback_holder {unsigned long tag;struct v_operations methods[2];};
const struct callback_holder v_ops_callbacks[2] __attribute__((used)) = {
 {11,{{v_ops_step,v_ops_other},{v_ops_step,v_ops_other}}},
 {22,{{v_ops_step,v_ops_other},{v_ops_step,v_ops_other}}}
};
#else
const struct v_operations v_ops_callbacks __attribute__((used)) = {v_ops_step,v_ops_other};
#endif
#endif
#ifndef SOURCE_DISCOVERY
SEC("component/v_ops_step") int step(unsigned long *ctx) { return v_ops_step(ctx[0]); }
SEC("component/v_ops_other") int other(unsigned long *ctx) { return v_ops_other(ctx[0]); }
char LICENSE[] SEC("license") = "GPL";
#endif
#ifdef SOURCE_NATIVE
int main(void) {return v_ops_step(7)!=7+STEP || v_ops_other(9)!=449;}
#endif
