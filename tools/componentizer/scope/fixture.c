// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Synthetic callback objects for the scope-C compiler control, never Linux
// replacement functions. scope-fields.def comes from the C++ compiler.
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/module.h>

struct object { long value; };
#ifdef SCOPE_NARROW_RETURN
struct operations { _Bool (*method)(struct object *,long); };
#else
typedef long (*callback)(struct object *,long);
struct operations { callback method; };
#endif
struct holder {struct operations *owner;};
static struct object actual,expected;
#ifdef SCOPE_NARROW_RETURN
// A valid C boolean defines AL, not the rest of RAX. Keep nonzero high bits
// so a wider compiled test can expose a native-return ABI mismatch.
static noinline _Bool parity(long value) {
 unsigned char low;
 asm volatile("testq $1,%1\n\tmovabsq $0x1234000012340000,%%rax\n\tsetnz %%al"
              : "=a"(low) : "r"(value) : "cc");
 return low;
}
static _Bool plus(struct object *o,long v) {o->value+=v;return parity(v);}
static _Bool minus(struct object *o,long v) {o->value-=v;return parity(v);}
#else
static long plus(struct object *o,long v) { o->value+=v;return o->value; }
static long minus(struct object *o,long v) { o->value-=v;return o->value; }
#endif
static struct operations owner={plus};
static struct holder holder={&owner};
__bpf_kfunc struct holder *scope_fixture_holder(void) {return &holder;}
__bpf_kfunc struct operations *scope_fixture_owner(unsigned int selector) {
 owner.method=selector ? plus:minus;return &owner;
}
__bpf_kfunc struct object *scope_fixture_object(void) {return &actual;}
__bpf_kfunc void scope_fixture_reset(void) {actual.value=7;expected.value=7;}
__bpf_kfunc long scope_fixture_reference(long value) {
#ifdef SCOPE_NARROW_RETURN
 return owner.method(&expected,value) ? expected.value+3:expected.value-5;
#else
 return owner.method(&expected,value);
#endif
}
__bpf_kfunc long scope_fixture_state(unsigned int reference) {return reference ? expected.value:actual.value;}
BTF_KFUNCS_START(scope_functions)
BTF_ID_FLAGS(func,scope_fixture_owner)
BTF_ID_FLAGS(func,scope_fixture_object)
BTF_ID_FLAGS(func,scope_fixture_reset)
BTF_ID_FLAGS(func,scope_fixture_reference)
BTF_ID_FLAGS(func,scope_fixture_state)
BTF_ID_FLAGS(func,scope_fixture_holder)
#ifndef SCOPE_FIELD_REGISTRY
#define SCOPE_FIELD_ENTRY(name,flags) BTF_ID_FLAGS(func,name,flags)
#include "scope-fields.def"
#undef SCOPE_FIELD_ENTRY
#endif
BTF_KFUNCS_END(scope_functions)
static const struct btf_kfunc_id_set scope_set={.owner=THIS_MODULE,.set=&scope_functions};
#ifdef SCOPE_FIELD_REGISTRY
int scope_field_register(void);
#endif
static int __init scope_init(void) {
#ifdef SCOPE_FIELD_REGISTRY
 // A module has one set per hook. Keep fixture getters in COMMON and the
 // actual field entries in the registry's SYSCALL/TRACING hooks.
 int error=register_btf_kfunc_id_set(BPF_PROG_TYPE_UNSPEC,&scope_set);
 return error ? error:scope_field_register();
#else
 return register_btf_kfunc_id_set(BPF_PROG_TYPE_SYSCALL,&scope_set);
#endif
}
static void __exit scope_exit(void) {}
module_init(scope_init);
module_exit(scope_exit);
MODULE_LICENSE("GPL");
