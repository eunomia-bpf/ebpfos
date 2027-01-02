// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
/* The source body and C pointer ABI match the native fixture. This tier
 * trusts that source; it does not manufacture a verified pointer result. */
__attribute__((noinline)) long *entry_pointer(long *value) { asm volatile("" : "+r"(value)); return value; }
SEC("socket") int load_pointer(unsigned long *context) { return entry_pointer((long *)0) != 0; }
char LICENSE[] SEC("license") = "GPL";
