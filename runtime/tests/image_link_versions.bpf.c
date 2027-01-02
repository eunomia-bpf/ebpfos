// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
/* A real nonzero frame is needed to test the compiler frame-size handoff. */
__attribute__((noinline)) long entry_target_a(long value)
{
 volatile long stack[4];
 stack[0] = value;stack[3] = value + 3;
 return stack[0] + stack[3] + 301;
}
__attribute__((noinline)) long entry_target_b(long value) { return value + 402; }
SEC("socket") int load_a(unsigned long *context) { return entry_target_a(context[0]); }
SEC("socket") int load_b(unsigned long *context) { return entry_target_b(context[0]); }
char LICENSE[] SEC("license") = "GPL";
