// SPDX-License-Identifier: GPL-2.0-only
// Native result descriptions come from binary BTF, including recursive records.
#ifndef EBPFOS_ROUTE_RESULT_TYPES_H
#define EBPFOS_ROUTE_RESULT_TYPES_H
#include "route_btf.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/Support/ErrorHandling.h"

namespace ebpfos {
class ResultTypes {
  BTF &image;
  llvm::DIBuilder &debug;
  llvm::DIFile *file;
  std::map<unsigned, llvm::TrackingMDRef> cache;
  std::map<std::pair<unsigned,int>,llvm::SmallVector<llvm::Metadata *>> declarations;
  llvm::DINodeArray annotations(unsigned id,int member=-1) {
    return debug.getOrCreateArray(declarations[{id,member}]);
  }
  llvm::DIType *pointee(unsigned id,llvm::SmallVectorImpl<llvm::Metadata *> &tags) {
    if (!id) return nullptr;
    auto *type=image.type(id);
    if (btf_is_type_tag(type)) {
      auto &context=file->getContext();
      tags.push_back(llvm::MDTuple::get(context,{llvm::MDString::get(context,"btf_type_tag"),
          llvm::MDString::get(context,image.name(id))}));
      return pointee(type->type,tags);
    }
    if (btf_is_const(type) || btf_is_volatile(type) || btf_is_restrict(type)) {
      unsigned tag=btf_is_const(type) ? llvm::dwarf::DW_TAG_const_type :
          btf_is_volatile(type) ? llvm::dwarf::DW_TAG_volatile_type : llvm::dwarf::DW_TAG_restrict_type;
      return debug.createQualifiedType(tag,pointee(type->type,tags));
    }
    return get(id);
  }
public:
  ResultTypes(BTF &b,llvm::DIBuilder &d,llvm::DIFile *f) : image(b),debug(d),file(f) {
    auto &context=file->getContext();
    for (unsigned id=1;id<btf__type_cnt(image.data);id++) {
      auto *type=image.type(id);
      if (btf_is_decl_tag(type))
        declarations[{type->type,btf_decl_tag(type)->component_idx}].push_back(
          llvm::MDTuple::get(context,{llvm::MDString::get(context,"btf_decl_tag"),
              llvm::MDString::get(context,image.name(id))}));
    }
  }
  llvm::DIType *get(unsigned id) {
    using namespace llvm;
    if (!id) return nullptr;
    auto found=cache.find(id);
    if (found!=cache.end()) return cast_or_null<DIType>(found->second.get());
    auto *type=image.type(id);
    if (!type) report_fatal_error("publish_entry_result_btf_type_missing");
    auto name=image.name(id);unsigned kind=btf_kind(type);DIType *result=nullptr;
    if (kind==BTF_KIND_INT || kind==BTF_KIND_FLOAT) {
      auto encoding=kind==BTF_KIND_FLOAT ? dwarf::DW_ATE_float :
          btf_int_encoding(type)&BTF_INT_BOOL ? dwarf::DW_ATE_boolean :
          btf_int_encoding(type)&BTF_INT_SIGNED ? dwarf::DW_ATE_signed : dwarf::DW_ATE_unsigned;
      result=debug.createBasicType(name,type->size*8,encoding);
    } else if (kind==BTF_KIND_PTR) {
      auto temporary=debug.createPointerType(nullptr,64)->clone();cache[id]=TrackingMDRef(temporary.get());
      SmallVector<Metadata *> tags;
      result=debug.createPointerType(pointee(type->type,tags),64,0,std::nullopt,"",debug.getOrCreateArray(tags));
      result=debug.replaceTemporary(std::move(temporary),cast<DIDerivedType>(result));
    } else if (kind==BTF_KIND_CONST || kind==BTF_KIND_VOLATILE || kind==BTF_KIND_RESTRICT) {
      unsigned tag=kind==BTF_KIND_CONST ? dwarf::DW_TAG_const_type :
          kind==BTF_KIND_VOLATILE ? dwarf::DW_TAG_volatile_type : dwarf::DW_TAG_restrict_type;
      auto temporary=debug.createQualifiedType(tag,nullptr)->clone();cache[id]=TrackingMDRef(temporary.get());
      result=debug.replaceTemporary(std::move(temporary),debug.createQualifiedType(tag,get(type->type)));
    } else if (kind==BTF_KIND_TYPEDEF) {
      auto temporary=debug.createTypedef(nullptr,name,file,0,file)->clone();cache[id]=TrackingMDRef(temporary.get());
      result=debug.replaceTemporary(std::move(temporary),debug.createTypedef(get(type->type),name,file,0,file,0,DINode::FlagZero,annotations(id)));
    } else if (kind==BTF_KIND_STRUCT || kind==BTF_KIND_UNION) {
      auto *record=DICompositeType::getDistinct(file->getContext(),kind==BTF_KIND_STRUCT ?
          dwarf::DW_TAG_structure_type : dwarf::DW_TAG_union_type,name,file,0,file,nullptr,type->size*8,
          0,0,DINode::FlagZero,debug.getOrCreateArray({}),0,nullptr,nullptr,"",nullptr,nullptr,nullptr,
          nullptr,nullptr,annotations(id));
      cache[id]=TrackingMDRef(record);
      SmallVector<Metadata *> members;
      for (unsigned i=0;i<btf_vlen(type);i++) {
        auto member=btf_members(type)[i];auto *value=get(member.type);
        auto size=btf__resolve_size(image.data,member.type);
        if (size<0) report_fatal_error("publish_entry_result_btf_member_size");
        auto offset=btf_member_bit_offset(type,i),bits=btf_member_bitfield_size(type,i);
        StringRef spelling=btf__name_by_offset(image.data,member.name_off);
        members.push_back(bits ? debug.createBitFieldMemberType(record,spelling,file,0,bits,offset,
            size ? offset/(size*8)*(size*8) : offset,DINode::FlagZero,value,annotations(id,i)) :
            debug.createMemberType(record,spelling,file,0,size*8,0,offset,DINode::FlagZero,value,annotations(id,i)));
      }
      debug.replaceArrays(record,debug.getOrCreateArray(members));result=record;
    } else if (kind==BTF_KIND_ARRAY) {
      auto *array=btf_array(type);auto size=btf__resolve_size(image.data,id);
      if (size<0) report_fatal_error("publish_entry_result_btf_array_size");
      result=debug.createArrayType(size*8,0,get(array->type),
          debug.getOrCreateArray({debug.getOrCreateSubrange(0,array->nelems)}));
    } else if (kind==BTF_KIND_FWD) {
      result=debug.createForwardDecl(btf_kflag(type) ? dwarf::DW_TAG_union_type : dwarf::DW_TAG_structure_type,
          name,file,file,0);
    } else if (kind==BTF_KIND_FUNC_PROTO) {
      auto temporary=debug.createSubroutineType(debug.getOrCreateTypeArray({}))->clone();cache[id]=TrackingMDRef(temporary.get());
      SmallVector<Metadata *> signature{get(type->type)};
      for (unsigned i=0;i<btf_vlen(type);i++) signature.push_back(get(btf_params(type)[i].type));
      result=debug.replaceTemporary(std::move(temporary),debug.createSubroutineType(debug.getOrCreateTypeArray(signature)));
    } else if (kind==BTF_KIND_ENUM || kind==BTF_KIND_ENUM64) {
      SmallVector<Metadata *> values;
      for (unsigned i=0;i<btf_vlen(type);i++) {
        auto offset=kind==BTF_KIND_ENUM ? btf_enum(type)[i].name_off : btf_enum64(type)[i].name_off;
        uint64_t number=kind==BTF_KIND_ENUM ? uint64_t(btf_kflag(type) ? int64_t(btf_enum(type)[i].val) :
            uint32_t(btf_enum(type)[i].val)) : uint64_t(btf_enum64(type)[i].val_lo32) | uint64_t(btf_enum64(type)[i].val_hi32)<<32;
        values.push_back(debug.createEnumerator(btf__name_by_offset(image.data,offset),number,!btf_kflag(type)));
      }
      auto *integer=debug.createBasicType("",type->size*8,btf_kflag(type) ? dwarf::DW_ATE_signed : dwarf::DW_ATE_unsigned);
      result=debug.createEnumerationType(file,name,file,0,type->size*8,0,debug.getOrCreateArray(values),integer);
    } else report_fatal_error("publish_entry_result_btf_kind_unsupported");
    cache[id]=TrackingMDRef(result);return result;
  }
};
}
#endif
