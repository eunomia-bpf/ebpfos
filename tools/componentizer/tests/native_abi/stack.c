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
SEC("syscall") int scalar7(void *ctx)
{
 struct fixture_context *state=ctx;
 word x=state->input;
 state->result=compiled7(x,x+1,x+2,x+3,x+4,x+5,x+6);
 return 0;
}
SEC("syscall") int scalar10(void *ctx)
{
 struct fixture_context *state=ctx;
 word x=state->input;
 state->result=compiled10(x,x+1,x+2,x+3,x+4,x+5,x+6,x+7,x+8,x+9);
 return 0;
}
SEC("syscall") int byval24(void *ctx)
{
 struct fixture_context *state=ctx;
 word x=state->input;
 struct abi_wide value={x,x+1,x+2};
 state->result=compiled_byval(value,x+3);
 return 0;
}
SEC("syscall") int byval_rollback(void *ctx)
{
 struct fixture_context *state=ctx;
 word x=state->input;
 struct abi_pair value={x+5,x+6};
 state->result=compiled_rollback(x,x+1,x+2,x+3,x+4,value,x+7);
 return 0;
}
SEC("syscall") int result24(void *ctx)
{
 struct fixture_context *state=ctx;
 struct abi_wide value=compiled_sret(state->input);
 state->result=value.a*19+value.b*23+value.c*29;
 return 0;
}
char _license[] SEC("license")="GPL";
