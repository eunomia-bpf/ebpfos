// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/types.h>
#include <bpf/bpf_helpers.h>
#include "count_calls.h"
extern word p_count7(word a,word b,word c,word d,word e,const void *data COUNT7,word length) __ksym;
__attribute__((noinline)) word compiled_count7(word a,word b,word c,word d,word e,const void *data COUNT7,word length)
{ return p_count7(a,b,c,d,e,data,length); }
extern word p_count8(word a,word b,word c,word d,word e,word f,const void *data COUNT8,word length) __ksym;
__attribute__((noinline)) word compiled_count8(word a,word b,word c,word d,word e,word f,const void *data COUNT8,word length)
{ return p_count8(a,b,c,d,e,f,data,length); }
extern word p_count12(word a,word b,word c,word d,word e,word f,word g,word h,word i,word j,const void *data COUNT12,word length) __ksym;
__attribute__((noinline)) word compiled_count12(word a,word b,word c,word d,word e,word f,word g,word h,word i,word j,const void *data COUNT12,word length)
{ return p_count12(a,b,c,d,e,f,g,h,i,j,data,length); }
extern const struct p_count_ops *p_count_operations(word) __ksym;
SEC("syscall") int global_count7(struct fixture_context *s)
{ word x=s->input,data[]={x+21,x+22},length=8+((x&1)<<3);s->result=compiled_count7(x,x+1,x+2,x+3,x+4,data,length);return 0; }
SEC("syscall") int native_count7(struct fixture_context *s)
{ word x=s->input,data[]={x+21,x+22},length=8+((x&1)<<3);s->result=p_count7(x,x+1,x+2,x+3,x+4,data,length);return 0; }
SEC("syscall") int indirect_count7(struct fixture_context *s)
{ word x=s->input,data[]={x+21,x+22},length=8+((x&1)<<3);count7_fn fn=p_count_operations(x)->seven;if(!fn)return 1;s->result=fn(x,x+1,x+2,x+3,x+4,data,length);return 0; }
SEC("syscall") int global_count8(struct fixture_context *s)
{ word x=s->input,data[]={x+21,x+22},length=8+((x&1)<<3);s->result=compiled_count8(x,x+1,x+2,x+3,x+4,x+5,data,length);return 0; }
SEC("syscall") int native_count8(struct fixture_context *s)
{ word x=s->input,data[]={x+21,x+22},length=8+((x&1)<<3);s->result=p_count8(x,x+1,x+2,x+3,x+4,x+5,data,length);return 0; }
SEC("syscall") int indirect_count8(struct fixture_context *s)
{ word x=s->input,data[]={x+21,x+22},length=8+((x&1)<<3);count8_fn fn=p_count_operations(x)->eight;if(!fn)return 1;s->result=fn(x,x+1,x+2,x+3,x+4,x+5,data,length);return 0; }
SEC("syscall") int global_count12(struct fixture_context *s)
{ word x=s->input,data[]={x+21,x+22},length=8+((x&1)<<3);s->result=compiled_count12(x,x+1,x+2,x+3,x+4,x+5,x+6,x+7,x+8,x+9,data,length);return 0; }
SEC("syscall") int native_count12(struct fixture_context *s)
{ word x=s->input,data[]={x+21,x+22},length=8+((x&1)<<3);s->result=p_count12(x,x+1,x+2,x+3,x+4,x+5,x+6,x+7,x+8,x+9,data,length);return 0; }
SEC("syscall") int indirect_count12(struct fixture_context *s)
{ word x=s->input,data[]={x+21,x+22},length=8+((x&1)<<3);count12_fn fn=p_count_operations(x)->twelve;if(!fn)return 1;s->result=fn(x,x+1,x+2,x+3,x+4,x+5,x+6,x+7,x+8,x+9,data,length);return 0; }
SEC("syscall") int global_count8_null(struct fixture_context *s)
{ word x=s->input;s->result=compiled_count8(x,x+1,x+2,x+3,x+4,x+5,(void *)0,0);return 0; }
SEC("syscall") int native_count8_null(struct fixture_context *s)
{ word x=s->input;s->result=p_count8(x,x+1,x+2,x+3,x+4,x+5,(void *)0,0);return 0; }
SEC("syscall") int bad_global_count8(struct fixture_context *s)
{ word x=s->input;s->result=compiled_count8(x,x+1,x+2,x+3,x+4,x+5,(void *)x,8);return 0; }
SEC("syscall") int bad_native_count8(struct fixture_context *s)
{ word x=s->input,data[]={x+21,x+22};s->result=p_count8(x,x+1,x+2,x+3,x+4,x+5,data,(word)data);return 0; }
SEC("syscall") int bad_indirect_count12(struct fixture_context *s)
{ word x=s->input,data[]={x+21,x+22};count12_fn fn=p_count_operations(x)->twelve;if(!fn)return 1;s->result=fn(x,x+1,x+2,x+3,x+4,x+5,x+6,x+7,x+8,x+9,data,(word)data);return 0; }
char _license[] SEC("license")="GPL";
