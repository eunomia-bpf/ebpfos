// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#define SEC(name) __attribute__((section(name),used))
#define __uint(name,value) int (*name)[value]
#define __type(name,value) value *name
static void *(*const bpf_map_lookup_elem)(const void *,const void *)=reinterpret_cast<void *(*)(const void *,const void *)>(1);
#include "normalize.h"
using digit_division::Word;
struct Values {Word high,low,divisor,quotient,remainder,status;};
struct ValueMap {__uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);__type(key,unsigned);__type(value,Values);};
extern "C" {ValueMap values SEC(".maps");}
extern "C" SEC("syscall") int arithmetic(void *context) {
 unsigned key=0;auto *v=static_cast<Values *>(bpf_map_lookup_elem(&values,&key));if(!v)return 0;
 Word high=v->high,low=v->low,d=v->divisor;
 if(!d || high>=d){v->status=1;return 0;}
 auto result=narrow_normalization::divide(high,low,d);v->quotient=result.quotient;v->remainder=result.remainder;v->status=0;return 0;
}
extern "C" {char prototype_license[] SEC("license")="GPL";}
