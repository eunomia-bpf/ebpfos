// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
SEC("syscall") int invalid(void *ctx){return *(volatile int *)0x12345678UL;}
char LICENSE[] SEC("license")="GPL";
