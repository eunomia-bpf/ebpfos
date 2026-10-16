// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image_types.h"
#include "llvm/IR/DIBuilder.h"
namespace ebpfos {
// A one-field integer record occupies one unchanged integer ABI register.
// Its complete C graph still belongs to the target witness. Never treat a
// pointer-bearing record, padding or a multi-register aggregate as bits.
inline unsigned checkedIntegerRecord(const BTF &btf,unsigned id,unsigned depth=0) {
  if(depth>8)return 0;
  auto *record=btf.type(btf.strip(id));
  if(!record || !btf_is_struct(record) || btf_vlen(record)!=1 ||
     (record->size!=4 && record->size!=8) || btf_member_bit_offset(record,0) ||
     btf_member_bitfield_size(record,0))return 0;
  auto field=btf_members(record)[0].type;auto *type=btf.type(btf.strip(field));
  if(!type || type->size!=record->size)return 0;
  if(btf_is_int(type) || btf_is_enum(type) || btf_is_enum64(type))return record->size*8;
  return checkedIntegerRecord(btf,field,depth+1)==record->size*8 ? record->size*8:0;
}
inline bool checkedRegisterType(const BTF &btf,llvm::Type *physical,unsigned id) {
  if(!id)return physical->isVoidTy();auto *type=btf.type(btf.strip(id));if(!type)return false;
  if(btf_is_ptr(type))return physical->isPointerTy() && !physical->getPointerAddressSpace();
  if(btf_is_int(type) || btf_is_enum(type) || btf_is_enum64(type))
    return physical->isIntegerTy(type->size*8) ||
      (btf_is_int(type) && (btf_int_encoding(type)&BTF_INT_BOOL) && physical->isIntegerTy(1));
  unsigned bits=checkedIntegerRecord(btf,id);
  return bits && physical->isIntegerTy(bits);
}
// Only the public transport has an integer BTF parameter/result. The native
// type witness above it retains the original complete record prototype.
inline llvm::DIType *checkedRegisterDescription(llvm::DIType *source,llvm::Type *physical,
                                               llvm::DIBuilder &debug) {
  auto *plain=source;
  while(auto *derived=llvm::dyn_cast_or_null<llvm::DIDerivedType>(plain)) {
    auto tag=derived->getTag();
    if(tag!=llvm::dwarf::DW_TAG_typedef && tag!=llvm::dwarf::DW_TAG_const_type &&
       tag!=llvm::dwarf::DW_TAG_volatile_type && tag!=llvm::dwarf::DW_TAG_restrict_type)break;
    plain=derived->getBaseType();
  }
  auto *record=llvm::dyn_cast_or_null<llvm::DICompositeType>(plain);
  auto valid=[&](auto &&self,llvm::DIType *type,unsigned depth)->bool {
    if(!type || depth>16)return false;
    if(auto *derived=llvm::dyn_cast<llvm::DIDerivedType>(type)) {
      auto tag=derived->getTag();
      return (tag==llvm::dwarf::DW_TAG_typedef || tag==llvm::dwarf::DW_TAG_const_type ||
              tag==llvm::dwarf::DW_TAG_volatile_type || tag==llvm::dwarf::DW_TAG_restrict_type) &&
             self(self,derived->getBaseType(),depth+1);
    }
    if(type->getSizeInBits()!=physical->getIntegerBitWidth())return false;
    if(auto *basic=llvm::dyn_cast<llvm::DIBasicType>(type))
      return basic->getEncoding()==llvm::dwarf::DW_ATE_signed ||
             basic->getEncoding()==llvm::dwarf::DW_ATE_unsigned;
    auto *aggregate=llvm::dyn_cast<llvm::DICompositeType>(type);
    if(!aggregate || aggregate->isForwardDecl())return false;
    if(aggregate->getTag()==llvm::dwarf::DW_TAG_enumeration_type)
      return self(self,aggregate->getBaseType(),depth+1);
    if(aggregate->getTag()!=llvm::dwarf::DW_TAG_structure_type || aggregate->getElements().size()!=1)return false;
    auto *field=llvm::dyn_cast<llvm::DIDerivedType>(aggregate->getElements()[0]);
    return field && field->getTag()==llvm::dwarf::DW_TAG_member &&
      !field->isStaticMember() && !field->isBitField() && !field->getOffsetInBits() &&
      field->getSizeInBits()==physical->getIntegerBitWidth() && self(self,field->getBaseType(),depth+1);
  };
  if(record && record->getTag()==llvm::dwarf::DW_TAG_structure_type &&
     (physical->isIntegerTy(32) || physical->isIntegerTy(64)) && valid(valid,source,0))
    return debug.createBasicType(physical->isIntegerTy(32)?"unsigned int":"unsigned long long",
                                 physical->getIntegerBitWidth(),llvm::dwarf::DW_ATE_unsigned);
  return source;
}
}
