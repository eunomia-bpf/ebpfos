// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Analysis/ConstantFolding.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/Transforms/Utils/Local.h"
#include <algorithm>

namespace ebpfos::native_set {
// Fold known bytes from an immutable definition into the original copy.
// No source address is substituted or compared, and the destination retains
// its original bounds and write obligations. Mutable/interposable storage,
// pointer relocations and indeterminate bytes stay untouched.
inline unsigned foldConstantCopies(llvm::Module &module) {
  using namespace llvm;
  SmallVector<MemCpyInst *,16> copies;
  for(auto &function:module)for(auto &block:function)for(auto &instruction:block)
    if(auto *copy=dyn_cast<MemCpyInst>(&instruction))copies.push_back(copy);
  unsigned lowered=0;
  for(auto *copy:copies) {
    auto *global=dyn_cast<GlobalVariable>(getUnderlyingObject(copy->getRawSource()));
    auto *length=dyn_cast<ConstantInt>(copy->getLength());
    if(copy->isVolatile() || !global || !global->isConstant() ||
        !global->hasDefinitiveInitializer() || global->isExternallyInitialized() ||
        !length || length->getValue().getActiveBits()>64)continue;
    uint64_t bytes=length->getZExtValue();
    auto extent=module.getDataLayout().getTypeAllocSize(global->getValueType());
    int64_t start=0;
    if(extent.isScalable() ||
        GetPointerBaseWithConstantOffset(copy->getRawSource(),start,module.getDataLayout())!=global || start<0 ||
        uint64_t(start)>extent.getFixedValue() || bytes>extent.getFixedValue()-uint64_t(start))continue;
    struct Piece { uint64_t offset;ConstantInt *value; };
    SmallVector<Piece,8> pieces;
    for(uint64_t offset=0;offset<bytes;) {
      unsigned width=unsigned(std::min<uint64_t>(8,bytes-offset));
      auto *address=ConstantExpr::getGetElementPtr(Type::getInt8Ty(module.getContext()),
          global,ConstantInt::get(Type::getInt64Ty(module.getContext()),uint64_t(start)+offset));
      auto *type=IntegerType::get(module.getContext(),width*8);
      auto *bits=dyn_cast_or_null<ConstantInt>(ConstantFoldLoadFromConstPtr(address,type,module.getDataLayout()));
      if(!bits){pieces.clear();break;}
      pieces.push_back({offset,bits});offset+=width;
    }
    if(bytes && pieces.empty())continue;
    IRBuilder<> builder(copy);
    for(auto piece:pieces) {
      auto *where=builder.CreateConstGEP1_64(builder.getInt8Ty(),copy->getRawDest(),piece.offset);
      auto *store=builder.CreateStore(piece.value,where);
      store->setAlignment(commonAlignment(copy->getDestAlign().valueOrOne(),piece.offset));
    }
    auto *sourceAddress=dyn_cast<Instruction>(copy->getRawSource());
    copy->eraseFromParent();
    if(sourceAddress)RecursivelyDeleteTriviallyDeadInstructions(sourceAddress);
    ++lowered;
  }
  return lowered;
}
} // namespace ebpfos::native_set
