// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "pointer_representation_stores.h"
#include "numeric_address_uses.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/TargetParser/Triple.h"

namespace ebpfos {
// A user address is a domain-tagged representation, not kernel memory or an
// owned reference. Keep its logical type. Only the exact user tag qualifies;
// no ownership/RCU/unknown annotation is discarded by this physical word ABI.
inline llvm::DIDerivedType *userAddressType(llvm::DIType *type) {
  using namespace llvm;
  SmallPtrSet<DIType *,8> seen;
  while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
    if(!seen.insert(type).second)return nullptr;
    unsigned tag=derived->getTag();
    if(tag==dwarf::DW_TAG_pointer_type) {
      if(derived->getSizeInBits()!=64 || derived->getDWARFAddressSpace() ||
          derived->getAnnotations().empty())return nullptr;
      for(const MDOperand &operand:derived->getAnnotations()->operands()) {
        auto *annotation=dyn_cast_or_null<MDNode>(operand.get());
        if(!annotation || annotation->getNumOperands()!=2)return nullptr;
        auto *kind=dyn_cast_or_null<MDString>(annotation->getOperand(0));
        auto *name=dyn_cast_or_null<MDString>(annotation->getOperand(1));
        if(!kind || !name || kind->getString()!="btf_type_tag" || name->getString()!="user")return nullptr;
      }
      return derived;
    }
    if(!derived->getAnnotations().empty() ||
        (tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
         tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type))return nullptr;
    type=derived->getBaseType();
  }
  return nullptr;
}
inline bool userAddressSpan(llvm::DIType *type,uint64_t offset,uint64_t bytes,
                            llvm::DIDerivedType *source,
                            llvm::SmallPtrSetImpl<llvm::DIType *> &active) {
  using namespace llvm;
  // Mutable pointer slots may carry the user tag. Const slots and tagged
  // enclosing records remain excluded, as do unions without an active view.
  while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
    unsigned tag=derived->getTag();
    if(tag==dwarf::DW_TAG_pointer_type)break;
    if(!derived->getAnnotations().empty() ||
        (tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_volatile_type &&
         tag!=dwarf::DW_TAG_restrict_type))return false;
    type=derived->getBaseType();
  }
  if(!type || !active.insert(type).second)return false;
  struct Pop {SmallPtrSetImpl<DIType *> &active;DIType *type;~Pop(){active.erase(type);}} pop{active,type};
  uint64_t bits=type->getSizeInBits();
  if(!bytes || !bits || bits%8 || offset>=bits/8 || bytes>bits/8-offset)return false;
  if(auto *pointer=dyn_cast<DIDerivedType>(type))
    return !offset && bytes==8 && userAddressType(pointer)==source;
  auto *record=dyn_cast<DICompositeType>(type);
  if(!record || record->isForwardDecl() || !record->getAnnotations().empty())return false;
  if(record->getTag()==dwarf::DW_TAG_array_type) {
    auto *element=record->getBaseType();uint64_t width=element ? element->getSizeInBits() : 0;
    return width && !(width%8) && userAddressSpan(element,offset%(width/8),bytes,source,active);
  }
  if(record->getTag()!=dwarf::DW_TAG_structure_type)return false;
  for(DINode *node:record->getElements()) {
    auto *member=dyn_cast<DIDerivedType>(node);
    if(!member || member->getTag()!=dwarf::DW_TAG_member || member->isStaticMember() ||
        member->isBitField() || !member->getAnnotations().empty() || member->getOffsetInBits()%8)continue;
    uint64_t start=member->getOffsetInBits()/8,size=member->getSizeInBits();
    if(size && !(size%8) && offset>=start && offset-start<size/8 && bytes<=size/8-(offset-start) &&
        userAddressSpan(member->getBaseType(),offset-start,bytes,source,active))return true;
  }
  return false;
}
inline bool userAddressStorage(llvm::Value *address,llvm::DIDerivedType *source) {
  using namespace llvm;
  auto destination=joinedWriterOffsets(address);
  auto *argument=destination ? destination->root : nullptr;
  if(!argument || argument->hasByValAttr() || argument->hasInAllocaAttr() ||
      argument->hasPreallocatedAttr() || argument->hasStructRetAttr())return false;
  const auto &layout=argument->getParent()->getParent()->getDataLayout();
  // An output's checked non-NULL or inferred object role supplies no slot
  // ownership. Recover its source layout just as for ordinary address copies;
  // the exact user domain, mutable slot and every caller obligation remain.
  auto *pointer=dyn_cast_or_null<DIDerivedType>(mutableStorageType(
      scalarArgumentSource(*argument,false,true,true)));
  if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type || pointer->getSizeInBits()!=64 ||
      pointer->getDWARFAddressSpace() || !pointer->getAnnotations().empty())return false;
  return writerPointerSlots(destination->offsets,address,8,layout,[&](uint64_t offset,uint64_t bytes) {
    SmallPtrSet<DIType *,16> active;
    return userAddressSpan(pointer->getBaseType(),offset,bytes,source,active);
  });
}
inline bool numericUserAddressUses(llvm::Value &root,bool *observed=nullptr) {
  return numericAddressUses(root,[&](llvm::User &user,llvm::Value &value,llvm::Use &use) {
    auto *store=llvm::dyn_cast<llvm::StoreInst>(&user);
    bool valid=store && !store->isAtomic() && &use==&store->getOperandUse(0) &&
        store->getValueOperand()==&value && value.getType()->isIntegerTy(64) &&
        store->getMetadata("ebpfos.user.address.copy");
    if(valid && observed)*observed=true;
    return valid;
  });
}
inline bool userAddressArgument(llvm::Argument &argument) {
  using namespace llvm;
  auto *source=userAddressType(scalarArgumentSource(argument));
  if(!source || !argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace() ||
      argument.hasByValAttr() || argument.hasInAllocaAttr() || argument.hasPreallocatedAttr() ||
      argument.hasStructRetAttr())return false;
  bool observed=false;
  for(User *user:argument.users()) {
    if(isa<DbgVariableIntrinsic>(user))continue;
    if(auto *store=dyn_cast<StoreInst>(user);store && !store->isAtomic() &&
        store->getValueOperand()==&argument && userAddressStorage(store->getPointerOperand(),source)) {
      observed=true;continue;
    }
    if(auto *compare=dyn_cast<ICmpInst>(user);compare && compare->isEquality() &&
        (isa<ConstantPointerNull>(compare->getOperand(0)) || isa<ConstantPointerNull>(compare->getOperand(1))))continue;
    auto *integer=dyn_cast<PtrToIntInst>(user);
    if(!integer || !integer->getType()->isIntegerTy(64) ||
        !numericUserAddressUses(*integer,&observed))return false;
  }
  return observed;
}
// Every use has been checked before mutation. Ordinary full-slot copies and
// null equality have identical integral-pointer representations. Preserve the
// original write's alignment/volatility and logical user type; no user memory
// access, reference transfer or kernel pointer capability is synthesized.
inline unsigned lowerUserAddressValues(llvm::Module &module) {
  using namespace llvm;
  const auto &layout=module.getDataLayout();
  if(!Triple(module.getTargetTriple()).isBPF() || layout.getPointerSizeInBits(0)!=64 ||
      layout.isNonIntegralAddressSpace(0))return 0;
  unsigned changed=0;
  for(Function &function:module)for(Argument &argument:function.args()) {
    if(!userAddressArgument(argument))continue;
    auto *source=userAddressType(scalarArgumentSource(argument));
    SmallVector<Instruction *,8> selected;
    for(User *user:argument.users())if(isa<StoreInst>(user) || isa<ICmpInst>(user))selected.push_back(cast<Instruction>(user));
    for(Instruction *instruction:selected) {
      IRBuilder<> builder(instruction);builder.SetCurrentDebugLocation(instruction->getDebugLoc());
      Value *bits=builder.CreatePtrToInt(&argument,builder.getInt64Ty());
      if(auto *store=dyn_cast<StoreInst>(instruction)) {
        auto *next=builder.CreateAlignedStore(bits,store->getPointerOperand(),store->getAlign(),store->isVolatile());
        next->copyMetadata(*store);next->setMetadata("ebpfos.btf.pointee",nullptr);
        next->setMetadata("ebpfos.user.address.copy",MDNode::get(module.getContext(),{source}));
      } else {
        auto *compare=cast<ICmpInst>(instruction);
        compare->replaceAllUsesWith(builder.CreateICmp(compare->getPredicate(),bits,builder.getInt64(0)));
      }
      instruction->eraseFromParent();++changed;
    }
  }
  return changed;
}
} // namespace ebpfos
