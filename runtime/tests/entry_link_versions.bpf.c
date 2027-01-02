// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
__attribute__((__noinline__)) long entry_target_a(long value) { return value + 301; }
__attribute__((__noinline__)) long entry_target_b(long value) { return value + 402; }
SEC("socket") int load_a(unsigned long *context) { return entry_target_a(context[0]); }
SEC("socket") int load_b(unsigned long *context) { return entry_target_b(context[0]); }
char LICENSE[] SEC("license") = "GPL";
