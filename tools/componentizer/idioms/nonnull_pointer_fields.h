// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image_types.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/Instructions.h"

namespace ebpfos {
// These are existing store obligations, not pointer facts. The verifier's
// emitted schemas describe fields whose reads require a non-NULL value even
// outside the reader's RCU scope. A check supplies no trust, type or lifetime.
inline bool readSideNonnullField(BTF &image,unsigned root,llvm::StringRef name,
                                 unsigned pointee) {
  auto *record=image.type(root);
  if(!record || !btf_is_struct(record) || name.empty())return false;
  for(llvm::StringRef suffix:{"__safe_trusted","__safe_rcu"}) {
    auto schemas=image.find(BTF_KIND_STRUCT,image.name(root)+suffix.str());
    if(schemas.size()!=1)continue;
    auto *schema=image.type(schemas.front());
    for(unsigned i=0;i<btf_vlen(schema);++i) {
      auto member=btf_members(schema)[i];auto *pointer=image.type(member.type);
      if(pointer && btf_is_ptr(pointer) && image.strip(pointer->type)==pointee &&
          name==btf__name_by_offset(image.data,member.name_off))return true;
    }
  }
  return false;
}
inline bool nonnullPointeeTag(const BTF &image,unsigned id) {
  std::set<unsigned> seen;
  while(id && seen.insert(id).second) {
    auto *type=image.type(id);if(!type)return false;
    if(btf_is_type_tag(type) && !btf_kflag(type) && image.name(id)=="nonnull")return true;
    if(!btf_is_mod(type) && !btf_is_typedef(type) && !btf_is_type_tag(type))break;
    id=type->type;
  }
  return false;
}
// Locate a whole pointer cell. Unions, padding, bitfields, partial accesses
// and flexible/unknown extents do not identify an unambiguous field contract.
inline bool nonnullPointerCell(ImageTypes &types,unsigned root,uint64_t offset,
                               unsigned expected,std::set<unsigned> seen={}) {
  auto &image=types.image;unsigned id=image.strip(root);
  auto *type=image.type(id);
  if(!type || !seen.insert(id).second)return false;
  if(btf_is_array(type)) {
    auto *array=btf_array(type);int64_t bytes=btf__resolve_size(image.data,array->type);
    return bytes>0 && offset/bytes<array->nelems &&
        nonnullPointerCell(types,array->type,offset%bytes,expected,seen);
  }
  if(!btf_is_struct(type) || offset>=type->size)return false;
  unsigned covering=0;bool required=false;
  for(unsigned i=0;i<btf_vlen(type);++i) {
    auto member=btf_members(type)[i];uint64_t bits=btf_member_bit_offset(type,i);
    int64_t bytes=btf__resolve_size(image.data,member.type);
    if(bytes<=0 || offset<bits/8 || offset-bits/8>=uint64_t(bytes))continue;
    ++covering;
    if(btf_member_bitfield_size(type,i) || bits%8 || bits/8>type->size ||
        uint64_t(bytes)>type->size-bits/8)continue;
    auto *pointer=image.type(image.strip(member.type));uint64_t delta=offset-bits/8;
    if(pointer && btf_is_ptr(pointer)) {
      if(delta || bytes!=8 || member.type!=expected)continue;
      llvm::StringRef name=btf__name_by_offset(image.data,member.name_off);
      required=nonnullPointeeTag(image,pointer->type) ||
          readSideNonnullField(image,id,name,image.strip(pointer->type));
    } else required=nonnullPointerCell(types,member.type,delta,expected,seen);
  }
  return covering==1 && required;
}
// Reconcile the pass-owned access description with the actual constant
// address and its typed root before consulting the matching image. Stale or
// unknown roots cannot select a field by metadata alone.
inline bool requiredStoredPointer(llvm::StoreInst &store,ImageTypes &types) {
  using namespace llvm;
  auto *value=store.getValueOperand();auto *destination=store.getPointerOperand();
  if(!value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace() ||
      destination->getType()->getPointerAddressSpace() || store.isAtomic() ||
      types.layout.getPointerSize(0)!=8)return false;
  auto *access=store.getMetadata("ebpfos.btf.access");
  if(!access || access->getNumOperands()!=3)return false;
  uint64_t numbers[3];
  for(unsigned i=0;i<3;++i) {
    auto *number=mdconst::dyn_extract<ConstantInt>(access->getOperand(i));
    if(!number || !number->getType()->isIntegerTy(64) ||
        number->getValue().getActiveBits()>(i==1?63u:32u))return false;
    numbers[i]=number->getZExtValue();
  }
  auto field=types.field(numbers[0],numbers[1],8);
  auto *pointer=field ? types.image.type(types.image.strip(*field)):nullptr;
  if(!field || *field!=numbers[2] || !pointer || !btf_is_ptr(pointer))return false;
  int64_t offset=0;Value *base=GetPointerBaseWithConstantOffset(destination,offset,types.layout);
  if(offset<0)return false;
  uint64_t object=0,parent=0;
  if(auto *argument=dyn_cast<Argument>(base)) {
    auto attr=argument->getParent()->getAttributes().getParamAttr(argument->getArgNo(),"ebpfos.btf.pointee");
    if(!attr.isStringAttribute() || attr.getValueAsString().getAsInteger(10,object))return false;
  } else if(auto *instruction=dyn_cast<Instruction>(base)) {
    auto *description=instruction->getMetadata("ebpfos.btf.pointee");
    if(!description || description->getNumOperands()!=2)return false;
    auto *type=mdconst::dyn_extract<ConstantInt>(description->getOperand(0));
    auto *start=mdconst::dyn_extract<ConstantInt>(description->getOperand(1));
    if(!type || !start || type->getValue().getActiveBits()>32 ||
        start->getValue().getActiveBits()>63)return false;
    object=type->getZExtValue();parent=start->getZExtValue();
  } else return false;
  if(!object || object!=numbers[0] || parent>UINT64_MAX-uint64_t(offset) ||
      parent+offset!=numbers[1])return false;
  return nonnullPointerCell(types,numbers[0],numbers[1],numbers[2]);
}
}
