// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "writable_scalar_arguments.h"
#include "llvm/IR/Operator.h"

namespace ebpfos {
// A C pointer to one scalar can name an array. Constant integer accesses
// establish the minimum complete writable byte range required by that ABI;
// they do not establish an LLVM nonnull fact or extend an incoming object.
inline uint64_t writableByteExtent(llvm::Argument &argument,llvm::DIType *source) {
  using namespace llvm;
  const auto &layout=argument.getParent()->getParent()->getDataLayout();
  if(!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace() ||
      argument.hasByValAttr() || argument.hasInAllocaAttr() || argument.hasPreallocatedAttr())return 0;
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
  if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type || !pointer->getAnnotations().empty() ||
      pointer->getSizeInBits()!=layout.getPointerSizeInBits(0))return 0;
  uint64_t element=writableScalarExtent(argument,source);
  if(pointer->getBaseType() && !element)return 0; // No const, pointer or record authority.
  uint64_t extent=element;bool written=false;
  SmallVector<std::pair<Value *,int64_t>,16> pending{{&argument,0}};
  DenseMap<Value *,int64_t> seen;
  while(!pending.empty()) {
    auto [value,offset]=pending.pop_back_val();
    auto [old,inserted]=seen.try_emplace(value,offset);
    if(!inserted) {if(old->second!=offset)return 0;continue;}
    for(User *user:value->users()) {
      if(isa<DbgVariableIntrinsic>(user))continue;
      if(auto *gep=dyn_cast<GetElementPtrInst>(user)) {
        APInt next(layout.getIndexSizeInBits(0),offset,true);
        if(gep->getPointerOperand()!=value || gep->getPointerAddressSpace() ||
            !gep->accumulateConstantOffset(layout,next) || !next.isSignedIntN(64))return 0;
        pending.push_back({gep,next.getSExtValue()});continue;
      }
      if(auto *cast=dyn_cast<BitCastInst>(user)) {
        if(!cast->getType()->isPointerTy() || cast->getType()->getPointerAddressSpace())return 0;
        pending.push_back({cast,offset});continue;
      }
      if(auto *memory=dyn_cast<MemIntrinsic>(user)) {
        auto *length=dyn_cast<ConstantInt>(memory->getLength());
        auto *transfer=dyn_cast<MemTransferInst>(memory);
        bool write=memory->getDest()==value;
        if((!write && (!transfer || transfer->getSource()!=value)) || offset<0 ||
            !length || length->getValue().getActiveBits()>32)return 0;
        uint64_t bytes=length->getZExtValue();
        if(!bytes || uint64_t(offset)>UINT32_MAX-bytes)return 0;
        // Fixed scalar/void buffers carry bytes, not pointer capabilities.
        // Retain the original transfer/fill, overlap behavior and volatility.
        // The actual source initialization and both incoming object extents
        // remain stock verifier obligations; only destinations imply writes.
        extent=std::max(extent,uint64_t(offset)+bytes);written|=write;
        continue;
      }
      Value *address=nullptr;Type *type=nullptr;bool write=false;
      if(auto *load=dyn_cast<LoadInst>(user)) {address=load->getPointerOperand();type=load->getType();}
      else if(auto *store=dyn_cast<StoreInst>(user)) {address=store->getPointerOperand();type=store->getValueOperand()->getType();write=true;}
      else if(auto *rmw=dyn_cast<AtomicRMWInst>(user)) {address=rmw->getPointerOperand();type=rmw->getValOperand()->getType();write=true;}
      else if(auto *cmp=dyn_cast<AtomicCmpXchgInst>(user)) {address=cmp->getPointerOperand();type=cmp->getNewValOperand()->getType();write=true;}
      if(address!=value || !type || !type->isIntegerTy() || type->getIntegerBitWidth()>64 || offset<0)return 0;
      uint64_t width=layout.getTypeStoreSize(type).getFixedValue();
      // BTF array counts and reference sizes must remain representable. Stock
      // verification still checks every access and every caller's actual bytes.
      if(uint64_t(offset)>UINT32_MAX-width)return 0;
      extent=std::max(extent,uint64_t(offset)+width);written|=write;
    }
  }
  return written && extent && (!element || extent>element) ? extent : 0;
}
} // namespace ebpfos
