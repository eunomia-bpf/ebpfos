/* SPDX-License-Identifier: GPL-2.0-only */
#include <bpf/native_types.h>
#include <assert.h>
#include "../../kernel/kernel/ebpfos/function_layout.h"

static int prototype(struct btf *btf, int result, int arg, int count)
{
 int id = btf__add_func_proto(btf, result);
 assert(id > 0);
 for (int i = 0; i < count; i++) assert(!btf__add_func_param(btf, "arg", arg));
 return id;
}

int main(void)
{
 struct btf *btf = btf__new_empty();assert(btf);
 int integer = btf__add_int(btf, "int", 4, BTF_INT_SIGNED);
 int word = btf__add_int(btf, "long", 8, BTF_INT_SIGNED);
 int unsigned_word = btf__add_int(btf, "unsigned long", 8, 0);
 int opaque = btf__add_ptr(btf, 0);
 int meta = btf__add_struct(btf, "btf_struct_meta", 8);
 int pointer = btf__add_ptr(btf, meta);
 /* Original C carries metadata; public BPF omits it, while the retained
  * C prototype may express that same register as an opaque pointer.
  */
 int source = prototype(btf, opaque, pointer, 2);
 int retained = prototype(btf, opaque, opaque, 2);
 int public = prototype(btf, opaque, opaque, 1);
 assert(btf_native_scalar_proto_match(btf, source, btf, retained));
 assert(!btf_native_scalar_proto_match(btf, source, btf, public));
 int narrow = prototype(btf, integer, integer, 2);
 int wide = prototype(btf, word, word, 2);
 int unsigned_wide = prototype(btf, unsigned_word, unsigned_word, 2);
 assert(!btf_native_scalar_proto_match(btf, narrow, btf, wide));
 assert(!btf_native_scalar_proto_match(btf, wide, btf, unsigned_wide));
 assert(!btf_native_scalar_proto_match(btf, narrow, btf, source));
 int aggregate = prototype(btf, meta, meta, 2);
 assert(!btf_native_scalar_proto_match(btf, aggregate, btf, aggregate));
 int wrapped = btf__add_struct(btf, "pte_t", 8);
 assert(!btf__add_field(btf, "pte", unsigned_word, 0, 0));
 int wrapper_proto = prototype(btf, wrapped, wrapped, 2);
 assert(btf_native_scalar_proto_match(btf, unsigned_wide, btf, wrapper_proto));
 assert(btf_native_scalar_proto_match(btf, wrapper_proto, btf, unsigned_wide));
 int address_result = prototype(btf, unsigned_word, opaque, 2);
 assert(btf_native_scalar_proto_match(btf, address_result, btf, retained));
 assert(!btf_native_scalar_proto_match(btf, narrow, btf, address_result));
 int padded = btf__add_struct(btf, "padded", 8);
 assert(!btf__add_field(btf, "value", integer, 0, 0));
 assert(!btf_native_scalar_proto_match(btf, unsigned_wide, btf,
                                      prototype(btf, padded, padded, 2)));
 int variadic = prototype(btf, integer, 0, 1);
 assert(!btf_native_scalar_proto_match(btf, variadic, btf, variadic));
 unsigned fixed;bool tail;
 assert(!cell_function_parameters(btf__type_by_id(btf,variadic),&fixed,&tail));
 int void_result = prototype(btf, 0, integer, 1);
 assert(btf_native_scalar_proto_match(btf, void_result, btf, void_result));
 assert(!btf_native_scalar_proto_match(btf, void_result, btf, public));
 /* The Native function owns an ignored-tail guarantee. A prototype, a
  * parameter-scoped tag, or a caller's tag cannot supply it for that body.
  */
 int vp = prototype(btf, word, word, 1);
 assert(!btf__add_func_param(btf, "", 0));
 int provider = btf__add_func(btf, "provider", BTF_FUNC_GLOBAL, vp);
 int replacement = btf__add_func(btf, "replacement", BTF_FUNC_GLOBAL, vp);
 const struct btf_type *pf = btf__type_by_id(btf, provider);
 assert(!cell_variadic_tail_unused(btf, pf));
 assert(btf__add_decl_tag(btf, "native:variadic_tail_unused", replacement, -1)>0);
 /* Adding records can relocate libbpf's type storage. */
 pf=btf__type_by_id(btf, provider);
 assert(!cell_variadic_tail_unused(btf, pf));
 assert(!cell_variadic_tail_unused(btf, btf__type_by_id(btf, vp)));
 assert(btf__add_decl_tag(btf, "native:variadic_tail_unused", provider, 0)>0);
 assert(!cell_variadic_tail_unused(btf, btf__type_by_id(btf, provider)));
 assert(btf__add_decl_tag(btf, "native:variadic_tail_unused", provider, -1)>0);
 pf=btf__type_by_id(btf, provider);
 assert(cell_variadic_tail_unused(btf, pf));
 assert(cell_variadic_tail_compatible(btf, pf, btf, btf__type_by_id(btf, replacement)));
 int unproved = btf__add_func(btf, "unproved", BTF_FUNC_GLOBAL, vp);
 assert(!cell_variadic_tail_compatible(btf, btf__type_by_id(btf, provider),
                                     btf, btf__type_by_id(btf, unproved)));
 assert(!cell_variadic_scalar_tail_tag("unrelated"));
 assert(cell_variadic_scalar_tail_tag("native:variadic_scalar_tail:u64,u32,s64")==3);
 assert(cell_variadic_scalar_tail_tag("native:variadic_scalar_tail:")==~0U);
 assert(cell_variadic_scalar_tail_tag("native:variadic_scalar_tail:32")==~0U);
 assert(cell_variadic_scalar_tail_tag("native:variadic_scalar_tail:u64,")==~0U);
 assert(cell_variadic_scalar_tail_tag("native:variadic_scalar_tail:u16")==~0U);
 assert(cell_variadic_scalar_tail_tag("native:variadic_scalar_tail:u64x")==~0U);
 int required = btf__add_func(btf, "required", BTF_FUNC_GLOBAL, vp);
 assert(btf__add_decl_tag(btf,"native:variadic_scalar_tail:u64,u32,s64",vp,-1)>0);
 assert(!cell_variadic_scalar_tail(btf,btf__type_by_id(btf,required)));
 assert(!cell_variadic_scalar_tail(btf,btf__type_by_id(btf,vp)));
 assert(btf__add_decl_tag(btf,"native:variadic_scalar_tail:u64,u32,s64",required,-1)>0);
 assert(cell_variadic_scalar_tail(btf,btf__type_by_id(btf,required))==3);
 assert(btf__add_decl_tag(btf,"native:variadic_scalar_tail:u64,u32,s64",required,-1)>0);
 assert(cell_variadic_scalar_tail(btf,btf__type_by_id(btf,required))==~0U);
 int supplied_tail=btf__add_func(btf,"supplied_tail",BTF_FUNC_GLOBAL,vp);
 assert(btf__add_decl_tag(btf,"native:variadic_scalar_tail:u64,u32,s64",supplied_tail,-1)>0);
 int short_tail=btf__add_func(btf,"short_tail",BTF_FUNC_GLOBAL,vp);
 assert(btf__add_decl_tag(btf,"native:variadic_scalar_tail:u64,u32",short_tail,-1)>0);
 assert(cell_variadic_tail_compatible(btf,btf__type_by_id(btf,supplied_tail),btf,btf__type_by_id(btf,short_tail)));
 assert(!cell_variadic_tail_compatible(btf,btf__type_by_id(btf,short_tail),btf,btf__type_by_id(btf,supplied_tail)));
 assert(!cell_variadic_tail_compatible(btf,btf__type_by_id(btf,unproved),btf,btf__type_by_id(btf,short_tail)));
 int different_tail=btf__add_func(btf,"different_tail",BTF_FUNC_GLOBAL,vp);
 assert(btf__add_decl_tag(btf,"native:variadic_scalar_tail:u32,u32",different_tail,-1)>0);
 assert(!cell_variadic_tail_compatible(btf,btf__type_by_id(btf,supplied_tail),btf,btf__type_by_id(btf,different_tail)));
 int wrong_scope=btf__add_func(btf,"wrong_scope",BTF_FUNC_GLOBAL,vp);
 assert(btf__add_decl_tag(btf,"native:variadic_scalar_tail:s32",wrong_scope,0)>0);
 assert(cell_variadic_scalar_tail(btf,btf__type_by_id(btf,wrong_scope))==~0U);
 int fixed_tail=btf__add_func(btf,"fixed_tail",BTF_FUNC_GLOBAL,wide);
 assert(btf__add_decl_tag(btf,"native:variadic_scalar_tail:s32",fixed_tail,-1)>0);
 assert(cell_variadic_scalar_tail(btf,btf__type_by_id(btf,fixed_tail))==~0U);
 int conflict=btf__add_func(btf,"conflict",BTF_FUNC_GLOBAL,vp);
 assert(btf__add_decl_tag(btf,"native:variadic_scalar_tail:s32",conflict,-1)>0);
 assert(btf__add_decl_tag(btf,"native:variadic_tail_unused",conflict,-1)>0);
 assert(cell_variadic_scalar_tail(btf,btf__type_by_id(btf,conflict))==~0U);
 btf__free(btf);
 return 0;
}
