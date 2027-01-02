// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Ordinary kfunc registration for compiler-generated native field entries.
// scope-fields.def lists entries, never possible callback targets.
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/module.h>

BTF_KFUNCS_START(scope_field_ids)
#define SCOPE_FIELD_ENTRY(name,flags) BTF_ID_FLAGS(func,name,flags)
#include "scope-fields.def"
#undef SCOPE_FIELD_ENTRY
BTF_KFUNCS_END(scope_field_ids)

// Keep the existing native boundary's caller context. The ordinary kfunc
// argument, reference and sleepability checks remain in force.
static int scope_field_filter(const struct bpf_prog *prog,u32 id)
{
 // This module's hook contains only these entries. Module ID sets contain
 // build-time relative IDs; the filter receives relocated kernel IDs.
 if(!prog || !prog->aux || !prog->aux->ebpfos_component)return 1;
 if(prog->type==BPF_PROG_TYPE_SYSCALL)return 0;
 return prog->type!=BPF_PROG_TYPE_TRACING || prog->sleepable ||
        prog->expected_attach_type!=BPF_TRACE_REPLACE;
}
static const struct btf_kfunc_id_set scope_field_set={
 .owner=THIS_MODULE,.set=&scope_field_ids,.filter=scope_field_filter,
};
int scope_field_register(void);
int scope_field_register(void)
{
 int error=register_btf_kfunc_id_set(BPF_PROG_TYPE_SYSCALL,&scope_field_set);
 return error ? error:register_btf_kfunc_id_set(BPF_PROG_TYPE_TRACING,&scope_field_set);
}
#ifndef SCOPE_FIELDS_EMBEDDED
static void __exit scope_field_exit(void) {}
module_init(scope_field_register);
module_exit(scope_field_exit);
MODULE_LICENSE("GPL");
#endif
