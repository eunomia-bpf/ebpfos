// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#ifndef CASE
#define CASE 0
#endif
typedef unsigned long word;
const word values[4]={7,5,9,11};
volatile word choose=CASE==1 ? 0 : CASE==5 ? 1 : CASE==6 ? 4 : 3;
__attribute__((noinline)) word masked(const void *p __attribute__((btf_decl_tag("arg:readonly"))),word index)
{
 return ((const volatile word *)p)[index&3];
}
__attribute__((noinline)) word joined(const void *p __attribute__((btf_decl_tag("arg:readonly"))),word take)
{
 const volatile word *q=take ? p : (const word *)p+3;
 return *q;
}
__attribute__((noinline)) word guarded(const void *p __attribute__((btf_decl_tag("arg:nonnull"))),word index)
{
 return index<4 ? ((const volatile word *)p)[index] : 9;
}
__attribute__((noinline)) word nullable(const void *p __attribute__((btf_decl_tag("arg:readonly"))),word index)
{
 return p ? ((const volatile word *)p)[index&3] : 9;
}
__attribute__((noinline)) word unknown(const void *p __attribute__((btf_decl_tag("arg:readonly"))),word index)
{
 return ((const volatile word *)p)[index];
}
__attribute__((noinline)) word negative(const void *p __attribute__((btf_decl_tag("arg:readonly"))))
{
 return ((const volatile word *)p)[-1];
}
__attribute__((noinline)) word loop(const void *p __attribute__((btf_decl_tag("arg:readonly"))))
{
 word result=0;const volatile word *cursor=p;
 for(word i=0;i<4;++i)result+=*cursor++;
 return result;
}
SEC("syscall") int control(void *context)
{
#if CASE == 1
 return joined(values,choose);
#elif CASE == 2
 return masked(values+1,choose);
#elif CASE == 3
 return masked((void *)0,choose);
#elif CASE == 4
 return nullable(choose==3 ? (void *)0 : values,choose);
#elif CASE == 5
 return nullable(choose ? values : (void *)0,choose);
#elif CASE == 6
 return guarded(values,choose);
#elif CASE == 7
 return unknown(values,choose);
#elif CASE == 8
 return negative(values);
#elif CASE == 9
 return loop(values);
#else
 return masked(values,choose);
#endif
}
char LICENSE[] SEC("license")="GPL";
#ifdef NATIVE_ORACLE
int main(void) { return control((void *)0); }
#endif
