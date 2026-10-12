// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/MapVector.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/ConstantRange.h"
#include "llvm/IR/GlobalVariable.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Operator.h"
#include "llvm/Support/KnownBits.h"
#include <optional>

namespace x86_effects {
// Loaded/formal pointers keep their actual verifier type. Peel constant field
// displacements into the payload. At a variable GEP, retain the complete source
// pointer expression as the operand: ordinary verifier pointer arithmetic and
// this_cpu_ptr must still establish a valid template root. Binding an operation
// does not prove that expression non-null, in bounds or rooted at an object.
struct CpuPointerOperand { llvm::Value *root; uint64_t offset; };
inline std::optional<CpuPointerOperand> cpuPointerOperand(llvm::Value *address,
    const llvm::DataLayout &layout) {
  using namespace llvm;
  if (!address->getType()->isPointerTy() ||
      address->getType()->getPointerAddressSpace() ||
      layout.getIndexSizeInBits(0)!=64) return {};
  APInt offset(64,0);Value *base=address->stripPointerCasts();
  while (auto *gep=dyn_cast<GEPOperator>(base)) {
    APInt part(64,0);
    if (!gep->accumulateConstantOffset(layout,part))break;
    bool overflow=false;offset=offset.sadd_ov(part,overflow);
    if (overflow)return {};
    base=gep->getPointerOperand()->stripPointerCasts();
  }
  // Global operands still require the existing matching-image binding. A
  // numeric cast is not a template producer, even when its bits are nonzero.
  Value *origin=base;
  while (auto *gep=dyn_cast<GEPOperator>(origin))
    origin=gep->getPointerOperand()->stripPointerCasts();
  if (origin->getType()->getPointerAddressSpace() ||
      isa<Constant>(origin) || isa<IntToPtrInst>(origin) ||
      offset.isNegative() || offset.getActiveBits()>24)return {};
  return CpuPointerOperand{base,offset.getZExtValue()};
}

// Keep the source GEP arithmetic, including signed indices. Its complete
// range must stay in one template object before selecting a CPU instance.
struct CpuFieldAddress {
  llvm::GlobalVariable *global=nullptr;
  llvm::APInt constant{64,0};
  llvm::MapVector<llvm::Value *,llvm::APInt> indices;
  uint64_t first=0,last=0;
};
inline std::optional<CpuFieldAddress> cpuFieldAddress(llvm::Value *address,
    uint64_t bytes,const llvm::DataLayout &layout) {
  using namespace llvm;
  if (!address->getType()->isPointerTy() ||
      address->getType()->getPointerAddressSpace() ||
      layout.getIndexSizeInBits(0)!=64 || !bytes) return {};
  CpuFieldAddress result;
  Value *base=address->stripPointerCasts();
  while (auto *gep=dyn_cast<GEPOperator>(base)) {
    MapVector<Value *,APInt> terms;APInt constant(64,0);
    if (!gep->collectOffset(layout,64,terms,constant)) return {};
    result.constant+=constant;
    for (auto &[index,scale]:terms) {
      if (!index->getType()->isIntegerTy() ||
          index->getType()->getIntegerBitWidth()>64) return {};
      auto [it,added]=result.indices.insert({index,scale});
      if (!added) it->second+=scale;
    }
    base=gep->getPointerOperand()->stripPointerCasts();
  }
  result.global=dyn_cast<GlobalVariable>(base);
  if (!result.global || !result.global->getValueType()->isSized() ||
      layout.getTypeAllocSize(result.global->getValueType()).isScalable()) return {};
  APInt low=result.constant.sext(128),high=low;
  for (auto &[index,scale]:result.indices) {
    auto range=computeConstantRange(index,true).intersectWith(
        ConstantRange::fromKnownBits(computeKnownBits(index,layout),true),ConstantRange::Signed);
    if (range.isEmptySet()) return {};
    APInt coefficient=scale.sext(128);
    APInt minimum=range.getSignedMin().sextOrTrunc(128);
    APInt maximum=range.getSignedMax().sextOrTrunc(128);
    if (coefficient.isNegative()) std::swap(minimum,maximum);
    bool overflow=false;
    APInt first=coefficient.smul_ov(minimum,overflow);if (overflow) return {};
    APInt last=coefficient.smul_ov(maximum,overflow);if (overflow) return {};
    low=low.sadd_ov(first,overflow);if (overflow) return {};
    high=high.sadd_ov(last,overflow);if (overflow) return {};
  }
  uint64_t size=layout.getTypeAllocSize(result.global->getValueType());
  if (low.isNegative() || high.isNegative() || low.getActiveBits()>64 ||
      high.getActiveBits()>64 || high.getZExtValue()>size ||
      bytes>size-high.getZExtValue()) return {};
  result.first=low.getZExtValue();result.last=high.getZExtValue();return result;
}
} // namespace x86_effects
