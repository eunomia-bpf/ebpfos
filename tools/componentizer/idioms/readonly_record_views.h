// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/InstIterator.h"

namespace ebpfos {
// Detection alone is not a read contract: consumers also prove the complete
// address-use graph contains only scalar reads.
// A source member pointer can reach an enclosing record through container_of;
// its native BTF member extent cannot describe that view. This detects an
// incompatible extent, without inferring trust or an enclosing allocation.
inline bool readonlyViewOutsidePointee(llvm::Value &root, llvm::Function &function, uint64_t bytes) {
  const auto &layout=function.getParent()->getDataLayout();
  for (llvm::Instruction &instruction:llvm::instructions(function)) {
    llvm::Value *address=nullptr;uint64_t width=0;
    if (auto *load=llvm::dyn_cast<llvm::LoadInst>(&instruction)) {
      address=load->getPointerOperand();
      auto size=layout.getTypeStoreSize(load->getType());
      if(size.isScalable())continue;
      width=size.getFixedValue();
    } else if (auto *gep=llvm::dyn_cast<llvm::GetElementPtrInst>(&instruction))
      address=gep;
    if (!address)continue;
    int64_t offset=0;
    if (llvm::GetPointerBaseWithConstantOffset(address,offset,layout)!=&root)continue;
    if (offset<0 || uint64_t(offset)>bytes || width>bytes-uint64_t(offset))return true;
  }
  return false;
}
inline bool readonlyViewOutsidePointee(llvm::Argument &argument, uint64_t bytes) {
  return readonlyViewOutsidePointee(argument,*argument.getParent(),bytes);
}
}
