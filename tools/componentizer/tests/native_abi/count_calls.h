/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef P_COUNT_CALLS_H
#define P_COUNT_CALLS_H
#include "stack_types.h"
#define COUNT7 __attribute__((btf_decl_tag("arg:sz:6"),btf_decl_tag("arg:readonly"),btf_decl_tag("arg:nullable")))
#define COUNT8 __attribute__((btf_decl_tag("arg:sz:7"),btf_decl_tag("arg:readonly"),btf_decl_tag("arg:nullable")))
#define COUNT12 __attribute__((btf_decl_tag("arg:sz:11"),btf_decl_tag("arg:readonly"),btf_decl_tag("arg:nullable")))
typedef word (*count7_fn)(word,word,word,word,word,const word *,word);
typedef word (*count8_fn)(word,word,word,word,word,word,const word *,word);
typedef word (*count12_fn)(word,word,word,word,word,word,word,word,word,word,const word *,word);
struct p_count_ops { count7_fn seven; count8_fn eight; count12_fn twelve; };
#define COUNT_BIAS 0x376fa9815c20be4dUL
static inline word count_value(unsigned count,const word *args,const void *data,word length)
{
 const word weights[]={3,5,7,11,13,17,19,23,29,31};word value=0,total=length*41;
 if(length>=sizeof(value))__builtin_memcpy(&value,data,sizeof(value));
 for(unsigned i=0;i<count;i++)total+=args[i]*weights[i];
 return total+value*37;
}
#endif
