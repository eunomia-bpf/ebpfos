// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
/* Deliberately inadmissible input: no runtime or verifier change admits it. */
SEC("raw_tracepoint") int rejected_resolution(void *context)
{return *(volatile int *)(unsigned long)1;}
char LICENSE[] SEC("license")="GPL";
