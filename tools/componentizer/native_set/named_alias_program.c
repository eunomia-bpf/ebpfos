// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/types.h>
#include <bpf/bpf_helpers.h>
struct alias_context { unsigned long input,reserved[21],result; };
extern unsigned long alias_step(unsigned long);
SEC("syscall") int named_alias(struct alias_context *s)
{ s->result=alias_step(s->input);return 0; }
char _license[] SEC("license")="GPL";
