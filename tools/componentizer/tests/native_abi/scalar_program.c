// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/types.h>
#include <bpf/bpf_helpers.h>
#include "stack_types.h"
#include "scalar_calls.h"
extern word p_scalar7(word,word,word,word,word,word,word) __ksym;
extern word p_scalar10(word,word,word,word,word,word,word,word,word,word) __ksym;
extern const struct p_scalar_ops *p_scalar_operations(word) __ksym;
SEC("syscall") int native7(struct fixture_context *state)
{
 word x=state->input;state->result=p_scalar7(x,x+1,x+2,x+3,x+4,x+5,x+6);return 0;
}
SEC("syscall") int native10(struct fixture_context *state)
{
 word x=state->input;state->result=p_scalar10(x,x+1,x+2,x+3,x+4,x+5,x+6,x+7,x+8,x+9);return 0;
}
SEC("syscall") int native7zero(struct fixture_context *state)
{
 word x=state->input;state->result=p_scalar7(x,x+1,x+2,x+3,x+4,x+5,0);return 0;
}
SEC("syscall") int indirect7(struct fixture_context *state)
{
 word x=state->input;scalar7_fn fn=p_scalar_operations(x)->seven;
 if(!fn)return 1;
 state->result=fn(x,x+1,x+2,x+3,x+4,x+5,x+6);return 0;
}
SEC("syscall") int indirect10(struct fixture_context *state)
{
 word x=state->input;scalar10_fn fn=p_scalar_operations(x)->ten;
 if(!fn)return 1;
 state->result=fn(x,x+1,x+2,x+3,x+4,x+5,x+6,x+7,x+8,x+9);return 0;
}
SEC("syscall") int pointer7(struct fixture_context *state)
{
 word x=state->input;state->result=p_scalar7(x,x+1,x+2,x+3,x+4,x+5,(word)&state->input);return 0;
}
SEC("syscall") int indirect_pointer7(struct fixture_context *state)
{
 word x=state->input;scalar7_fn fn=p_scalar_operations(x)->seven;
 if(!fn)return 1;
 state->result=fn(x,x+1,x+2,x+3,x+4,x+5,(word)&state->input);return 0;
}
char _license[] SEC("license")="GPL";
