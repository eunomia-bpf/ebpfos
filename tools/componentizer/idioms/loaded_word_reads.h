// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "checked_pointer_reads.h"
#include "global_read_address_cells.h"

namespace ebpfos {
// A loaded integer field is already scalar, even when another use computes a
// lookup key or observes its tags. Close the decoded pointer's uses separately.
// Its origins must remain complete unannotated source words; this proves bits,
// not a pointee, allocation, reference, alignment or writable capability.
inline bool loadedWordReadAddress(llvm::IntToPtrInst &pointer) {
  using namespace llvm;
  const auto &layout=pointer.getModule()->getDataLayout();
  if(pointer.getAddressSpace() || layout.getPointerSizeInBits(0)!=64 ||
      layout.isNonIntegralAddressSpace(0))return false;
  SmallVector<Value *,16> pending{pointer.getOperand(0)};
  SmallPtrSet<Value *,32> seen;bool loaded=false;
  while(!pending.empty()) {
    auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
    if(!value->getType()->isIntegerTy() || value->getType()->getIntegerBitWidth()>64)return false;
    // A source integer displacement can have a narrower logical width.
    // Its arithmetic supplies bits only, independently of the loaded address.
    SmallVector<Argument *,4> numeric;
    if(sourceIntegerAddress(*value,numeric))continue;
    if(!value->getType()->isIntegerTy(64))return false;
    if(auto *argument=dyn_cast<Argument>(value)) {
      if(!integerReadSource(*argument))return false;
      continue;
    }
    if(auto *load=dyn_cast<LoadInst>(value)) {
      if(load->isAtomic() || load->getPointerAddressSpace())return false;
      if(!globalReadAddressCell(*load)) {
        int64_t offset=0;
        auto *argument=dyn_cast<Argument>(GetPointerBaseWithConstantOffset(
            load->getPointerOperand(),offset,layout));
        if(!argument || offset<0 || argument->getType()->getPointerAddressSpace() ||
            argument->hasByValAttr() ||
            argument->hasStructRetAttr() || argument->hasInAllocaAttr() ||
            argument->hasPreallocatedAttr())return false;
        auto *source=readCellType(scalarArgumentSource(*argument,true,false,true));
        auto *description=dyn_cast_or_null<DIDerivedType>(source);
        SmallPtrSet<DIType *,16> active;
        if(!description || description->getTag()!=dwarf::DW_TAG_pointer_type ||
            description->getSizeInBits()!=64 || description->getDWARFAddressSpace() ||
            !readonlySourcePointee(description->getBaseType()) ||
            !sourceReadAddressCell(description->getBaseType(),uint64_t(offset),false,active))return false;
      }
      loaded=true;continue;
    }
    if(auto *phi=dyn_cast<PHINode>(value)) {
      for(Value *input:phi->incoming_values())pending.push_back(input);
      continue;
    }
    if(auto *select=dyn_cast<SelectInst>(value)) {
      pending.push_back(select->getTrueValue());pending.push_back(select->getFalseValue());continue;
    }
    auto *binary=dyn_cast<BinaryOperator>(value);
    if(!binary || !readAddressWordStep(*binary,*binary->getOperand(0)))return false;
    pending.push_back(binary->getOperand(0));pending.push_back(binary->getOperand(1));
  }
  return loaded;
}
} // namespace ebpfos
