// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/module.h>
#include "count_calls.h"
__bpf_kfunc_start_defs();
__bpf_kfunc word p_count7(word a,word b,word c,word d,word e,const void *data COUNT7,word length)
{ word args[]={a,b,c,d,e};return count_value(5,args,data,length); }
static word fixed7(word a,word b,word c,word d,word e,const word *data,word length)
{ word args[]={a,b,c,d,e};return count_value(5,args,data,length); }
static word alternate7(word a,word b,word c,word d,word e,const word *data,word length)
{ word args[]={a,b,c,d,e};return count_value(5,args,data,length)^COUNT_BIAS; }
__bpf_kfunc word p_count8(word a,word b,word c,word d,word e,word f,const void *data COUNT8,word length)
{ word args[]={a,b,c,d,e,f};return count_value(6,args,data,length); }
static word fixed8(word a,word b,word c,word d,word e,word f,const word *data,word length)
{ word args[]={a,b,c,d,e,f};return count_value(6,args,data,length); }
static word alternate8(word a,word b,word c,word d,word e,word f,const word *data,word length)
{ word args[]={a,b,c,d,e,f};return count_value(6,args,data,length)^COUNT_BIAS; }
__bpf_kfunc word p_count12(word a,word b,word c,word d,word e,word f,word g,word h,word i,word j,const void *data COUNT12,word length)
{ word args[]={a,b,c,d,e,f,g,h,i,j};return count_value(10,args,data,length); }
static word fixed12(word a,word b,word c,word d,word e,word f,word g,word h,word i,word j,const word *data,word length)
{ word args[]={a,b,c,d,e,f,g,h,i,j};return count_value(10,args,data,length); }
static word alternate12(word a,word b,word c,word d,word e,word f,word g,word h,word i,word j,const word *data,word length)
{ word args[]={a,b,c,d,e,f,g,h,i,j};return count_value(10,args,data,length)^COUNT_BIAS; }
static const struct p_count_ops first={fixed7,fixed8,fixed12},second={alternate7,alternate8,alternate12};
__bpf_kfunc const struct p_count_ops *p_count_operations(word choose) { return choose&1?&second:&first; }
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(p_count_ids)
BTF_ID_FLAGS(func,p_count7)
BTF_ID_FLAGS(func,p_count8)
BTF_ID_FLAGS(func,p_count12)
BTF_ID_FLAGS(func,p_count_operations)
BTF_KFUNCS_END(p_count_ids)
static const struct btf_kfunc_id_set count_set={.owner=THIS_MODULE,.set=&p_count_ids};
static int __init count_init(void) { return register_btf_kfunc_id_set(BPF_PROG_TYPE_SYSCALL,&count_set); }
static void __exit count_exit(void) { }
module_init(count_init);
module_exit(count_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("P native stack byte-count contract fixture");
