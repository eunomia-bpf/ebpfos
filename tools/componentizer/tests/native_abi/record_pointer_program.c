// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/types.h>
#include <bpf/bpf_helpers.h>
#include "record_pointer.h"
extern word p_record_pair(struct pointer_pair v,word x) __ksym;
__attribute__((noinline)) word compiled_record_pair(struct pointer_pair v,word x) { return record_pair_value(v,x); }
__attribute__((noinline)) word compiled_record_entry_pair(struct pointer_entry_pair v,word x)
{ return *v.data*3+v.tag*5+x*7; }
__attribute__((noinline)) word compiled_record_write(struct pointer_pair v,word x)
{ *(volatile word *)v.data=x;return v.tag; }
extern word p_record_wide(struct pointer_wide v,word x) __ksym;
__attribute__((noinline)) word compiled_record_wide(struct pointer_wide v,word x) { return record_wide_value(v,x); }
extern word p_record_rollback(word a,word b,word c,word d,word e,struct pointer_pair v,word z) __ksym;
__attribute__((noinline)) word compiled_record_rollback(word a,word b,word c,word d,word e,struct pointer_pair v,word z) { return record_rollback_value(a,b,c,d,e,v,z); }
extern const struct record_pointer_ops *p_record_operations(word) __ksym;
SEC("syscall") int global_pair(struct fixture_context *s)
{ word x=s->input,data=x+21;struct pointer_pair v={&data,x+1};s->result=compiled_record_pair(v,x+2);return 0; }
SEC("syscall") int native_pair(struct fixture_context *s)
{ word x=s->input,data=x+21;struct pointer_pair v={&data,x+1};s->result=p_record_pair(v,x+2);return 0; }
SEC("syscall") int indirect_pair(struct fixture_context *s)
{ word x=s->input,data=x+21;struct pointer_pair v={&data,x+1};record_pair_fn fn=p_record_operations(x)->pair;if(!fn)return 1;s->result=fn(v,x+2);return 0; }
SEC("syscall") int global_wide(struct fixture_context *s)
{ word x=s->input,data=x+21;struct pointer_wide v={x+1,&data,x+2};s->result=compiled_record_wide(v,x+2);return 0; }
SEC("syscall") int native_wide(struct fixture_context *s)
{ word x=s->input,data=x+21;struct pointer_wide v={x+1,&data,x+2};s->result=p_record_wide(v,x+2);return 0; }
SEC("syscall") int indirect_wide(struct fixture_context *s)
{ word x=s->input,data=x+21;struct pointer_wide v={x+1,&data,x+2};record_wide_fn fn=p_record_operations(x)->wide;if(!fn)return 1;s->result=fn(v,x+2);return 0; }
SEC("syscall") int global_rollback(struct fixture_context *s)
{ word x=s->input,data=x+21;struct pointer_pair v={&data,x+1};s->result=compiled_record_rollback(x,x+1,x+2,x+3,x+4,v,x+2);return 0; }
SEC("syscall") int native_rollback(struct fixture_context *s)
{ word x=s->input,data=x+21;struct pointer_pair v={&data,x+1};s->result=p_record_rollback(x,x+1,x+2,x+3,x+4,v,x+2);return 0; }
SEC("syscall") int indirect_rollback(struct fixture_context *s)
{ word x=s->input,data=x+21;struct pointer_pair v={&data,x+1};record_rollback_fn fn=p_record_operations(x)->rollback;if(!fn)return 1;s->result=fn(x,x+1,x+2,x+3,x+4,v,x+2);return 0; }
SEC("syscall") int bad_global_pair(struct fixture_context *s)
{ word x=s->input;struct pointer_pair v={(void *)x,x+1};s->result=compiled_record_pair(v,x+2);return 0; }
SEC("syscall") int bad_native_wide(struct fixture_context *s)
{ word x=s->input;struct pointer_wide v={x+1,(void *)x,x+2};s->result=p_record_wide(v,x+2);return 0; }
SEC("syscall") int bad_indirect_pair(struct fixture_context *s)
{ word x=s->input,data=x+21;struct pointer_pair v={&data,(word)&data};record_pair_fn fn=p_record_operations(x)->pair;if(!fn)return 1;s->result=fn(v,x+2);return 0; }
SEC("socket") int record_entry(void *context)
{ word data=11;return compiled_record_pair((struct pointer_pair){&data,13},17)!=217; }
SEC("socket") int record_entry_typed(void *context)
{ word data=11;return compiled_record_entry_pair((struct pointer_entry_pair){&data,13},17)!=217; }
SEC("syscall") int null_global_pair(struct fixture_context *s)
{ s->result=compiled_record_pair((struct pointer_pair){0,13},17);return 0; }
SEC("syscall") int null_native_wide(struct fixture_context *s)
{ s->result=p_record_wide((struct pointer_wide){13,0,17},19);return 0; }
SEC("syscall") int null_indirect_pair(struct fixture_context *s)
{ record_pair_fn fn=p_record_operations(s->input)->pair;if(!fn)return 1;s->result=fn((struct pointer_pair){0,13},17);return 0; }
SEC("syscall") int bad_write_pair(struct fixture_context *s)
{ word data=s->input;s->result=compiled_record_write((struct pointer_pair){&data,13},17);return 0; }
char _license[] SEC("license")="GPL";
