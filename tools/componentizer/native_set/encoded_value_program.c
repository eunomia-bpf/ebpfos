// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/types.h>
#include <bpf/bpf_helpers.h>
struct encoded_context { unsigned long input,reserved[21],result; };
extern int encoded_step(unsigned);
SEC("syscall") int encoded_values(struct encoded_context *s)
{ s->result=(long)encoded_step(s->input);return 0; }
char _license[] SEC("license")="GPL";
