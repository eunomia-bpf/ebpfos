// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#ifndef CASE
#define CASE 0
#endif
typedef unsigned long word;
const word pairs[4]={7,5,9,11};
volatile unsigned choose=CASE==1;
__attribute__((noinline)) word read_pair(const word *value)
{
 return *(const volatile word *)value+*(const volatile word *)(value+1);
}
__attribute__((noinline)) word read_erased(const void *value)
{
 return *(const volatile word *)value;
}
#ifdef FORWARDED_PROFILE
__attribute__((noinline)) word forward_pair(const void *value) { return read_pair(value); }
__attribute__((noinline)) word forward_erased(const void *value) { return read_erased(value); }
#define CALL_PAIR forward_pair
#define CALL_ERASED forward_erased
#else
#define CALL_PAIR read_pair
#define CALL_ERASED read_erased
#endif
SEC("syscall") int control(void *context)
{
#if CASE == 2
 return CALL_PAIR(pairs+3);
#elif CASE == 3
 return CALL_PAIR((void *)0);
#elif CASE == 4
 return CALL_ERASED(choose ? pairs : pairs+2);
#else
 return CALL_PAIR(choose ? pairs : pairs+2);
#endif
}
char LICENSE[] SEC("license")="GPL";
#ifdef NATIVE_ORACLE
int main(void) { return control((void *)0); }
#endif
