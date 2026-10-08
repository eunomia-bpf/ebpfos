// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/DenseMap.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"

namespace ebpfos {
// This is a writable-object ABI requirement, not an LLVM nonnull inference.
// Keep the original scalar pointee and every instruction. Each caller must
// prove the complete writable extent and non-nullness under the stock ABI.
inline bool alwaysWrittenScalarArgument(llvm::Argument &argument, llvm::DIType *source) {
  using namespace llvm;
  const auto &layout=argument.getParent()->getParent()->getDataLayout();
  if (!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace() ||
      argument.hasByValAttr() || argument.hasInAllocaAttr() || argument.hasPreallocatedAttr())return false;
  auto strip=[](DIType *type) {
    while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
      if(!derived->getAnnotations().empty())return static_cast<DIType *>(nullptr);
      unsigned tag=derived->getTag();
      if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_volatile_type &&
         tag!=dwarf::DW_TAG_restrict_type)break;
      type=derived->getBaseType();
    }
    return type;
  };
  auto *pointer=dyn_cast_or_null<DIDerivedType>(strip(source));
  if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
      !pointer->getAnnotations().empty() || pointer->getSizeInBits()!=layout.getPointerSizeInBits(0))return false;
  auto *scalar=strip(pointer->getBaseType());
  auto *basic=dyn_cast_or_null<DIBasicType>(scalar);
  auto *enumeration=dyn_cast_or_null<DICompositeType>(scalar);
  if(!basic && (!enumeration || enumeration->getTag()!=dwarf::DW_TAG_enumeration_type ||
               !enumeration->getAnnotations().empty() || enumeration->isForwardDecl()))return false;
  if(basic && basic->getEncoding()!=dwarf::DW_ATE_signed && basic->getEncoding()!=dwarf::DW_ATE_unsigned &&
      basic->getEncoding()!=dwarf::DW_ATE_signed_char && basic->getEncoding()!=dwarf::DW_ATE_unsigned_char &&
      basic->getEncoding()!=dwarf::DW_ATE_boolean)return false;
  uint64_t bits=scalar->getSizeInBits();
  if(bits!=8 && bits!=16 && bits!=32 && bits!=64)return false;
  SmallVector<std::pair<Value *,int64_t>,16> pending{{&argument,0}};
  DenseMap<Value *,int64_t> seen;SmallVector<StoreInst *,4> stores;
  while(!pending.empty()) {
    auto [value,offset]=pending.pop_back_val();
    auto [found,inserted]=seen.try_emplace(value,offset);
    if(!inserted) {if(found->second!=offset)return false;continue;}
    for(User *user:value->users()) {
      if(isa<DbgVariableIntrinsic>(user))continue;
      if(auto *gep=dyn_cast<GetElementPtrInst>(user)) {
        APInt next(layout.getIndexSizeInBits(0),offset,true);
        if(gep->getPointerOperand()!=value || gep->getPointerAddressSpace() ||
            !gep->accumulateConstantOffset(layout,next) || !next.isSignedIntN(64))return false;
        pending.push_back({gep,next.getSExtValue()});continue;
      }
      if(auto *cast=dyn_cast<BitCastInst>(user)) {
        if(!cast->getType()->isPointerTy() || cast->getType()->getPointerAddressSpace())return false;
        pending.push_back({cast,offset});continue;
      }
      Type *type=nullptr;
      if(auto *load=dyn_cast<LoadInst>(user)) {
        if(load->getPointerOperand()!=value || load->isAtomic())return false;
        type=load->getType();
      } else if(auto *store=dyn_cast<StoreInst>(user)) {
        if(store->getPointerOperand()!=value || store->isAtomic())return false;
        type=store->getValueOperand()->getType();stores.push_back(store);
      } else return false; // Includes NULL guards, joins, escapes and unknown calls.
      if(!type->isIntegerTy() || offset<0 || uint64_t(offset)>=bits/8 ||
          layout.getTypeStoreSize(type).getFixedValue()>bits/8-uint64_t(offset))return false;
    }
  }
  if(stores.empty())return false;
  SmallVector<ReturnInst *,4> returns;
  for(BasicBlock &block:*argument.getParent())
    if(auto *ret=dyn_cast<ReturnInst>(block.getTerminator()))returns.push_back(ret);
  if(returns.empty())return false;
  DominatorTree dominators(*argument.getParent());
  for(StoreInst *store:stores)
    if(all_of(returns,[&](ReturnInst *ret) {return dominators.dominates(store,ret);}))return true;
  return false;
}
}
