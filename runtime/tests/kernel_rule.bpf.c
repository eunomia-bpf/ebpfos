// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf_kernel_rule.h>
#define SEC(name) __attribute__((section(name), used))
SEC("kernel_rule")
int sample(struct bpf_kernel_rule_ctx *context)
{ return context->sample_hash % 100 == 0 ? 1 : 0; }
char _license[] SEC("license") = "GPL";
