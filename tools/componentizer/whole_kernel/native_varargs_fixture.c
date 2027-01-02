// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <stdarg.h>
#include "native_varargs_fixture.h"

__attribute__((noinline)) unsigned long native_va_sum(unsigned n, ...) {
 va_list original, copy;
 va_start(original, n);va_copy(copy, original);
 unsigned long result=0;
 for (unsigned i=0;i<n;++i) {
  unsigned long a=va_arg(original,unsigned long),b=va_arg(copy,unsigned long);
  result+=(a^(b*3))+i;
 }
 va_end(copy);va_end(original);return result;
}
__attribute__((noinline)) unsigned long native_va_six(unsigned long a,unsigned long b,
 unsigned long c,unsigned long d,unsigned long e,unsigned long f,...) {
 va_list args;va_start(args,f);
 unsigned long x=va_arg(args,unsigned long),y=va_arg(args,unsigned long),z=va_arg(args,unsigned long);
 va_end(args);return (a+2*b+3*c+4*d+5*e+6*f)^(x+7*y+11*z);
}
__attribute__((noinline)) unsigned long native_va_eight(unsigned long a,unsigned long b,
 unsigned long c,unsigned long d,unsigned long e,unsigned long f,unsigned long g,unsigned long h,...) {
 va_list args;va_start(args,h);
 unsigned long x=va_arg(args,unsigned long),y=va_arg(args,unsigned long),z=va_arg(args,unsigned long);
 va_end(args);return (a+2*b+3*c+4*d+5*e+6*f+7*g+8*h)^(x+7*y+11*z);
}
__attribute__((noinline)) unsigned long native_va_unused(unsigned seed,...) {
 return seed+17UL;
}
__attribute__((noinline)) unsigned long native_va_mixed(void *expected,...) {
 va_list args;va_start(args,expected);
 int a=va_arg(args,int);
 unsigned long b=va_arg(args,unsigned long);
 void *p=va_arg(args,void *);
 unsigned c=va_arg(args,unsigned);
 va_end(args);return (p==expected?b:~b)+(unsigned long)(long)a*5+c*3UL;
}
#ifndef NATIVE_ORACLE
__attribute__((section("syscall"))) int native_varargs(struct native_varargs_context *ctx) {
 unsigned long *v=ctx->values;
 unsigned n=ctx->count;if(n>8)return 1;
 ctx->results[0]=native_va_sum(n,v[0],v[1],v[2],v[3],v[4],v[5],v[6],v[7],v[8],v[9]);
 ctx->results[1]=native_va_six(v[0],v[1],v[2],v[3],v[4],v[5],v[6],v[7],v[8]);
 ctx->results[2]=native_va_eight(v[0],v[1],v[2],v[3],v[4],v[5],v[6],v[7],v[8],v[9],v[0]);
 ctx->results[3]=native_va_unused(n,v[0],v[1],v[2]);
 ctx->results[4]=native_va_mixed(ctx,(int)v[0],v[1],ctx,(unsigned)v[2]);
 return 0;
}
char native_varargs_license[] __attribute__((section("license")))="GPL";
#endif

struct native_empty {};
__attribute__((noinline)) unsigned long native_empty_argument(struct native_empty e,unsigned long x) {return x*7+11;}
__attribute__((noinline)) struct native_empty native_empty_result(unsigned long *out,unsigned long x) {*out=x*7+11;return (struct native_empty){};}

__attribute__((noinline)) unsigned __int128 native_int128(unsigned __int128 a,unsigned __int128 b) {return a^(b<<7)^(b>>61);}

__attribute__((noinline)) unsigned long native_int128_stack(unsigned long a,unsigned long b,unsigned long c,
 unsigned long d,unsigned long e,unsigned long f,unsigned long g,unsigned __int128 v)
{return a+b+c+d+e+f+g+(unsigned long)v+(unsigned long)(v>>64);}
__attribute__((noinline)) unsigned long native_int128_rollback(unsigned long a,unsigned long b,unsigned long c,
 unsigned long d,unsigned long e,unsigned __int128 v,unsigned long z)
{return a+b+c+d+e+(unsigned long)v+(unsigned long)(v>>64)+z;}
