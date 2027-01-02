// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/module.h>
#include "pointer_calls.h"
__bpf_kfunc_start_defs();
__bpf_kfunc word p_pointer7(word a,word b,word c,word d,word e,word f,const word *p)
{ return pointer_value(a,b,c,d,e,f,p); }
static word alternate(word a,word b,word c,word d,word e,word f,const word *p)
{ return pointer_value(a,b,c,d,e,f,p)^POINTER_BIAS; }
__bpf_kfunc word p_pointer6(word a,word b,word c,word d,word e,const word *p)
{ return pointer_value6(a,b,c,d,e,p); }
static word alternate6(word a,word b,word c,word d,word e,const word *p)
{ return pointer_value6(a,b,c,d,e,p)^POINTER_BIAS; }
static const struct p_pointer_ops first={p_pointer7,p_pointer6},second={alternate,alternate6};
__bpf_kfunc const struct p_pointer_ops *p_pointer_operations(word choose) { return choose&1?&second:&first; }
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(p_pointer_ids)
BTF_ID_FLAGS(func,p_pointer7)
BTF_ID_FLAGS(func,p_pointer6)
BTF_ID_FLAGS(func,p_pointer_operations)
BTF_KFUNCS_END(p_pointer_ids)
static const struct btf_kfunc_id_set pointer_set={.owner=THIS_MODULE,.set=&p_pointer_ids};
static int __init pointer_init(void) { return register_btf_kfunc_id_set(BPF_PROG_TYPE_SYSCALL,&pointer_set); }
static void __exit pointer_exit(void) { }
module_init(pointer_init);
module_exit(pointer_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("P pointer stack argument fixture");
