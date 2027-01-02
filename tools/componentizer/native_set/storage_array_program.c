// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/types.h>
#include <bpf/bpf_helpers.h>
struct array_context { unsigned long input,reserved[21],result; };
extern unsigned long long array_step(unsigned long long);
SEC("syscall") int storage_array(struct array_context *s)
{ s->result=array_step(s->input);return 0; }
char _license[] SEC("license")="GPL";
