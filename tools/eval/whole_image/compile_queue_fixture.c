// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/types.h>
#include <bpf/bpf_helpers.h>
struct queue_context { unsigned long input, reserved[21], result; };
SEC("syscall") int queued0(struct queue_context *s) { s->result=s->input*3+1;return 0; }
SEC("syscall") int queued1(struct queue_context *s) { s->result=s->input*5+2;return 0; }
SEC("syscall") int queued2(struct queue_context *s) { s->result=s->input*7+3;return 0; }
char _license[] SEC("license")="GPL";
