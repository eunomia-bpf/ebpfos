// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include <bpf/btf.h>
#include <vector>

namespace source_writes {
// Nominal source types only. This never supplies pointer bounds or trust.
inline bool sameDebugParameter(const btf *image,unsigned id,llvm::DIType *debug,
                               unsigned depth=0) {
  using namespace llvm;
  if (depth>8)return false;
  auto *type=btf__type_by_id(image,id);
  while (type && (btf_is_mod(type) || btf_is_typedef(type) || btf_is_type_tag(type))) {
    id=type->type;type=btf__type_by_id(image,id);
  }
  while (auto *alias=dyn_cast_or_null<DIDerivedType>(debug)) {
    unsigned tag=alias->getTag();
    if (tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
        tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
    debug=alias->getBaseType();
  }
  if (!id)return !debug;
  if (!type || !debug)return false;
  if (btf_is_ptr(type)) {
    auto *pointer=dyn_cast<DIDerivedType>(debug);
    return pointer && pointer->getTag()==dwarf::DW_TAG_pointer_type &&
        pointer->getSizeInBits()==btf__pointer_size(image)*8 &&
        sameDebugParameter(image,type->type,pointer->getBaseType(),depth+1);
  }
  if (btf_is_int(type)) {
    auto *integer=dyn_cast<DIBasicType>(debug);
    return integer && !(btf_int_encoding(type)&BTF_INT_BOOL) &&
        btf_int_bits(type)==type->size*8 && !btf_int_offset(type) &&
        integer->getSizeInBits()==type->size*8 &&
        (integer->getEncoding()==dwarf::DW_ATE_signed ||
         integer->getEncoding()==dwarf::DW_ATE_unsigned ||
         integer->getEncoding()==dwarf::DW_ATE_signed_char ||
         integer->getEncoding()==dwarf::DW_ATE_unsigned_char) &&
        bool(btf_int_encoding(type)&BTF_INT_SIGNED)==
            (integer->getEncoding()==dwarf::DW_ATE_signed ||
             integer->getEncoding()==dwarf::DW_ATE_signed_char);
  }
  auto *record=dyn_cast<DICompositeType>(debug);
  if (!record || record->isForwardDecl())return false;
  if (btf_is_array(type)) {
    auto *array=btf_array(type);
    if (record->getTag()!=dwarf::DW_TAG_array_type || record->getElements().size()!=1 ||
        record->getSizeInBits()!=uint64_t(btf__resolve_size(image,id))*8)return false;
    auto *range=dyn_cast<DISubrange>(record->getElements()[0]);
    auto *count=range?range->getCount().dyn_cast<ConstantInt *>():nullptr;
    return count && count->getValue().getActiveBits()<=64 && count->getZExtValue()==array->nelems &&
        sameDebugParameter(image,array->type,record->getBaseType(),depth+1);
  }
  if (!btf_is_struct(type) || record->getTag()!=dwarf::DW_TAG_structure_type ||
      record->getName()!=btf__name_by_offset(image,type->name_off) ||
      record->getSizeInBits()!=type->size*8 || record->getElements().size()!=btf_vlen(type))return false;
  unsigned index=0;
  for (DINode *node:record->getElements()) {
    auto *member=dyn_cast<DIDerivedType>(node);
    const auto &field=btf_members(type)[index];
    if (!member || member->getTag()!=dwarf::DW_TAG_member || btf_member_bitfield_size(type,index) ||
        member->isBitField() || member->getName()!=btf__name_by_offset(image,field.name_off) ||
        member->getOffsetInBits()!=btf_member_bit_offset(type,index) ||
        !sameDebugParameter(image,field.type,member->getBaseType(),depth+1))return false;
    ++index;
  }
  return true;
}

// LTO can eliminate constant formals or omit the FUNC record from BTF.
// Require complete, ordered, unambiguous direct dbg.value origins. Expressions,
// changed types, missing origins and flattening do not select a prototype.
inline std::vector<unsigned> debugParameters(
    const btf *image,const btf_type *signature,llvm::Function &function) {
  using namespace llvm;
  auto *scope=function.getSubprogram();
  if ((signature && (!btf_is_func_proto(signature) ||
       btf_vlen(signature)<=function.arg_size() || signature->type)) ||
      !function.getReturnType()->isVoidTy() || function.isVarArg() || !scope || !scope->getType())return {};
  auto sourceTypes=scope->getType()->getTypeArray();
  if (sourceTypes.size()<=function.arg_size() || sourceTypes[0] ||
      (signature && sourceTypes.size()!=btf_vlen(signature)+1))return {};
  std::vector<unsigned> indices(function.arg_size(),~0u);
  std::vector<unsigned> types(function.arg_size(),0);
  for (Instruction &instruction:instructions(function)) {
    auto *value=dyn_cast<DbgValueInst>(&instruction);
    if (!value || value->getNumVariableLocationOps()!=1)continue;
    auto *argument=dyn_cast<Argument>(value->getValue());
    auto *variable=value->getVariable();
    if (!argument || variable->getScope()!=scope || !variable->getArg())continue;
    unsigned index=variable->getArg()-1;
    if (!value->getExpression()->getElements().empty() || index+1>=sourceTypes.size() ||
        variable->getType()!=sourceTypes[index+1])return {};
    unsigned selectedType=0;
    if (signature) {
      if (index>=btf_vlen(signature))return {};
      selectedType=btf_params(signature)[index].type;
      if (!sameDebugParameter(image,selectedType,variable->getType()))return {};
    } else {
      for (unsigned id=1;id<btf__type_cnt(image);++id) {
        auto *type=btf__type_by_id(image,id);
        if ((!btf_is_ptr(type) && !btf_is_int(type)) ||
            !sameDebugParameter(image,id,variable->getType()))continue;
        if (selectedType && btf_is_ptr(type)) {
          auto pointee=[&](unsigned pointer) {
            unsigned root=btf__type_by_id(image,pointer)->type;
            auto *record=btf__type_by_id(image,root);
            while (record && (btf_is_mod(record) || btf_is_typedef(record) || btf_is_type_tag(record))) {
              root=record->type;record=btf__type_by_id(image,root);
            }
            return root;
          };
          unsigned first=pointee(selectedType),next=pointee(id);
          auto *a=btf__type_by_id(image,first),*b=btf__type_by_id(image,next);
          if (first!=next && (!a || !b || !btf_is_int(a) || !btf_is_int(b) ||
              a->size!=b->size || bool(btf_int_encoding(a)&BTF_INT_SIGNED)!=bool(btf_int_encoding(b)&BTF_INT_SIGNED) ||
              btf_int_bits(a)!=btf_int_bits(b) || btf_int_offset(a)!=btf_int_offset(b)))return {};
        }
        // Equivalent integer spellings supply no nominal object authority.
        if (!selectedType)selectedType=id;
      }
    }
    auto *type=btf__type_by_id(image,selectedType);
    while (type && (btf_is_mod(type) || btf_is_typedef(type)))type=btf__type_by_id(image,type->type);
    if (!type || (btf_is_ptr(type)?!argument->getType()->isPointerTy():
        !btf_is_int(type) || !argument->getType()->isIntegerTy(type->size*8)))return {};
    unsigned &selected=indices[argument->getArgNo()];
    if (selected!=~0u && selected!=index)return {};
    selected=index;
    types[argument->getArgNo()]=selectedType;
  }
  for (unsigned i=0;i<indices.size();++i)
    if (indices[i]==~0u || (i && indices[i]<=indices[i-1]))return {};
  return types;
}
} // namespace source_writes
