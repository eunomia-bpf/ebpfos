// SPDX-License-Identifier: GPL-2.0-only
// Synthetic callback objects for the scope-C compiler control, never Linux
// replacement functions. SCOPE_ENTRY is the compiler-generated entry symbol.
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/module.h>

struct object { long value; };
typedef long (*callback)(struct object *,long);
struct operations { callback method; };
static struct object actual,expected;
static long plus(struct object *o,long v) { o->value+=v;return o->value; }
static long minus(struct object *o,long v) { o->value-=v;return o->value; }
static struct operations owner={plus};
__bpf_kfunc struct operations *scope_fixture_owner(unsigned int selector) {
 owner.method=selector ? plus:minus;return &owner;
}
__bpf_kfunc struct object *scope_fixture_object(void) {return &actual;}
__bpf_kfunc void scope_fixture_reset(void) {actual.value=7;expected.value=7;}
__bpf_kfunc long scope_fixture_reference(long value) {return owner.method(&expected,value);}
__bpf_kfunc long scope_fixture_state(unsigned int reference) {return reference ? expected.value:actual.value;}
BTF_KFUNCS_START(scope_functions)
BTF_ID_FLAGS(func,scope_fixture_owner)
BTF_ID_FLAGS(func,scope_fixture_object)
BTF_ID_FLAGS(func,scope_fixture_reset)
BTF_ID_FLAGS(func,scope_fixture_reference)
BTF_ID_FLAGS(func,scope_fixture_state)
BTF_ID_FLAGS(func,SCOPE_ENTRY)
BTF_KFUNCS_END(scope_functions)
static const struct btf_kfunc_id_set scope_set={.owner=THIS_MODULE,.set=&scope_functions};
static int __init scope_init(void) {return register_btf_kfunc_id_set(BPF_PROG_TYPE_SYSCALL,&scope_set);}
static void __exit scope_exit(void) {}
module_init(scope_init);
module_exit(scope_exit);
MODULE_LICENSE("GPL");
