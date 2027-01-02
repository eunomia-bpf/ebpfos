// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <asm/types.h>
typedef __u16 __be16;typedef __u32 __be32;typedef __u32 __wsum;
#include "native_types.h"
#include <bpf/bpf_helpers.h>
#define BODY __attribute__((noinline))
#define TAG(x) __attribute__((btf_decl_tag(x)))
extern const struct file_operations generic_ro_fops __ksym;
volatile unsigned long address_bits=1;
volatile unsigned condition;
#if CASE == 1
BODY int ignored(void *p){return 17;}
#elif CASE == 2
struct opaque;
BODY int ignored(struct opaque *p){return 17;}
#elif CASE == 3
BODY int ignored(const struct file_operations *p){return p->fop_flags;}
#elif CASE == 4
BODY int ignored(struct file_operations *p){p->fop_flags=0;return 17;}
#elif CASE == 5
BODY int ignored(const struct file_operations *p,unsigned flag){return flag ? p->fop_flags : 17;}
#elif CASE == 6
BODY int ignored(const struct file_operations *p TAG("arg:trusted")){return 17;}
#elif CASE == 7
BODY int ignored(void *p TAG("arg:untrusted")){return 17;}
#elif CASE == 8
BODY int ignored(const struct file_operations __attribute__((btf_type_tag("user"))) *p){return 17;}
#elif CASE == 9
BODY int ignored(const volatile unsigned *a TAG("arg:untrusted"),void *p){return *a;}
#elif CASE == 10
BODY int leaf(void *p){return 17;}
BODY int ignored(void *p){return leaf(p);}
#elif CASE == 11
BODY int ignored(const unsigned *p TAG("arg:nonnull")){return 17;}
#elif CASE == 12
BODY int ignored(void *p){return p ? 17 : 0;}
#elif CASE == 13
BODY int ignored(unsigned long a,unsigned long b,unsigned long c,unsigned long d,unsigned long e,const struct file_operations *p){return a+b+c+d+e+2;}
#else
BODY int ignored(const struct file_operations *p){return 17;}
#endif
SEC("syscall") __attribute__((optnone)) int entry(void *ctx){
 const struct file_operations *p=&generic_ro_fops;
 asm volatile("" : "+r"(p));
#if CASE == 1 || CASE == 2 || CASE == 6 || CASE == 7 || CASE == 10 || CASE == 12
 return ignored((void *)address_bits);
#elif CASE == 5
 return ignored(p,condition);
#elif CASE == 9
 unsigned value=17;return ignored(&value,(void *)address_bits);
#elif CASE == 11
 return ignored(0);
#elif CASE == 13
 return ignored(1,2,3,4,5,p);
#elif CASE == 4
 return ignored((void *)p);
#else
 return ignored(p);
#endif
}
char LICENSE[] SEC("license")="GPL";
