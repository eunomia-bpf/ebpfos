// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include "native_call_clobber_fixture.h"

__attribute__((noinline)) unsigned long call_leaf(unsigned long a,unsigned long b,
 unsigned long c,unsigned long d,unsigned long e,unsigned long f) {
 return a+3*b+5*c+7*d+11*e+13*f;
}
__attribute__((noinline)) unsigned long call_middle(unsigned long a,unsigned long alternate) {
 unsigned long result=call_leaf(a,a+1,a+2,a+3,a+4,alternate);
 if(alternate)*(volatile unsigned long *)alternate=0;
 return result-13*alternate;
}
__attribute__((noinline)) unsigned long call_carry64(unsigned long a,unsigned long b,
 unsigned long c,unsigned long d,unsigned long e,unsigned long f) {
 unsigned long result=call_middle(a+b,0);
 return (result+f)^(b+c+d+e);
}
__attribute__((noinline)) unsigned long call_carry32(unsigned long a,unsigned long b,
 unsigned long c,unsigned long d,unsigned long e,unsigned f) {
 unsigned long result=call_middle(a+b,0);
 return (result+f)^(b+c+d+e);
}
__attribute__((noinline)) unsigned long call_carry_pointer(unsigned long a,unsigned long b,
 unsigned long c,unsigned long d,void *alternate,void *value) {
 unsigned long result=call_middle(a+b+c+d,(unsigned long)alternate);
 return result+*(unsigned long *)value;
}
__attribute__((noinline)) unsigned long call_carry_stack(unsigned long a,unsigned long b,
 unsigned long c,unsigned long d,unsigned long e,unsigned long f,unsigned long g) {
 unsigned long result=call_middle(a+b,0);
 return (result+f)^(b+c+d+e+g);
}
#ifndef NATIVE_ORACLE
__attribute__((section("syscall"))) int native_call_clobber(struct native_call_clobber_context *ctx) {
 unsigned long *v=ctx->values;
 ctx->results[0]=call_carry64(v[0],v[1],v[2],v[3],v[4],v[5]);
 ctx->results[1]=call_carry32(v[0],v[1],v[2],v[3],v[4],(unsigned)v[5]);
 ctx->results[2]=call_carry_pointer(v[0],v[1],v[2],v[3],&v[7],&v[6]);
 ctx->results[3]=call_carry_stack(v[0],v[1],v[2],v[3],v[4],v[5],v[6]);
 return 0;
}
char native_call_clobber_license[] __attribute__((section("license")))="GPL";
#endif
