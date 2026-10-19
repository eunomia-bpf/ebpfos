// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_object_layout.h"
#include <llvm/ADT/SmallPtrSet.h>
#include <llvm/IR/IntrinsicInst.h>
namespace ebpfos::component_link {
// A named incomplete pointee supplies identity, never an object extent.
inline bool opaqueAddressLayout(ImageTypes &types,unsigned id,llvm::DIType *source) {
 using namespace llvm;
 if(types.layout.getPointerSizeInBits(0)!=64)return false;
 auto strip=[](DIType *type) {
  SmallPtrSet<DIType *,8> seen;
  while(auto *alias=dyn_cast_or_null<DIDerivedType>(type)) {
   auto tag=alias->getTag();
   if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
      tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
   if(!seen.insert(type).second)return static_cast<DIType *>(nullptr);
   type=alias->getBaseType();
  }
  return type;
 };
 auto *pointer=dyn_cast_or_null<DIDerivedType>(strip(source));
 if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
    pointer->getDWARFAddressSpace() || !pointer->getAnnotations().empty())return false;
 auto *record=dyn_cast_or_null<DICompositeType>(strip(pointer->getBaseType()));
 return record && record->isForwardDecl() && !record->getName().empty() &&
     !record->getSizeInBits() && record->getElements().empty() &&
     ebpfos::objectParameterLayout(types,id,source,true);
}
// A wholly unused scalar address has no pointee access or capability. Keep
// its source nominal type,qualifiers,tags and a complete image-owned layout;
// nested field layout is not part of that erased register's calling ABI.
inline bool unusedObjectAddressLayout(ImageTypes &types,unsigned id,llvm::DIType *source) {
 using namespace llvm;
 auto strip=[](DIType *type){
  SmallPtrSet<DIType *,8> seen;
  while(auto *alias=dyn_cast_or_null<DIDerivedType>(type)){
   auto tag=alias->getTag();
   if(tag!=dwarf::DW_TAG_typedef&&tag!=dwarf::DW_TAG_const_type&&
      tag!=dwarf::DW_TAG_volatile_type&&tag!=dwarf::DW_TAG_restrict_type)break;
   if(!seen.insert(type).second)return static_cast<DIType *>(nullptr);
   type=alias->getBaseType();
  }return type;
 };
 auto *pointer=dyn_cast_or_null<DIDerivedType>(strip(source));
 if(!pointer||pointer->getTag()!=dwarf::DW_TAG_pointer_type||
    pointer->getSizeInBits()!=64||pointer->getDWARFAddressSpace()||
    !pointer->getAnnotations().empty()||types.layout.getPointerSizeInBits(0)!=64)return false;
 auto *record=dyn_cast_or_null<DICompositeType>(strip(pointer->getBaseType()));
 auto *native=types.image.type(types.image.strip(id));
 // An unused integer register can also carry a pointer to pointer storage.
 // No pointer layer is dereferenced. Retain the complete nominal/qualified
 // source chain, while requiring ordinary unannotated address representations
 // at every pointer layer. The caller independently proves this formal has
 // no executable uses; this audit grants no pointee extent or capability.
 auto *nested=dyn_cast_or_null<DIDerivedType>(strip(pointer->getBaseType()));
 if(native && btf_is_ptr(native) && nested &&
     nested->getTag()==dwarf::DW_TAG_pointer_type) {
  DIType *description=source;unsigned target=id;
  SmallPtrSet<DIType *,8> seen;
  while(auto *layer=dyn_cast_or_null<DIDerivedType>(strip(description))) {
   if(layer->getTag()!=dwarf::DW_TAG_pointer_type)break;
   auto *type=types.image.type(types.image.strip(target,false));
   if(!seen.insert(layer).second || !type || !btf_is_ptr(type) ||
       layer->getSizeInBits()!=64 || layer->getDWARFAddressSpace() ||
       !layer->getAnnotations().empty() || !ImageTypes::pointerTags(layer).empty())return false;
   description=layer->getBaseType();target=type->type;
  }
  if(target) {
   auto *leaf=types.image.type(types.image.strip(target,false));
   if(!leaf || btf_is_type_tag(leaf))return false;
  }
  return ebpfos::objectParameterLayout(types,id,source,true);
 }
 if(!native||!btf_is_ptr(native)||!record||record->isForwardDecl()||
    record->getElements().empty()||!record->getSizeInBits())return false;
 auto *target=types.image.type(types.image.strip(native->type));
 if(!target||(!btf_is_struct(target)&&!btf_is_union(target))||
    !ebpfos::objectParameterLayout(types,id,source,true))return false;
 if(record->getSizeInBits()==uint64_t(target->size)*8)return true;
 // One image can retain a pre-extension prototype and the complete extended
 // record (for example, a file with a cold routing field). This formal is an
 // unused integer word: it grants no object access. Accept another complete
 // same-nominal image description only after checking its entire layout.
 // Used arguments and physical pointer formals never enter this path.
 auto kind=btf_is_union(target)?BTF_KIND_UNION:BTF_KIND_STRUCT;
 for(unsigned candidate:types.image.find(kind,record->getName().str())) {
  auto *description=types.image.type(candidate);
  if(record->getSizeInBits()==uint64_t(description->size)*8 &&
     ebpfos::objectParameterLayout(types,candidate,record))return true;
 }
 return false;
}
// Follow only representation-preserving address casts and equality tests.
// No load, store, arithmetic, ordering, call, return or merging can consume it.
inline bool addressIdentityOnly(const llvm::Value &value) {
 using namespace llvm;
 SmallVector<const Value *,8> pending{&value};SmallPtrSet<const Value *,16> seen;
 while(!pending.empty()) {
  auto *next=pending.pop_back_val();if(!seen.insert(next).second)continue;
  for(auto *user:next->users()) {
   if(isa<DbgInfoIntrinsic>(user))continue;
   if(auto *compare=dyn_cast<ICmpInst>(user);compare && compare->isEquality())continue;
   // Packet cleanup can freeze the incoming word before a NULL/identity
   // comparison. Keep the freeze itself; it grants no pointee capability.
   if(auto *freeze=dyn_cast<FreezeInst>(user)) {
    if(freeze->getType()!=next->getType() ||
       !(next->getType()->isIntegerTy(64) ||
         (next->getType()->isPointerTy() && !next->getType()->getPointerAddressSpace())))return false;
    pending.push_back(freeze);continue;
   }
   auto *cast=dyn_cast<CastInst>(user);if(!cast)return false;
   auto pointer=[](Type *type){return type->isPointerTy() && !type->getPointerAddressSpace();};
   auto *from=cast->getSrcTy(),*to=cast->getDestTy();
   if(!((isa<PtrToIntInst>(cast) && pointer(from) && to->isIntegerTy(64)) ||
        (isa<IntToPtrInst>(cast) && from->isIntegerTy(64) && pointer(to)) ||
        (isa<BitCastInst>(cast) && pointer(from) && pointer(to))))return false;
   pending.push_back(cast);
  }
 }
 return true;
}
}
