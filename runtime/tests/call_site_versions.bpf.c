// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
__attribute__((__noinline__)) long site_target_a(long value) { return value + 3001; }
SEC("component/site_target_a")
int load_a(unsigned long *context) { return site_target_a(context[0]); }
char LICENSE[] SEC("license") = "GPL";
