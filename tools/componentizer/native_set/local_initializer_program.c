// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/types.h>
#include <bpf/bpf_helpers.h>
struct local_context { unsigned long input,reserved[21],result; };
extern unsigned long local_template(unsigned long);
SEC("syscall") int local_initializer(struct local_context *s)
{ s->result=local_template(s->input);return 0; }
char _license[] SEC("license")="GPL";
