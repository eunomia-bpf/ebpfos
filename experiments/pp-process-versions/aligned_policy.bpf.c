// SPDX-License-Identifier: GPL-2.0-only
/* Intentional memory-policy variant: preserve 64-KiB split boundaries.
 * The unused VMA pointer stays erased; the real address argument is used.
 * No helper, map or BPF execution context is needed on a policy call. */
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
__attribute__((noinline)) int special_mapping_split(unsigned long vma,unsigned long address)
{asm volatile(""::"r"(vma));return (address&65535)?-22:0;}
SEC("raw_tp/sys_enter") __attribute__((optnone)) int load_root(void *context)
{return special_mapping_split(0,0);}
char LICENSE[] SEC("license")="GPL";
