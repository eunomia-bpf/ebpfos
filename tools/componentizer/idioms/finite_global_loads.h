// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Operator.h"
#include "llvm/IR/ValueHandle.h"
#include "llvm/Support/MathExtras.h"
#include "llvm/Support/KnownBits.h"
#include "llvm/Transforms/Utils/Local.h"

namespace ebpfos {
// Keep mutable array reads as real loads, with constant source addresses in
// separate blocks. This changes neither shared storage nor its writers and
// introduces no pointer contract. Only complete cells of the actual global
// allocation participate; casts, partial reads and pointer cells stay intact.
inline unsigned lowerFiniteGlobalLoads(llvm::Function &function) {
  using namespace llvm;
  const auto &layout = function.getParent()->getDataLayout();
  struct Plan { LoadInst *load; GlobalVariable *global; ArrayType *array;
                WeakTrackingVH index; uint64_t stride; };
  SmallVector<Plan, 8> plans;
  for (Instruction &instruction : instructions(function)) {
    auto *load = dyn_cast<LoadInst>(&instruction);
    if (!load || load->isVolatile() || load->isAtomic() ||
        load->getPointerAddressSpace() || !load->getType()->isIntegerTy()) continue;
    unsigned bits = load->getType()->getIntegerBitWidth();
    if (bits < 8 || bits > 64 || !isPowerOf2_32(bits)) continue;
    auto *address = dyn_cast<GEPOperator>(load->getPointerOperand());
    if (!address || address->getNumIndices() != 2) continue;
    auto *global = dyn_cast<GlobalVariable>(address->getPointerOperand());
    auto *array = global ? dyn_cast<ArrayType>(global->getValueType()) : nullptr;
    auto *first = dyn_cast<ConstantInt>(address->getOperand(1));
    Value *index = address->getOperand(2);
    if (!array || array->getElementType() != load->getType() ||
        address->getSourceElementType() != array || !first || !first->isZero() ||
        global->isConstant() || !global->hasDefinitiveInitializer() ||
        global->isThreadLocal() || global->getAddressSpace() ||
        !array->getNumElements() || array->getNumElements() > 32 ||
        isa<Constant>(index) || !index->getType()->isIntegerTy() ||
        index->getType()->getIntegerBitWidth() > 64) continue;
    auto stride = layout.getTypeAllocSize(load->getType());
    if (stride.isScalable() || stride.getFixedValue() != bits / 8) continue;
    auto known = computeKnownBits(index, layout, 0, nullptr, load);
    if (known.isNonNegative() &&
        known.getMaxValue().zextOrTrunc(64).ult(array->getNumElements())) continue;
    plans.push_back({load, global, array, index, stride.getFixedValue()});
  }
  for (const Plan &plan : plans) {
    auto *load = plan.load;
    IRBuilder<> builder(load);
    builder.SetCurrentDebugLocation(load->getDebugLoc());
    // LLVM GEP sign-extends each index, then multiplies modulo the pointer
    // index width. Non-inbounds indices can wrap onto a defined source cell.
    Value *index = builder.CreateSExtOrTrunc(plan.index, builder.getInt64Ty());
    index = builder.CreateAnd(index, ConstantInt::get(function.getContext(),
        APInt::getLowBitsSet(64, 64 - Log2_64(plan.stride))), "array.cell.index");
    BasicBlock *before = load->getParent();
    BasicBlock *after = before->splitBasicBlock(load, "array.read.result");
    before->getTerminator()->eraseFromParent();
    auto *phi = PHINode::Create(load->getType(), plan.array->getNumElements(),
        "array.read.value", &*after->begin());
    phi->setDebugLoc(load->getDebugLoc());
    auto *zero = BasicBlock::Create(function.getContext(), "array.read.cell", &function, after);
    builder.SetInsertPoint(before);
    auto *dispatch = builder.CreateSwitch(index, zero, plan.array->getNumElements() - 1);
    for (unsigned i = 0; i < plan.array->getNumElements(); ++i) {
      auto *cell = i ? BasicBlock::Create(function.getContext(), "array.read.cell", &function, after) : zero;
      if (i) dispatch->addCase(builder.getInt64(i), cell);
      auto *read = cast<LoadInst>(load->clone());
      read->setOperand(0, ConstantExpr::getGetElementPtr(plan.array, plan.global,
          ArrayRef<Constant *>{builder.getInt64(0), builder.getInt64(i)}));
      builder.SetInsertPoint(cell);
      builder.Insert(read, "array.read");
      builder.CreateBr(after);
      phi->addIncoming(read, cell);
    }
    // Out-of-allocation source loads are undefined. The default reads an
    // existing cell; every defined source address retains its exact load.
    auto *oldAddress = dyn_cast<Instruction>(load->getPointerOperand());
    load->replaceAllUsesWith(phi);
    load->eraseFromParent();
    if (oldAddress) RecursivelyDeleteTriviallyDeadInstructions(oldAddress);
  }
  return plans.size();
}
}
