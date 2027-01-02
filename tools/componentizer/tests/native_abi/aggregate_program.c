// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/types.h>
#include <bpf/bpf_helpers.h>
#include "aggregate_calls.h"
extern word p_value_pair(struct abi_pair,word) __ksym;
extern word p_value_wide(struct abi_wide,word) __ksym;
extern word p_value_rollback(word,word,word,word,word,struct abi_pair,word) __ksym;
extern struct abi_wide p_value_sret(word) __ksym;
extern const struct p_value_ops *p_value_operations(word) __ksym;
SEC("syscall") int native_pair(struct fixture_context *s)
{ word x=s->input;struct abi_pair v={x,x+1};s->result=p_value_pair(v,x+2);return 0; }
SEC("syscall") int native_wide(struct fixture_context *s)
{ word x=s->input;struct abi_wide v={x,x+1,x+2};s->result=p_value_wide(v,x+3);return 0; }
SEC("syscall") int native_rollback(struct fixture_context *s)
{ word x=s->input;struct abi_pair v={x+5,x+6};s->result=p_value_rollback(x,x+1,x+2,x+3,x+4,v,x+7);return 0; }
SEC("syscall") int native_sret(struct fixture_context *s)
{ struct abi_wide v=p_value_sret(s->input);s->result=v.a*19+v.b*23+v.c*29;return 0; }
SEC("syscall") int indirect_pair(struct fixture_context *s)
{ word x=s->input;value_pair_fn f=p_value_operations(x)->pair;if(!f)return 1;struct abi_pair v={x,x+1};s->result=f(v,x+2);return 0; }
SEC("syscall") int indirect_wide(struct fixture_context *s)
{ word x=s->input;value_wide_fn f=p_value_operations(x)->wide;if(!f)return 1;struct abi_wide v={x,x+1,x+2};s->result=f(v,x+3);return 0; }
SEC("syscall") int indirect_rollback(struct fixture_context *s)
{ word x=s->input;value_rollback_fn f=p_value_operations(x)->rollback;if(!f)return 1;struct abi_pair v={x+5,x+6};s->result=f(x,x+1,x+2,x+3,x+4,v,x+7);return 0; }
SEC("syscall") int indirect_sret(struct fixture_context *s)
{ word x=s->input;value_sret_fn f=p_value_operations(x)->sret;if(!f)return 1;struct abi_wide v=f(x);s->result=v.a*19+v.b*23+v.c*29;return 0; }
SEC("syscall") int pointer_pair(struct fixture_context *s)
{ struct abi_pair v={(word)&s->input,s->input};s->result=p_value_pair(v,0);return 0; }
SEC("syscall") int indirect_pointer_wide(struct fixture_context *s)
{ value_wide_fn f=p_value_operations(s->input)->wide;if(!f)return 1;struct abi_wide v={s->input,(word)&s->input,1};s->result=f(v,0);return 0; }
char _license[] SEC("license")="GPL";
