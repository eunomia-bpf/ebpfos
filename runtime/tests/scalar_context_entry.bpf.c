// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#ifdef TRAMPOLINE
extern unsigned long scalar_context_wait(unsigned long value) __ksym;
extern unsigned long scalar_context_clobber(void) __ksym;
unsigned long observed[4];
SEC("fentry/scalar_context_body")
unsigned long replace_old(unsigned long *ctx) { return scalar_context_wait(ctx[0]); }
SEC("fentry/scalar_context_body")
unsigned long replace_new(unsigned long *ctx) { return ctx[0]+1001; }
SEC("fentry/scalar_context_body")
int observer_entry(unsigned long *ctx) { observed[0]++;return 0; }
SEC("fexit/scalar_context_body")
int observer_exit(unsigned long *ctx) { observed[1]++;observed[2]=ctx[1];return 0; }
SEC("fexit/scalar_context_pair")
int observer_pair(unsigned long *ctx) { observed[3]=ctx[2];scalar_context_clobber();return 0; }
#else
#ifndef CASE
#define CASE 0
#endif
#if CASE == 1
#define TARGET "scalar_context_u32"
#define WIDTH "4"
#define WORD unsigned
#elif CASE == 2
#define TARGET "scalar_context_u16"
#define WIDTH "2"
#define WORD unsigned short
#elif CASE == 3 || CASE == 21
#define TARGET "scalar_context_u8"
#define WIDTH "1"
#define WORD unsigned char
#else
#define WORD unsigned long
#define WIDTH "8"
#if CASE == 7
#define TARGET "scalar_context_const"
#elif CASE == 8
#define TARGET "scalar_context_void"
#elif CASE == 9 || CASE == 18
#define TARGET "scalar_context_record"
#elif CASE == 10
#define TARGET "scalar_context_pointer"
#elif CASE == 14
#define TARGET "scalar_context_user"
#elif CASE == 17
#define TARGET "scalar_context_nullable"
#else
#define TARGET "scalar_context_u64"
#endif
#endif
#if CASE == 16 || CASE == 18 || CASE == 20 || CASE == 21
__attribute__((noinline)) int writer(unsigned long *value __attribute__((btf_decl_tag("arg:nonnull"))))
{
 *value=17;return 0;
}
#endif
#if CASE == 19
__attribute__((noinline)) unsigned long scalar_context_u64(unsigned long *value __attribute__((btf_decl_tag("arg:nonnull"))))
{
 *value=17;return 17;
}
#endif
#if CASE == 13
SEC("fexit/" TARGET)
#else
SEC("fentry/" TARGET)
#endif
#if CASE == 5
__attribute__((btf_decl_tag("ctx:scalar_rw:0:4")))
#elif CASE == 15
__attribute__((btf_decl_tag("ctx:scalar_rw:8:8")))
#elif CASE != 4
__attribute__((btf_decl_tag("ctx:scalar_rw:0:" WIDTH)))
#endif
int entry(unsigned long *ctx)
{
#if CASE == 11
 WORD *value=(WORD *)(unsigned long)*(volatile unsigned *)ctx;
#else
 WORD *value=(WORD *)ctx[0];
#endif
#if CASE == 6
 value[1]=17;
#elif CASE == 16 || CASE == 18
 return writer(value);
#elif CASE == 19
 return scalar_context_u64(value);
#elif CASE == 20
 return writer((void *)0);
#elif CASE == 21
 return writer((void *)value);
#else
 *value=17;
#endif
 return 0;
}
#endif
char LICENSE[] SEC("license")="GPL";
