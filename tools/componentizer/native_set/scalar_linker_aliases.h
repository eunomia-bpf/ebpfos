// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "static_data_identity.h"
#include "global_storage_views.h"
#include "read_globals.h"
#include "../btf/btf_object_layout.h"

namespace ebpfos::native_set {
// A source-less linker declaration can still read the exact bits of a
// uniquely allocated native integer. This imports no pointer or write role.
inline bool scalarLinkerAliasReads(llvm::GlobalVariable &global) {
  using namespace llvm;
  auto *integer=dyn_cast<IntegerType>(global.getValueType());
  SmallVector<GlobalScalarRead,4> reads;
  return integer && globalScalarReadUses(global,reads) && all_of(reads,[&](auto read) {
    return !read.offset && read.bits==integer->getBitWidth() && !read.pointerPresence;
  });
}
// An integer alias observes the backing object's exact bits. C typedef names
// and top-level access qualifiers need not be identical declarations; retain
// every original load/store, including volatile and atomic operations. Pointer
// cells, type tags, record layouts and partial scalar views do not participate.
inline bool scalarLinkerAliasLayout(ImageTypes &types,unsigned id,llvm::DIType *source) {
  using namespace llvm;
  SmallPtrSet<DIType *,8> seen;
  while(auto *derived=dyn_cast_or_null<DIDerivedType>(source)) {
    if(!seen.insert(source).second || !derived->getAnnotations().empty() ||
        derived->getDWARFAddressSpace())return false;
    auto tag=derived->getTag();
    if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
        tag!=dwarf::DW_TAG_volatile_type)return false;
    source=derived->getBaseType();
  }
  std::set<unsigned> native;
  while(id && native.insert(id).second) {
    auto *type=types.image.type(id);
    if(!type || types.declarationTags.count(id))return false;
    if(btf_is_typedef(type) || btf_is_const(type) || btf_is_volatile(type))id=type->type;
    else {
      auto *integer=dyn_cast_or_null<DIBasicType>(source);
      if(!btf_is_int(type) || !integer || btf_int_offset(type) ||
          btf_int_bits(type)!=type->size*8 || integer->getSizeInBits()!=uint64_t(type->size)*8 ||
          (btf_int_encoding(type)&BTF_INT_BOOL))return false;
      auto encoding=integer->getEncoding();
      bool signedValue=encoding==dwarf::DW_ATE_signed || encoding==dwarf::DW_ATE_signed_char;
      bool unsignedValue=encoding==dwarf::DW_ATE_unsigned || encoding==dwarf::DW_ATE_unsigned_char;
      return (signedValue || unsignedValue) &&
          signedValue==bool(btf_int_encoding(type)&BTF_INT_SIGNED);
    }
  }
  return false;
}
inline std::optional<std::string> scalarLinkerAlias(llvm::GlobalVariable &global,
    ImageTypes &types,const StaticDataIdentities &allocations) {
  using namespace llvm;
  if(!global.isDeclaration() || !global.hasExternalLinkage() || global.isThreadLocal() ||
      global.getAddressSpace() || !global.getValueType()->isIntegerTy() ||
      global.getSection().contains("percpu"))return {};
  auto bits=global.getValueType()->getIntegerBitWidth();
  if(bits!=8 && bits!=16 && bits!=32 && bits!=64)return {};
  // A strong, sized object is its own exact storage identity. Missing caller
  // debug metadata does not erase the native C integer declaration. The
  // source-less caller still needs the closed, complete scalar-read proof.
  auto actual=allocations.externalAllocation(global.getName(),bits/8,
      global.getAlign().valueOrOne().value());
  bool named=bool(actual);
  if(!actual)actual=allocations.linkerAlias(global.getName(),bits/8,
      global.getAlign().valueOrOne().value());
  if(!actual || (!named && global.getParent()->getNamedValue(actual->name)) ||
      StringRef(actual->section).starts_with(".init") ||
      StringRef(actual->section).starts_with(".exit") ||
      StringRef(actual->section).contains("percpu"))return {};
  auto ids=types.image.storageVariables(actual->name);
  if(ids.size()!=1 || types.declarationTags.count(ids.front()))return {};
  auto *variable=types.image.type(ids.front());
  if(btf_var(variable)->linkage==BTF_VAR_GLOBAL_EXTERN)return {};
  if(named) {
    unsigned locations=0;
    for(unsigned id=1;id<btf__type_cnt(types.image.data);++id) {
      auto *section=types.image.type(id);if(!btf_is_datasec(section))continue;
      for(unsigned i=0;i<btf_vlen(section);++i) {
        auto entry=btf_var_secinfos(section)[i];if(entry.type!=ids.front())continue;
        if(types.image.name(id)!=actual->section || entry.offset!=actual->offset ||
            entry.size!=actual->bytes)return {};
        ++locations;
      }
    }
    if(locations!=1)return {};
  }
  unsigned value=globalStorageValue(types.image.data,variable->type);
  if(!value)value=variable->type;
  if(btf__resolve_size(types.image.data,value)!=int64_t(bits/8))return {};
  // A mutable declaration cannot turn a const backing object into writable
  // storage. Top-level volatile remains an operation property in the IR.
  unsigned qualified=value;std::set<unsigned> seen;bool constant=false;
  while(qualified) {
    if(!seen.insert(qualified).second)return {};
    auto *type=types.image.type(qualified);
    if(!type || types.declarationTags.count(qualified))return {};
    if(btf_is_typedef(type) || btf_is_const(type) || btf_is_volatile(type)) {
      constant |= btf_is_const(type);qualified=type->type;
    } else break;
  }
  if(!qualified || global.isConstant()!=constant)return {};
  auto *integer=types.image.type(qualified);
  if(!btf_is_int(integer) || btf_int_offset(integer) || btf_int_bits(integer)!=bits ||
      integer->size*8!=bits || (btf_int_encoding(integer)&BTF_INT_BOOL))return {};
  return actual->name;
}
} // namespace ebpfos::native_set
