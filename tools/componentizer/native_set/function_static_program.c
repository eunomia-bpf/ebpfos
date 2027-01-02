// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/types.h>
#include <bpf/bpf_helpers.h>
struct static_context {unsigned long input,reserved[21],result;};
extern unsigned long local_static_read(unsigned long);
SEC("syscall") int function_static(struct static_context *s)
{s->result=local_static_read(s->input);return 0;}
char _license[] SEC("license")="GPL";
