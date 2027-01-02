// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <asm/types.h>
typedef __u16 __be16;
typedef __u32 __be32;
typedef __u32 __wsum;
#include "native_types.h"
#include <bpf/bpf_helpers.h>
#define GLOBAL __attribute__((noinline))
#define TRUSTED __attribute__((btf_decl_tag("arg:trusted")))
#define UNTRUSTED __attribute__((btf_decl_tag("arg:untrusted")))
extern const struct file_operations generic_ro_fops __ksym;
volatile unsigned long address_bits=CASE==1 ? 0 : 1;
#if CASE == 0
GLOBAL unsigned reader(const volatile struct file_operations *p) {return p->fop_flags+17;}
#elif CASE == 1
GLOBAL unsigned reader(const volatile struct file_operations *p) {return p ? p->fop_flags+17 : 23;}
#elif CASE == 2
GLOBAL unsigned reader(const volatile struct file_operations *p) {struct module *m=p->owner;return m ? m->state+17 : 23;}
#elif CASE == 3
GLOBAL unsigned leaf(const volatile struct file_operations *p) {return p->fop_flags+17;}
GLOBAL unsigned reader(const volatile struct file_operations *p) {return leaf(p);}
#elif CASE == 4
GLOBAL unsigned reader(const volatile struct file_operations *p) {return p->fop_flags;}
#elif CASE == 5
GLOBAL unsigned reader(struct file_operations *p) {p->fop_flags=0;return 17;}
#elif CASE == 6
GLOBAL unsigned reader(struct file_operations *p UNTRUSTED) {p->fop_flags=0;return 17;}
#elif CASE == 7
GLOBAL unsigned need_trust(struct module *p TRUSTED) {return p->state;}
GLOBAL unsigned reader(const volatile struct file_operations *p) {struct module *m=p->owner;return m ? need_trust(m) : 23;}
#elif CASE == 8
GLOBAL unsigned reader(const volatile struct file_operations *p TRUSTED) {return p->fop_flags+17;}
#elif CASE == 9
GLOBAL unsigned reader(const volatile struct file_operations *p UNTRUSTED) {return p->fop_flags+17;}
#elif CASE == 10
GLOBAL unsigned reader(const volatile struct file_operations *p) {return p->fop_flags+17;}
#endif
SEC("syscall") __attribute__((optnone)) int entry(void *ctx) {
 const volatile struct file_operations *input=&generic_ro_fops;
 asm volatile("" : "+r"(input));
#if CASE == 1
 return reader((void *)address_bits);
#elif CASE == 4 || CASE == 8
 return reader((void *)address_bits);
#elif CASE == 5 || CASE == 6
 return reader((void *)input);
#elif CASE == 10
 struct file_operations local={};return reader(&local);
#else
 return reader(input);
#endif
}
char LICENSE[] SEC("license")="GPL";
