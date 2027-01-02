// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#ifndef CASE
#define CASE 0
#endif
#define NOINLINE __attribute__((noinline))
#define RESULT(N) __attribute__((btf_decl_tag("ret:ro_mem:" #N)))
#define INPUT __attribute__((btf_decl_tag("arg:readonly"),btf_decl_tag("arg:nonnull"),btf_decl_tag("arg:sz:2")))
const unsigned char a[4]={7,8,9,10}, b[8]={7,8,9,10,11,12,13,14};
volatile unsigned choice;
const unsigned char *leaf(unsigned);
const unsigned char *middle(unsigned);
NOINLINE const unsigned char *outer(unsigned n)
{
 __asm__ volatile("" ::: "memory");
 return middle(n);
}
#if CASE == 4
NOINLINE RESULT(5) const unsigned char *middle(unsigned n)
#else
NOINLINE const unsigned char *middle(unsigned n)
#endif
{
 __asm__ volatile("" ::: "memory");
 const unsigned char *p=leaf(n);
#if CASE == 1
 return p+1;
#elif CASE == 5
 *(unsigned char *)p=1;
 return p;
#else
 return p;
#endif
}
NOINLINE const unsigned char *leaf(unsigned n)
{
 __asm__ volatile("" ::: "memory");
 return n ? b : a;
}
NOINLINE RESULT(4) const unsigned char *borrow(unsigned n,const unsigned char *p INPUT,unsigned long length __attribute__((btf_decl_tag("arg:max:4"))))
{
 __asm__ volatile("" : : "r"(length) : "memory");
#if CASE == 3
 const unsigned char *r=leaf(n);
 return n ? r : p;
#else
 return p;
#endif
}
SEC("syscall") int control(void *ctx)
{
#if CASE == 2 || CASE == 3
 const unsigned char local[4]={7,8,9,10};
 const unsigned char *p=borrow(choice,local,4);
#else
 const unsigned char *p=outer(choice);
#endif
 return *(volatile const unsigned char *)p;
}
char LICENSE[] SEC("license")="GPL";
