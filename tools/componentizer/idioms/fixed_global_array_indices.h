// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/MapVector.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/Support/KnownBits.h"
#include "llvm/Support/MathExtras.h"
#include "llvm/TargetParser/Triple.h"

namespace ebpfos {
// A direct access based on this allocated array is defined only inside it.
// Refine the otherwise undefined index with an unsigned remainder of the
// actual extent, leaving every defined access and its ordering unchanged.
// Pointer escapes/further arithmetic and possibly wrapping GEPs do not supply
// this access-domain argument. No memory or pointer contract is introduced.
inline unsigned boundFixedGlobalArrayIndices(llvm::Function &function) {
  using namespace llvm;
  if (!Triple(function.getParent()->getTargetTriple()).isBPF()) return 0;
  const auto &layout = function.getParent()->getDataLayout();
  SmallVector<GetElementPtrInst *, 8> geps;
  for (Instruction &instruction : instructions(function))
    if (auto *gep = dyn_cast<GetElementPtrInst>(&instruction)) geps.push_back(gep);
  unsigned changed = 0;
  for (GetElementPtrInst *gep : geps) {
    auto *global = dyn_cast<GlobalVariable>(gep->getPointerOperand());
    auto *array = dyn_cast<ArrayType>(gep->getSourceElementType());
    if (!global || !global->hasDefinitiveInitializer() || global->isThreadLocal() ||
        global->getAddressSpace() || global->getValueType() != array || !array ||
        !array->getNumElements() || global->getSection().contains("percpu") ||
        gep->getNumIndices() < 2) continue;
    auto *zero = dyn_cast<ConstantInt>(gep->getOperand(1));
    Value *index = gep->getOperand(2);
    auto *integer = dyn_cast<IntegerType>(index->getType());
    Type *element = array->getElementType();
    if (!zero || !zero->isZero() || !integer || isa<Constant>(index) ||
        !element->isSized() || layout.getTypeAllocSize(element).isScalable()) continue;
    uint64_t stride = layout.getTypeAllocSize(element).getFixedValue();
    // A whole scalar cell keeps the existing access graph. An exact integer
    // field of a larger record may instead be read directly: its constant
    // displacement must stay wholly within one row of the actual allocation.
    bool fieldRead = gep->getNumIndices() > 2;
    Type *field = gep->getResultElementType();
    if (fieldRead) {
      if (layout.getIndexSizeInBits(0) != 64 ||
          !field->isIntegerTy() || field->getIntegerBitWidth() < 8 ||
          field->getIntegerBitWidth() > 64 ||
          !isPowerOf2_32(field->getIntegerBitWidth())) continue;
      MapVector<Value *, APInt> terms;
      APInt displacement(layout.getIndexSizeInBits(0), 0);
      if (!gep->collectOffset(layout, displacement.getBitWidth(), terms, displacement) ||
          terms.size() != 1 || terms.begin()->first != index ||
          terms.begin()->second != stride || displacement.isNegative() ||
          displacement.getZExtValue() >= stride ||
          layout.getTypeStoreSize(field) > stride - displacement.getZExtValue()) continue;
      for (unsigned i = 3; i < gep->getNumOperands(); ++i)
        if (!isa<ConstantInt>(gep->getOperand(i))) { field = nullptr; break; }
      if (!field) continue;
    }
    if (auto *record = dyn_cast<StructType>(element); record && !fieldRead) {
      if (record->getNumElements() != 1) continue;
      element = record->getElementType(0);
    }
    if (!stride || (!fieldRead && ((!element->isIntegerTy() && !element->isPointerTy()) ||
        stride > 8 || layout.getTypeStoreSize(element) != stride))) continue;
    unsigned width = integer->getBitWidth();
    unsigned pointerWidth = layout.getIndexSizeInBits(0);
    if (width > pointerWidth || width > 64 ||
        APInt(width, array->getNumElements()).getZExtValue() != array->getNumElements() ||
        APInt(width, array->getNumElements()).isNegative()) continue;
    // KnownBits rounds a non-power-of-two remainder's range up to its bit
    // mask. Recognize the exact divisor as well, so repeated runs are stable.
    if (auto *remainder = dyn_cast<BinaryOperator>(index);
        remainder && remainder->getOpcode() == Instruction::URem)
      if (auto *divisor = dyn_cast<ConstantInt>(remainder->getOperand(1));
          divisor && divisor->getZExtValue() <= array->getNumElements()) continue;
    if (computeKnownBits(index, layout, 0, nullptr, gep).getMaxValue().ult(
          APInt(width, array->getNumElements()))) continue;
    // Non-inbounds GEP arithmetic may wrap back into the same allocation.
    // The signed index range, scaling and displacement must not wrap; an
    // inbounds GEP already requires that for a defined executed access.
    unsigned significant = width - ComputeNumSignBits(index, layout, 0, nullptr, gep) + 1;
    if (!gep->isInBounds() && significant + Log2_64_Ceil(stride) >= pointerWidth) continue;
    SmallVector<Value *, 8> pending{gep};
    SmallPtrSet<Value *, 16> seen;
    bool accessed = false, supported = true;
    while (!pending.empty() && supported) {
      Value *value = pending.pop_back_val();
      if (!seen.insert(value).second) continue;
      for (Use &use : value->uses()) {
        User *user = use.getUser();
        if (auto *load = dyn_cast<LoadInst>(user); load &&
            &use == &load->getOperandUse(0) && !load->isAtomic() &&
            (load->getType()->isIntegerTy() || load->getType()->isPointerTy()) &&
            (fieldRead ? load->getType() == field :
             layout.getTypeStoreSize(load->getType()) == stride)) {
          accessed = true; continue;
        }
        if (fieldRead) { supported = false; break; }
        if (auto *store = dyn_cast<StoreInst>(user); store &&
            &use == &store->getOperandUse(1) && !store->isAtomic() &&
            (store->getValueOperand()->getType()->isIntegerTy() ||
             store->getValueOperand()->getType()->isPointerTy()) &&
            layout.getTypeStoreSize(store->getValueOperand()->getType()) == stride) {
          accessed = true; continue;
        }
        if (auto *select = dyn_cast<SelectInst>(user); select && select->getType()->isPointerTy()) {
          pending.push_back(select); continue;
        }
        if (auto *phi = dyn_cast<PHINode>(user); phi && phi->getType()->isPointerTy()) {
          pending.push_back(phi); continue;
        }
        supported = false; break;
      }
    }
    if (!supported || !accessed) continue;
    IRBuilder<> builder(gep); builder.SetCurrentDebugLocation(gep->getDebugLoc());
    gep->setOperand(2, builder.CreateURem(index, ConstantInt::get(integer,
        array->getNumElements()), "array.access.index"));
    errs() << "FIXED_ARRAY_INDEX " << function.getName() << " global=" << global->getName()
           << " elements=" << array->getNumElements() << '\n';
    ++changed;
  }
  return changed;
}
} // namespace ebpfos
