// SPDX-License-Identifier: GPL-2.0-only
#include <linux/types.h>
#include <bpf/bpf_helpers.h>
#include "stack_types.h"
__attribute__((noinline)) word compiled7(word a,word b,word c,word d,word e,word f,word g)
{ return a*3+b*5+c*7+d*11+e*13+f*17+g*19; }
__attribute__((noinline)) word compiled10(word a,word b,word c,word d,word e,
                                       word f,word g,word h,word i,word j)
{ return a*3+b*5+c*7+d*11+e*13+f*17+g*19+h*23+i*29+j*31; }
__attribute__((noinline)) word compiled_byval(struct abi_wide value,word input)
{ return value.a*3+value.b*5+value.c*7+input*11; }
__attribute__((noinline)) word compiled_rollback(word a,word b,word c,word d,word e,
                                               struct abi_pair value,word z)
{ return a*3+b*5+c*7+d*11+e*13+value.lo*17+value.hi*19+z*23; }
__attribute__((noinline)) struct abi_wide compiled_sret(word input)
{
 struct abi_wide value={input*3+7,input*5+11,input*13+17};
 return value;
}
__attribute__((noinline)) word compiled_pairarg(struct abi_pair value,word input)
{ return value.lo*3+value.hi*5+input*7; }
__attribute__((noinline)) struct abi_packed compiled_packed(word input)
{
 struct abi_packed value={(unsigned char)input,input*7+11};
 return value;
}
#ifdef P_STACK_LINK
#define P_STACK_SECTION "socket"
#else
#define P_STACK_SECTION "syscall"
#endif
static __always_inline word fixture_input(struct fixture_context *state)
{
#ifdef P_STACK_LINK
 return 0;
#else
 return state->input;
#endif
}
static __always_inline int fixture_result(struct fixture_context *state,word value)
{
#ifdef P_STACK_LINK
 return value;
#else
 state->result=value;
 return 0;
#endif
}
SEC(P_STACK_SECTION) int scalar7(void *ctx)
{
 struct fixture_context *state=ctx;
 word x=fixture_input(state);
 return fixture_result(state,compiled7(x,x+1,x+2,x+3,x+4,x+5,x+6));
}
SEC(P_STACK_SECTION) int scalar10(void *ctx)
{
 struct fixture_context *state=ctx;
 word x=fixture_input(state);
 return fixture_result(state,compiled10(x,x+1,x+2,x+3,x+4,x+5,x+6,x+7,x+8,x+9));
}
SEC(P_STACK_SECTION) int byval24(void *ctx)
{
 struct fixture_context *state=ctx;
 word x=fixture_input(state);
 struct abi_wide value={x,x+1,x+2};
 return fixture_result(state,compiled_byval(value,x+3));
}
SEC(P_STACK_SECTION) int byval_rollback(void *ctx)
{
 struct fixture_context *state=ctx;
 word x=fixture_input(state);
 struct abi_pair value={x+5,x+6};
 return fixture_result(state,compiled_rollback(x,x+1,x+2,x+3,x+4,value,x+7));
}
SEC(P_STACK_SECTION) int result24(void *ctx)
{
 struct fixture_context *state=ctx;
 struct abi_wide value=compiled_sret(fixture_input(state));
 return fixture_result(state,value.a*19+value.b*23+value.c*29);
}
SEC(P_STACK_SECTION) int pairarg16(void *ctx)
{
 struct fixture_context *state=ctx;word x=fixture_input(state);
 struct abi_pair value={x,x+1};
 return fixture_result(state,compiled_pairarg(value,x+2));
}
SEC(P_STACK_SECTION) int result9(void *ctx)
{
 struct fixture_context *state=ctx;
 struct abi_packed value=compiled_packed(fixture_input(state));
 return fixture_result(state,value.tag*19+value.value*23);
}
char _license[] SEC("license")="GPL";
