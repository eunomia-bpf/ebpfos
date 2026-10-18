// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "percpu_instance_expression.h"
#include <optional>
#include "llvm/ADT/MapVector.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Operator.h"
#include "llvm/IR/ValueHandle.h"
#include "llvm/Support/MathExtras.h"
#include "llvm/Support/KnownBits.h"
#include "llvm/Transforms/Utils/Local.h"

namespace ebpfos {
// A fixed scalar field of the actual array allocation, with a row address
// whose modular arithmetic cannot reach a different field.
struct FiniteGlobalRead {
  llvm::LoadInst *load;
  llvm::GlobalVariable *global;
  llvm::ArrayType *array;
  llvm::WeakTrackingVH index;
  uint64_t stride;
  llvm::SmallVector<llvm::Constant *, 4> members;
  llvm::AllocaInst *stack = nullptr;
};
inline std::optional<FiniteGlobalRead> finiteGlobalRead(llvm::LoadInst &read,
                                                     bool local = false,
                                                     bool pointerFields = false) {
  using namespace llvm;
  auto *load = &read;
  const auto &layout = load->getModule()->getDataLayout();
  // Pointer matching is opt-in for immutable initializer projection. Mutable
  // and stack read lowering keep their existing scalar-only access domain.
  bool pointer = pointerFields && load->getType()->isPointerTy() &&
      !load->getType()->getPointerAddressSpace() &&
      layout.getPointerSizeInBits(0)==64 && !layout.isNonIntegralAddressSpace(0);
  if (load->isVolatile() || load->isAtomic() || load->getPointerAddressSpace() ||
      (!load->getType()->isIntegerTy() && !pointer)) return std::nullopt;
  unsigned bits = pointer ? 64 : load->getType()->getIntegerBitWidth();
  if (bits < 8 || bits > 64 || !isPowerOf2_32(bits)) return std::nullopt;
  auto *address = dyn_cast<GEPOperator>(load->getPointerOperand());
  if (!address || address->getNumIndices() < 2) return std::nullopt;
  auto *global = dyn_cast<GlobalVariable>(address->getPointerOperand());
  auto *stack = local ? dyn_cast<AllocaInst>(address->getPointerOperand()) : nullptr;
  auto *array = stack ? dyn_cast<ArrayType>(stack->getAllocatedType()) :
      !local && global ? dyn_cast<ArrayType>(global->getValueType()) : nullptr;
  auto *first = dyn_cast<ConstantInt>(address->getOperand(1));
  Value *index = address->getOperand(2);
  Type *cell = address->getResultElementType();
  // An opaque pointer to a row can read its first scalar field without
  // spelling the trailing zero indices. Require that exact field type.
  for (unsigned depth = 0; depth < 16 && cell != load->getType(); ++depth) {
    if (auto *nested = dyn_cast<ArrayType>(cell)) {
      if (!nested->getNumElements()) break;
      cell = nested->getElementType();
    } else if (auto *record = dyn_cast<StructType>(cell)) {
      if (record->isOpaque() || !record->getNumElements()) break;
      cell = record->getElementType(0);
    } else break;
  }
  if (!array || cell != load->getType() ||
      address->getSourceElementType() != array || !first || !first->isZero() ||
      (local ? !stack || !stack->isStaticAlloca() ||
          !isa<ConstantInt>(stack->getArraySize()) ||
          !cast<ConstantInt>(stack->getArraySize())->isOne() :
          !global || !global->hasDefinitiveInitializer() || global->isThreadLocal()) ||
      address->getPointerAddressSpace() ||
      !array->getNumElements() || array->getNumElements() > 32 ||
      isa<Constant>(index) || !index->getType()->isIntegerTy() ||
      index->getType()->getIntegerBitWidth() > 64) return std::nullopt;
  auto width = layout.getTypeAllocSize(load->getType());
  auto stride = layout.getTypeAllocSize(array->getElementType());
  if (width.isScalable() || width.getFixedValue() != bits / 8 ||
      stride.isScalable() || !stride.getFixedValue()) return std::nullopt;
  SmallVector<Constant *, 4> members;
  bool fixedMembers = true;
  for (unsigned i = 3; i < address->getNumOperands(); ++i) {
    auto *member = dyn_cast<ConstantInt>(address->getOperand(i));
    if (!member) { fixedMembers = false; break; }
    members.push_back(member);
  }
  if (!fixedMembers) return std::nullopt;
  MapVector<Value *, APInt> terms;
  APInt offset(64, 0);
  if (!address->collectOffset(layout, 64, terms, offset) || terms.size() != 1 ||
      terms.begin()->first != index || terms.begin()->second != stride.getFixedValue() ||
      offset.getZExtValue() > stride.getFixedValue() ||
      width.getFixedValue() > stride.getFixedValue() - offset.getZExtValue()) return std::nullopt;
  auto known = computeKnownBits(index, layout, 0, nullptr, load);
  // A non-power-of-two record stride can wrap onto another field. Only
  // select rows when the complete unsigned byte offset cannot wrap.
  if (!isPowerOf2_64(stride.getFixedValue())) {
    APInt maximum = known.getMaxValue().zextOrTrunc(128);
    if (!known.isNonNegative() ||
        (maximum * stride.getFixedValue() + offset.zext(128)).getActiveBits() > 64)
      return std::nullopt;
  }
  return FiniteGlobalRead{load, global, array, index, stride.getFixedValue(), members, stack};
}
// Keep mutable array reads as real loads, with constant source addresses in
// separate blocks. Shared storage, writers and load metadata stay intact.
inline unsigned lowerFiniteArrayLoads(llvm::Function &function, bool local) {
  using namespace llvm;
  const auto &layout = function.getParent()->getDataLayout();
  // Keep the original CPU-selection expression until native storage binding
  // can check its actual template and read-only offset array. Expanding this
  // load into scalar table choices first loses that producer. This grants no
  // index, lifetime or pointer fact; the existing consumer still checks them.
  SmallPtrSet<LoadInst *,32> instanceOffsets;
  if(!local)if(auto *offsets=function.getParent()->getGlobalVariable("__per_cpu_offset",true))
    for(Instruction &instruction:instructions(function))
      if(auto *address=dyn_cast<IntToPtrInst>(&instruction))
        if(auto source=cpuInstanceExpression(*address,offsets)) {
          SmallVector<Value *,8> pending{source->offset};
          SmallPtrSet<Value *,32> seen;
          while(!pending.empty()) {
            Value *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
            if(auto *load=dyn_cast<LoadInst>(value))instanceOffsets.insert(load);
            else if(auto *phi=dyn_cast<PHINode>(value))
              for(Value *incoming:phi->incoming_values())pending.push_back(incoming);
            else if(auto *choice=dyn_cast<SelectInst>(value)) {
              pending.push_back(choice->getTrueValue());pending.push_back(choice->getFalseValue());
            }
          }
        }
  SmallVector<FiniteGlobalRead, 8> plans;
  for (Instruction &instruction : instructions(function)) {
    auto *load = dyn_cast<LoadInst>(&instruction);
    if(instanceOffsets.contains(load))continue;
    auto plan = load ? finiteGlobalRead(*load, local) : std::nullopt;
    if (!plan || (!local && plan->global->isConstant())) continue;
    auto known = computeKnownBits(plan->index, layout, 0, nullptr, load);
    if (!local && known.isNonNegative() &&
        known.getMaxValue().zextOrTrunc(64).ult(plan->array->getNumElements())) continue;
    plans.push_back(*plan);
  }
  for (const FiniteGlobalRead &plan : plans) {
    auto *load = plan.load;
    IRBuilder<> builder(load);
    builder.SetCurrentDebugLocation(load->getDebugLoc());
    // LLVM GEP sign-extends each index, then multiplies modulo the pointer
    // index width. Non-inbounds indices can wrap onto a defined source cell.
    Value *index = builder.CreateSExtOrTrunc(plan.index, builder.getInt64Ty());
    if (isPowerOf2_64(plan.stride))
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
      SmallVector<Constant *, 8> indices{builder.getInt64(0), builder.getInt64(i)};
      indices.append(plan.members);
      builder.SetInsertPoint(cell);
      Value *allocation = plan.stack ? static_cast<Value *>(plan.stack) : plan.global;
      SmallVector<Value *, 8> field(indices.begin(), indices.end());
      read->setOperand(0, builder.CreateGEP(plan.array, allocation, field));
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
inline unsigned lowerFiniteGlobalLoads(llvm::Function &function) {
  return lowerFiniteArrayLoads(function, false);
}
// LLVM can select OR(frame-address, scaled-index) for an aligned stack
// array, even with an already bounded index. Stock BPF forbids pointer OR.
// Keep the original selected load in its own constant-address block instead;
// never speculate reads of other, potentially uninitialized stack cells.
inline unsigned lowerFiniteStackLoads(llvm::Function &function) {
  return lowerFiniteArrayLoads(function, true);
}
}
