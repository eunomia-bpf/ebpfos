// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#ifndef CASE
#define CASE 0
#endif
typedef unsigned long word;
#ifdef NONNULL_PROFILE
#define INPUT_NONNULL __attribute__((btf_decl_tag("arg:nonnull")))
#else
#define INPUT_NONNULL
#endif
#ifdef READONLY_PROFILE
#define INPUT_READONLY __attribute__((btf_decl_tag("arg:readonly")))
#else
#define INPUT_READONLY
#endif
const word pairs[4]={7,5,9,11};
volatile unsigned choose=CASE==1 || CASE==6;
__attribute__((noinline)) word read_pair(const word *value INPUT_NONNULL INPUT_READONLY)
{
 return *(const volatile word *)value+*(const volatile word *)(value+1);
}
__attribute__((noinline)) word read_erased(const void *value INPUT_NONNULL INPUT_READONLY)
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
#ifdef NONNULL_PROFILE
__attribute__((noinline)) word nonnull_conditional(const void *value INPUT_NONNULL,unsigned enabled)
{
 return enabled ? *(const volatile word *)value : 9;
}
#endif
#ifdef READONLY_PROFILE
__attribute__((noinline)) word nullable_read(const void *value INPUT_READONLY)
{
 return value ? *(const volatile word *)value : 9;
}
__attribute__((noinline)) word readonly_violation(word *value INPUT_READONLY)
{
 return ++*value;
}
#endif
SEC("syscall") int control(void *context)
{
#if CASE == 2
 return CALL_PAIR(pairs+3);
#elif CASE == 3
 return CALL_PAIR((void *)0);
#elif CASE == 4
 return CALL_ERASED(choose ? pairs : pairs+2);
#elif CASE == 5 && defined(NONNULL_PROFILE)
 return nonnull_conditional((void *)0,choose);
#elif CASE == 6 && defined(NONNULL_PROFILE)
 return nonnull_conditional(choose ? pairs : pairs+2,choose);
#elif (CASE == 5 || CASE == 6) && defined(READONLY_PROFILE)
 return nullable_read(choose ? pairs : (void *)0);
#elif CASE == 7 && defined(READONLY_PROFILE)
 word value=7;
 return readonly_violation(&value);
#else
 return CALL_PAIR(choose ? pairs : pairs+2);
#endif
}
char LICENSE[] SEC("license")="GPL";
#ifdef NATIVE_ORACLE
int main(void) { return control((void *)0); }
#endif
