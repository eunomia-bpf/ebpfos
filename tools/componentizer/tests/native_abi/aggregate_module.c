// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/module.h>
#include "aggregate_calls.h"
__bpf_kfunc_start_defs();
__bpf_kfunc word p_value_pair(struct abi_pair v,word x) { return value_pair(v,x); }
__bpf_kfunc word p_value_wide(struct abi_wide v,word x) { return value_wide(v,x); }
__bpf_kfunc word p_value_rollback(word a,word b,word c,word d,word e,struct abi_pair v,word z)
{ return value_rollback(a,b,c,d,e,v,z); }
__bpf_kfunc struct abi_wide p_value_sret(word x) { return value_sret(x); }
static word alternate_pair(struct abi_pair v,word x) { return value_pair(v,x)^VALUE_BIAS; }
static word alternate_wide(struct abi_wide v,word x) { return value_wide(v,x)^VALUE_BIAS; }
static word alternate_rollback(word a,word b,word c,word d,word e,struct abi_pair v,word z)
{ return value_rollback(a,b,c,d,e,v,z)^VALUE_BIAS; }
static struct abi_wide alternate_sret(word x)
{ struct abi_wide v=value_sret(x);v.a^=VALUE_BIAS;return v; }
static const struct p_value_ops first={p_value_pair,p_value_wide,p_value_rollback,p_value_sret};
static const struct p_value_ops second={alternate_pair,alternate_wide,alternate_rollback,alternate_sret};
__bpf_kfunc const struct p_value_ops *p_value_operations(word choose) { return choose&1?&second:&first; }
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(p_value_ids)
BTF_ID_FLAGS(func,p_value_pair)
BTF_ID_FLAGS(func,p_value_wide)
BTF_ID_FLAGS(func,p_value_rollback)
BTF_ID_FLAGS(func,p_value_sret)
BTF_ID_FLAGS(func,p_value_operations)
BTF_KFUNCS_END(p_value_ids)
static const struct btf_kfunc_id_set p_value_set={.owner=THIS_MODULE,.set=&p_value_ids};
static int __init value_init(void) { return register_btf_kfunc_id_set(BPF_PROG_TYPE_SYSCALL,&p_value_set); }
static void __exit value_exit(void) { }
module_init(value_init);
module_exit(value_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("P native value call ABI fixture");
