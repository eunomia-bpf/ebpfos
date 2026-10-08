// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "writable_source_record_arguments.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"

namespace ebpfos {
// LLVM may combine adjacent C scalar fields into one ordinary integer access.
// Expose those fields again before deriving the bounded memory ABI. This
// changes no layout or pointer authority. Volatile and atomic accesses retain
// their indivisible operation; padding and pointer representations are excluded.
inline unsigned splitCoalescedScalarAccesses(llvm::Module &module) {
  using namespace llvm;
  const auto &layout=module.getDataLayout();
  SmallVector<Instruction *,16> work;
  for(Function &function:module)
    for(Instruction &instruction:instructions(function)) {
      Value *address=nullptr;Type *valueType=nullptr;
      if(auto *load=dyn_cast<LoadInst>(&instruction)) {
        if(load->isVolatile() || load->isAtomic())continue;
        address=load->getPointerOperand();valueType=load->getType();
      } else if(auto *store=dyn_cast<StoreInst>(&instruction)) {
        if(store->isVolatile() || store->isAtomic())continue;
        address=store->getPointerOperand();valueType=store->getValueOperand()->getType();
      }
      if(!address || !valueType->isIntegerTy() ||
          valueType->getIntegerBitWidth()%8 || valueType->getIntegerBitWidth()>64 ||
          cast<PointerType>(address->getType())->getAddressSpace())continue;
      int64_t offset=0;
      auto *argument=dyn_cast<Argument>(GetPointerBaseWithConstantOffset(address,offset,layout));
      if(!argument || offset<0 || argument->hasByValAttr() || argument->hasInAllocaAttr() ||
          argument->hasPreallocatedAttr())continue;
      auto *pointer=dyn_cast_or_null<DIDerivedType>(mutableStorageType(scalarArgumentSource(*argument)));
      if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
          !pointer->getAnnotations().empty() ||
          pointer->getSizeInBits()!=layout.getPointerSizeInBits(0))continue;
      auto *record=dyn_cast_or_null<DICompositeType>(mutableStorageType(pointer->getBaseType()));
      if(!record || record->getTag()!=dwarf::DW_TAG_structure_type || record->isForwardDecl() ||
          !record->getAnnotations().empty())continue;
      unsigned bytes=valueType->getIntegerBitWidth()/8;
      if(scalarSourceSpan(record,offset,bytes))continue;
      bool covered=true;
      for(unsigned n=0;n<bytes;++n)covered &= scalarSourceSpan(record,uint64_t(offset)+n,1);
      if(covered)work.push_back(&instruction);
    }
  for(Instruction *instruction:work) {
    auto *load=dyn_cast<LoadInst>(instruction);
    auto *store=dyn_cast<StoreInst>(instruction);
    Value *address=load ? load->getPointerOperand() : store->getPointerOperand();
    Type *type=load ? load->getType() : store->getValueOperand()->getType();
    unsigned bytes=type->getIntegerBitWidth()/8;
    IRBuilder<> builder(instruction);builder.SetCurrentDebugLocation(instruction->getDebugLoc());
    // A store of undef chooses one whole value, not unrelated choices per byte.
    Value *value=load ? ConstantInt::get(type,0) : builder.CreateFreeze(store->getValueOperand());
    Align alignment=load ? load->getAlign() : store->getAlign();
    for(unsigned n=0;n<bytes;++n) {
      Value *byteAddress=builder.CreateGEP(builder.getInt8Ty(),address,builder.getInt64(n));
      unsigned shift=(layout.isLittleEndian() ? n : bytes-1-n)*8;
      if(load) {
        auto *byte=builder.CreateAlignedLoad(builder.getInt8Ty(),byteAddress,commonAlignment(alignment,n));
        value=builder.CreateOr(value,builder.CreateShl(builder.CreateZExt(byte,type),shift));
      } else {
        Value *byte=builder.CreateTrunc(builder.CreateLShr(value,shift),builder.getInt8Ty());
        builder.CreateAlignedStore(byte,byteAddress,commonAlignment(alignment,n));
      }
    }
    if(load)load->replaceAllUsesWith(value);
    instruction->eraseFromParent();
  }
  return work.size();
}
} // namespace ebpfos
