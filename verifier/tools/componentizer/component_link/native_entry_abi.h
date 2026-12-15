// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// Read-only planning for the existing L1 native-entry ABI. This examines the
// emitted BTF, not the source DI signature: memory-contract lowering can change
// a pointer's representation after the source register audit. The kernel still
// checks each actual loaded global before any entry can be published.
#include <bpf/btf.h>
#include "../../../../kernel/kernel/ebpfos/function_layout.h"
#include <cstdint>
#include <cstring>
#include <string>
#include "../../../../tools/componentizer/component_link/native_scalar_record_abi.h"
#include "../../../../tools/componentizer/component_link/native_register_prefix.h"
#include "native_context_requirements.h"
#include "native_argument_requirements.h"
#include "../../../../tools/componentizer/component_link/native_untrusted_address.h"

namespace ebpfos::component_link {
inline bool entryLayout(const btf *a, unsigned ai, const btf *b, unsigned bi,
                        unsigned depth = 0, bool nominal = false) {
  return cell_layout(a, ai, b, bi, depth, nominal);
}

inline const btf_type *entryUnqualified(const btf *types, unsigned id) {
  const auto *type = btf__type_by_id(types, id);
  while (type && (btf_is_typedef(type) || btf_is_mod(type)))
    type = btf__type_by_id(types, type->type);
  return type;
}
// A native object may supply a smaller fixed byte span only when its entire
// representation is scalar. Never erase pointer fields,qualifiers,address
// spaces or field contracts into generic writable memory.
inline bool entryScalarStorage(const btf *types,unsigned id,uint64_t &bytes,unsigned depth=0) {
 if(!id||depth>64)return false;
 auto *t=btf__type_by_id(types,id);if(!t)return false;
 for(unsigned i=1;auto *tag=btf__type_by_id(types,i);++i)
  if(btf_is_decl_tag(tag)&&tag->type==id)return false;
 if(btf_is_typedef(t))return entryScalarStorage(types,t->type,bytes,depth+1);
 if(btf_is_int(t)||btf_is_enum(t)||btf_is_enum64(t)){bytes=t->size;return bytes>0;}
 if(btf_is_array(t)){
  uint64_t element;auto *a=btf_array(t);
  if(!a->nelems||!entryScalarStorage(types,a->type,element,depth+1)||element>UINT32_MAX/a->nelems)return false;
  bytes=element*a->nelems;return true;
 }
 if(!btf_is_struct(t)&&!btf_is_union(t))return false;
 if(!t->size)return false;
 for(unsigned i=0;i<btf_vlen(t);++i){uint64_t member;
  if(!entryScalarStorage(types,btf_members(t)[i].type,member,depth+1))return false;}
 bytes=t->size;return true;
}
inline bool entryScalarSpan(const btf *native,unsigned object,const btf *compiled,unsigned view) {
 auto *a=btf__type_by_id(compiled,view);
 while(a&&btf_is_typedef(a))a=btf__type_by_id(compiled,a->type);
 if(!a||!btf_is_array(a)||!btf_array(a)->nelems)return false;
 auto *element=btf__type_by_id(compiled,btf_array(a)->type);
 while(element&&btf_is_typedef(element))element=btf__type_by_id(compiled,element->type);
 if(!element||!btf_is_int(element)||element->size!=1||btf_int_bits(element)!=8||
    btf_int_offset(element)||(btf_int_encoding(element)&BTF_INT_BOOL))return false;
 uint64_t available=0;return entryScalarStorage(native,object,available)&&btf_array(a)->nelems<=available;
}
inline bool entryRegisterType(const btf *native, unsigned a,
                              const btf *compiled, unsigned b, bool input) {
  if (!a || !b) return a == b;
  if (singleScalarRecordRegister(native,a,compiled,b)) return true;
  const auto *x = entryUnqualified(native, a), *y = entryUnqualified(compiled, b);
  if (!x || !y) return false;
  if (!input && (btf_is_struct(x) || btf_is_union(x)) &&
      (btf_is_struct(y) || btf_is_union(y))) {
    unsigned nativeBytes = 0, compiledBytes = 0;
    return integerRecordAlignment(native, a, nativeBytes, 0, 16) &&
        integerRecordAlignment(compiled, b, compiledBytes, 0, 16) &&
        entryLayout(native, a, compiled, b);
  }
  if (btf_is_ptr(x)) {
    // Global subprogram verification establishes scalar results only. Matching
    // pointer BTF cannot supply a return capability to an unchecked C caller.
    if (!input) return false;
    // A verified scalar input acquires no pointer capability from the address.
    if (input && btf_is_int(y) && y->size == sizeof(void *)) return true;
    return btf_is_ptr(y) && (entryLayout(native, x->type, compiled, y->type) ||
      (input && entryScalarSpan(native,x->type,compiled,y->type)));
  }
  auto numeric = [](const btf_type *t) {
    return btf_is_int(t) || btf_is_enum(t) || btf_is_enum64(t);
  };
  return numeric(x) && numeric(y) && x->size == y->size;
}
inline std::string entryTypeRefusal(const btf *native, unsigned ni,
                                    const btf *compiled, unsigned ci) {
  const auto *n = btf__type_by_id(native, ni), *c = btf__type_by_id(compiled, ci);
  if (!n || !c || !btf_is_func(n) || !btf_is_func(c) ||
      btf_vlen(c) != BTF_FUNC_GLOBAL ||
      std::strcmp(btf__name_by_offset(native, n->name_off),
                  btf__name_by_offset(compiled, c->name_off))) return "function";
  if(!entryContextRequirements(native,ni,compiled,ci))return "context_contract";
  const char *nativeTail=nullptr, *compiledTail=nullptr;
  unsigned count=cell_variadic_scalar_tail_info(native,n,&nativeTail);
  if(count==~0U || count!=cell_variadic_scalar_tail_info(compiled,c,&compiledTail) ||
     (count && std::strcmp(nativeTail,compiledTail)))return "variadic_tail_contract";
  n = btf__type_by_id(native, n->type);c = btf__type_by_id(compiled, c->type);
  if (!n || !c || !btf_is_func_proto(n) || !btf_is_func_proto(c)) return "arity";
  bool result2=nativeResult2Register(native,n->type,compiled,c->type,ci);
  if (!result2 && !entryRegisterType(native, n->type, compiled, c->type, false)) return "result";
  if(scalarRecordInputs(native,ni,compiled,ci,result2))return {};
  unsigned namedNative=0,namedCompiled=0;bool variadicNative=false,variadicCompiled=false;
  if(!cell_function_parameters(n,&namedNative,&variadicNative) ||
     !cell_function_parameters(c,&namedCompiled,&variadicCompiled) ||
     variadicNative!=variadicCompiled)return "arity";
  if(btf_vlen(n)!=btf_vlen(c) && !entryNativePrefix(native,n,c))return "arity";
  for (unsigned i = 0; i < namedCompiled; ++i) {
    unsigned a = btf_params(n)[i].type, b = btf_params(c)[i].type;
    if (!a || !b || (!entryRegisterType(native, a, compiled, b, true) &&
        !entryUntrustedAddressInput(native,a,compiled,b,ci,i)))
      return "argument_" + std::to_string(i);
  }
  return entryArgumentRefusal(native,ni,compiled,ci);
}
} // namespace ebpfos::component_link
