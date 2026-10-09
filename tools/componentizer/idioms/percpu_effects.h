// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "percpu_address.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/ADT/STLExtras.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Operator.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"

namespace x86_effects {
using namespace llvm;
enum class CpuAccess { Read, Write, LockedRmw, LocalRmw };

inline unsigned cpuInstances(const Module &module) {
  if (auto *table = module.getNamedMetadata("ebpfos.cpu.instances")) {
    if (table->getNumOperands() == 1 && table->getOperand(0)->getNumOperands() == 1)
      if (auto *count = mdconst::dyn_extract<ConstantInt>(table->getOperand(0)->getOperand(0)))
        return count->getZExtValue();
    return 0;
  }
  // A source definition is useful to standalone instruction-family tests.
  if (auto *offsets = module.getGlobalVariable("__per_cpu_offset", true))
    if (auto *array = dyn_cast<ArrayType>(offsets->getValueType()))
      if (array->getElementType()->isIntegerTy(64)) return array->getNumElements();
  return 0;
}

inline bool pointerBytes(Type *type, uint64_t offset, uint64_t bytes,
                         const DataLayout &layout) {
  if (!type->isSized()) return true;
  if (type->isPointerTy()) return true;
  if (auto *vector = dyn_cast<VectorType>(type))
    return pointerBytes(vector->getElementType(), 0,
                        layout.getTypeAllocSize(vector->getElementType()), layout);
  if (auto *record = dyn_cast<StructType>(type)) {
    auto *fields = layout.getStructLayout(record);
    for (unsigned i = 0; i < record->getNumElements(); ++i) {
      uint64_t start = fields->getElementOffset(i);
      uint64_t size = layout.getTypeAllocSize(record->getElementType(i));
      if (offset < start + size && start < offset + bytes &&
          pointerBytes(record->getElementType(i), offset > start ? offset-start : 0,
                       std::min(bytes, start+size-offset), layout)) return true;
    }
  } else if (auto *array = dyn_cast<ArrayType>(type)) {
    uint64_t stride = layout.getTypeAllocSize(array->getElementType());
    if (!stride) return false;
    for (uint64_t n = offset / stride; n <= (offset+bytes-1) / stride; ++n) {
      uint64_t start = std::max(offset, n * stride);
      uint64_t end = std::min(offset + bytes, (n + 1) * stride);
      if (pointerBytes(array->getElementType(), start - n * stride,
                       end - start, layout)) return true;
    }
  }
  return false;
}

// The end-state producer must name the original Linux per-CPU section with
// stock pointer provenance. PTR-to-DATASEC is rejected by the pinned stock
// BTF loader (tests/percpu-section-base); no instance-array substitute exists.
// A null C++ result leaves the original GS instruction unresolved, rather
// than inserting a runtime NULL or fabricating a memory capability.
inline Value *cpuStorageAddress(IRBuilder<> &, Value *, unsigned, CpuAccess) {
  return nullptr;
}
} // namespace x86_effects
