// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/types.h>
#include <bpf/bpf_helpers.h>
#include "pointer_calls.h"
extern word p_pointer6(word,word,word,word,word,const word *) __ksym;
extern word p_pointer7(word,word,word,word,word,word,const word *) __ksym;
extern const struct p_pointer_ops *p_pointer_operations(word) __ksym;
__attribute__((noinline)) word compiled_pointer7(word a,word b,word c,word d,word e,word f,const word *p)
{ return pointer_value(a,b,c,d,e,f,p); }
SEC("syscall") int global_pointer(struct fixture_context *s)
{ word x=s->input,value=x+6;s->result=compiled_pointer7(x,x+1,x+2,x+3,x+4,x+5,&value);return 0; }
SEC("syscall") int native_pointer(struct fixture_context *s)
{ word x=s->input,value=x+6;s->result=p_pointer7(x,x+1,x+2,x+3,x+4,x+5,&value);return 0; }
SEC("syscall") int indirect_pointer(struct fixture_context *s)
{ word x=s->input,value=x+6;pointer7_fn f=p_pointer_operations(x)->run;if(!f)return 1;s->result=f(x,x+1,x+2,x+3,x+4,x+5,&value);return 0; }
SEC("syscall") int bad_global_pointer(struct fixture_context *s)
{ word x=s->input;s->result=compiled_pointer7(x,x+1,x+2,x+3,x+4,x+5,(const word *)x);return 0; }
SEC("syscall") int bad_native_pointer(struct fixture_context *s)
{ word x=s->input;s->result=p_pointer7(x,x+1,x+2,x+3,x+4,x+5,(const word *)x);return 0; }
SEC("syscall") int bad_indirect_pointer(struct fixture_context *s)
{ word x=s->input;pointer7_fn f=p_pointer_operations(x)->run;if(!f)return 1;s->result=f(x,x+1,x+2,x+3,x+4,x+5,(const word *)x);return 0; }
__attribute__((noinline)) word compiled_pointer6(word a,word b,word c,word d,word e,const word *p)
{ return pointer_value6(a,b,c,d,e,p); }
SEC("syscall") int global_pointer6(struct fixture_context *s)
{ word x=s->input,value=x+5;s->result=compiled_pointer6(x,x+1,x+2,x+3,x+4,&value);return 0; }
SEC("syscall") int native_pointer6(struct fixture_context *s)
{ word x=s->input,value=x+5;s->result=p_pointer6(x,x+1,x+2,x+3,x+4,&value);return 0; }
SEC("syscall") int indirect_pointer6(struct fixture_context *s)
{ word x=s->input,value=x+5;pointer6_fn f=p_pointer_operations(x)->six;if(!f)return 1;s->result=f(x,x+1,x+2,x+3,x+4,&value);return 0; }
char _license[] SEC("license")="GPL";
