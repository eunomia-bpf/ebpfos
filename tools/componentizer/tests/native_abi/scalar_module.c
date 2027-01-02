// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/module.h>
#include "scalar_calls.h"
__bpf_kfunc_start_defs();
__bpf_kfunc word p_scalar7(word a,word b,word c,word d,word e,word f,word g)
{ return scalar7_value(a,b,c,d,e,f,g); }
__bpf_kfunc word p_scalar10(word a,word b,word c,word d,word e,word f,word g,word h,word i,word j)
{ return scalar10_value(a,b,c,d,e,f,g,h,i,j); }
static word alternate7(word a,word b,word c,word d,word e,word f,word g)
{ return scalar7_value(a,b,c,d,e,f,g)^SCALAR7_BIAS; }
static word alternate10(word a,word b,word c,word d,word e,word f,word g,word h,word i,word j)
{ return scalar10_value(a,b,c,d,e,f,g,h,i,j)^SCALAR10_BIAS; }
static const struct p_scalar_ops first={p_scalar7,p_scalar10};
static const struct p_scalar_ops second={alternate7,alternate10};
__bpf_kfunc const struct p_scalar_ops *p_scalar_operations(word choose)
{ return choose&1?&second:&first; }
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(p_scalar_ids)
BTF_ID_FLAGS(func,p_scalar7)
BTF_ID_FLAGS(func,p_scalar10)
BTF_ID_FLAGS(func,p_scalar_operations)
BTF_KFUNCS_END(p_scalar_ids)
static const struct btf_kfunc_id_set p_scalar_set={.owner=THIS_MODULE,.set=&p_scalar_ids};
static int __init scalar_init(void)
{ return register_btf_kfunc_id_set(BPF_PROG_TYPE_SYSCALL,&p_scalar_set); }
static void __exit scalar_exit(void) { }
module_init(scalar_init);
module_exit(scalar_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("P scalar stack argument calls");
