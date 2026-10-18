// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/DataLayout.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Operator.h"
#include "llvm/Transforms/Utils/Local.h"

namespace ebpfos {
// Read an initialized integer byte at its actual allocation offset. In
// particular, a zero aggregate does not establish the contents of padding,
// and a pointer's representation is not an integer initializer.
inline bool constantIntegerByte(llvm::Constant *value, uint64_t offset,
                                const llvm::DataLayout &layout, uint8_t &byte) {
  using namespace llvm;
  Type *type = value->getType();
  if (auto *integer = dyn_cast<ConstantInt>(value)) {
    unsigned bits = integer->getBitWidth();
    if (bits % 8 || offset >= bits / 8) return false;
    unsigned shift = 8 * (layout.isLittleEndian() ? offset : bits / 8 - offset - 1);
    byte = integer->getValue().extractBitsAsZExtValue(8, shift);
    return true;
  }
  if (isa<UndefValue>(value) || isa<PoisonValue>(value)) return false;
  if (auto *array = dyn_cast<ArrayType>(type)) {
    TypeSize stride = layout.getTypeAllocSize(array->getElementType());
    if (stride.isScalable() || !stride.getFixedValue()) return false;
    uint64_t index = offset / stride.getFixedValue();
    if (index >= array->getNumElements() || index > UINT32_MAX) return false;
    Constant *element = value->getAggregateElement(unsigned(index));
    return element && constantIntegerByte(element, offset % stride.getFixedValue(), layout, byte);
  }
  if (auto *record = dyn_cast<StructType>(type)) {
    if (record->isOpaque()) return false;
    const StructLayout *fields = layout.getStructLayout(record);
    if (offset >= fields->getSizeInBytes()) return false;
    unsigned index = fields->getElementContainingOffset(offset);
    Constant *element = value->getAggregateElement(index);
    return element && constantIntegerByte(element, offset - fields->getElementOffset(index), layout, byte);
  }
  return false;
}

// A fixed copy of known bytes needs no addressable source allocation. Keep
// every destination access and its exact bytes. This neither copies a Linux
// allocation into a map nor asserts anything about a pointer read or stored.
inline unsigned lowerConstantByteCopies(llvm::Function &function) {
  using namespace llvm;
  const DataLayout &layout = function.getParent()->getDataLayout();
  SmallVector<MemCpyInst *, 8> copies;
  for (Instruction &instruction : instructions(function))
    if (auto *copy = dyn_cast<MemCpyInst>(&instruction)) copies.push_back(copy);
  unsigned changed = 0;
  for (MemCpyInst *copy : copies) {
    auto *length = dyn_cast<ConstantInt>(copy->getLength());
    // Match transfers already handled inline by the BPF backend. Dynamic or
    // larger transfers retain the existing memory/loop lowering.
    if (!length || length->getValue().ugt(1024) || copy->isVolatile() ||
        copy->getSourceAddressSpace() || copy->getDestAddressSpace()) continue;
    uint64_t count = length->getZExtValue();
    APInt offset(64, 0);
    Value *base = copy->getSource();
    while (auto *gep = dyn_cast<GEPOperator>(base)) {
      if (gep->getPointerAddressSpace() || !gep->accumulateConstantOffset(layout, offset)) {
        base = nullptr; break;
      }
      base = gep->getPointerOperand();
    }
    auto *global = dyn_cast_or_null<GlobalVariable>(base);
    if (!global || !global->isConstant() || !global->hasDefinitiveInitializer() ||
        global->isThreadLocal() || global->getAddressSpace()) continue;
    TypeSize extent = layout.getTypeAllocSize(global->getValueType());
    if (extent.isScalable() || offset.isNegative() ||
        offset.getZExtValue() > extent.getFixedValue() ||
        count > extent.getFixedValue() - offset.getZExtValue()) continue;
    SmallVector<uint8_t, 64> bytes;
    for (uint64_t i = 0; i < count; ++i) {
      uint8_t byte;
      if (!constantIntegerByte(global->getInitializer(), offset.getZExtValue() + i, layout, byte)) break;
      bytes.push_back(byte);
    }
    if (bytes.size() != count) continue;
    IRBuilder<> builder(copy);
    builder.SetCurrentDebugLocation(copy->getDebugLoc());
    for (uint64_t i = 0; i < count;) {
      unsigned width = count - i >= 8 ? 8 : count - i >= 4 ? 4 : count - i >= 2 ? 2 : 1;
      uint64_t value = 0;
      for (unsigned j = 0; j < width; ++j)
        value |= uint64_t(bytes[i + j]) << (8 * (layout.isLittleEndian() ? j : width - j - 1));
      Value *address = builder.CreateGEP(builder.getInt8Ty(), copy->getDest(), builder.getInt64(i));
      auto *store = builder.CreateAlignedStore(builder.getIntN(width * 8, value), address,
          commonAlignment(copy->getDestAlign().valueOrOne(), i));
      for (unsigned kind : {LLVMContext::MD_alias_scope, LLVMContext::MD_noalias,
                            LLVMContext::MD_access_group})
        store->setMetadata(kind, copy->getMetadata(kind));
      i += width;
    }
    WeakTrackingVH address(copy->getSource());
    copy->eraseFromParent();
    if (auto *instruction = dyn_cast_or_null<Instruction>(address))
      RecursivelyDeleteTriviallyDeadInstructions(instruction);
    ++changed;
  }
  return changed;
}
} // namespace ebpfos
