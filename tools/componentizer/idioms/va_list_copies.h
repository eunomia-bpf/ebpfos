// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/TargetParser/Triple.h"

namespace ebpfos {
// Copy the original native va_list fields with their original widths and ABI.
inline unsigned lowerVaListCopies(llvm::Module &module,
                                  llvm::SmallPtrSetImpl<llvm::Function *> &changed) {
  using namespace llvm;
  if (!Triple(module.getTargetTriple()).isBPF() ||
      module.getDataLayout().getPointerSizeInBits(0) != 64) return 0;
  auto listStorage = [](Type *type) {
    if (auto *array = dyn_cast<ArrayType>(type)) {
      if (array->getNumElements() != 1) return false;
      type = array->getElementType();
    }
    auto *record = dyn_cast<StructType>(type);
    if (!record || !record->hasName()) return false;
    StringRef name = record->getName();
    bool nativeName = name == "struct.__va_list_tag";
    if (name.consume_front("struct.__va_list_tag."))
      nativeName = !name.empty() && llvm::all_of(name, [](char c) { return c >= '0' && c <= '9'; });
    return nativeName &&
        record->getNumElements() == 4 && record->getElementType(0)->isIntegerTy(32) &&
        record->getElementType(1)->isIntegerTy(32) && record->getElementType(2)->isPointerTy() &&
        record->getElementType(3)->isPointerTy() &&
        record->getElementType(2)->getPointerAddressSpace() == 0 &&
        record->getElementType(3)->getPointerAddressSpace() == 0;
  };
  SmallVector<MemCpyInst *> copies;
  for (Function &function : module) for (Instruction &instruction : instructions(function))
    if (auto *copy = dyn_cast<MemCpyInst>(&instruction)) {
      auto *bytes = dyn_cast<ConstantInt>(copy->getLength());
      auto *destination = dyn_cast<AllocaInst>(copy->getDest()->stripPointerCasts());
      if (!destination) destination = dyn_cast<AllocaInst>(getUnderlyingObject(copy->getDest()));
      // Only the whole native list, not a subobject, volatile copy, or another
      // record of coincidentally equal size. Source and destination alignment
      // belong to the existing memcpy contract.
      int64_t offset = 0;
      Value *base = GetPointerBaseWithConstantOffset(copy->getDest(), offset, module.getDataLayout());
      if (bytes && bytes->equalsInt(24) && !copy->isVolatile() && destination &&
          base == destination && !offset && listStorage(destination->getAllocatedType())) copies.push_back(copy);
    }
  for (MemCpyInst *copy : copies) {
    changed.insert(copy->getFunction());
    IRBuilder<> builder(copy); builder.SetCurrentDebugLocation(copy->getDebugLoc());
    Value *values[4];
    const unsigned offsets[] = {0, 4, 8, 16};
    for (unsigned i = 0; i < 4; ++i) {
      auto *type = i < 2 ? static_cast<Type *>(builder.getInt32Ty()) : builder.getPtrTy();
      values[i] = builder.CreateAlignedLoad(type,
          builder.CreateConstGEP1_64(builder.getInt8Ty(), copy->getSource(), offsets[i]),
          commonAlignment(copy->getSourceAlign().valueOrOne(), offsets[i]));
    }
    for (unsigned i = 0; i < 4; ++i)
      builder.CreateAlignedStore(values[i],
          builder.CreateConstGEP1_64(builder.getInt8Ty(), copy->getDest(), offsets[i]),
          commonAlignment(copy->getDestAlign().valueOrOne(), offsets[i]));
    copy->eraseFromParent();
  }
  if (!copies.empty()) errs() << "bpf_va_list_copies lowered=" << copies.size() << '\n';
  return copies.size();
}
}
