// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <asm/types.h>
typedef __u16 __be16;typedef __u32 __be32;typedef __u32 __wsum;
#include "native_types.h"
#include <bpf/bpf_helpers.h>
#if CASE == 0
volatile unsigned long address_bits=1;
__attribute__((noinline)) int ignored(const struct file_operations *p){return 17;}
SEC("socket") __attribute__((optnone)) int entry(void *ctx){
 const struct file_operations *p=(void *)address_bits;
 asm volatile("" : "+r"(p));
 return ignored(p);
}
#elif CASE == 1
SEC("freplace/ignored") int replacement(const struct file_operations *p){return 23;}
#elif CASE == 2
SEC("freplace/ignored") int replacement(const struct file_operations *p __attribute__((btf_decl_tag("arg:trusted")))){return p->fop_flags;}
#elif CASE == 3
SEC("fentry/ignored") int trace(void *ctx){return *(volatile unsigned long *)ctx ? 0 : 1;}
#elif CASE == 4
SEC("fentry/ignored") int trace(void *ctx){return 0;}
#endif
char LICENSE[] SEC("license")="GPL";
