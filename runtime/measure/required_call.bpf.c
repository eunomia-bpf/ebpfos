// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#ifndef CASE
#define CASE 0
#endif
unsigned data=7;
volatile unsigned branch;
__attribute__((noinline)) unsigned leaf(unsigned *value)
{
 /* A source register barrier observes the address without adding code. */
 __asm__ volatile("" : : "r"(value) : "memory");
#if CASE == 2
 if(!value)return 9;
#endif
 return *(volatile unsigned *)value;
}
__attribute__((noinline)) unsigned middle(unsigned *value)
{
#if CASE == 1
 if(branch)return 9;
#endif
 return leaf(value);
}
__attribute__((noinline)) unsigned outer(unsigned *value)
{
 return middle(value);
}
SEC("syscall") int control(void *ctx)
{
#if CASE == 1 || CASE == 2 || CASE == 3
 return outer((void *)0);
#else
 return outer(&data);
#endif
}
char LICENSE[] SEC("license")="GPL";
