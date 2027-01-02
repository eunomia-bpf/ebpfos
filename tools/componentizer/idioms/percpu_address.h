// SPDX-License-Identifier: GPL-2.0-only OR MIT
#pragma once
#include "llvm/ADT/MapVector.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/ConstantRange.h"
#include "llvm/IR/GlobalVariable.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Operator.h"
#include "llvm/Support/KnownBits.h"
#include <optional>

namespace x86_effects {
inline unsigned cpuAreaNumber(llvm::GlobalVariable &source,unsigned operand) {
  auto *node=source.getMetadata("ebpfos.percpu.area");
  auto *value=node && node->getNumOperands()==4 && operand<4 ?
      llvm::mdconst::dyn_extract<llvm::ConstantInt>(node->getOperand(operand)):nullptr;
  return value && value->getType()->isIntegerTy(32) ? value->getZExtValue():0;
}
inline bool cpuAreaSymbolic(llvm::GlobalVariable &source) {
  auto *node=source.getMetadata("ebpfos.percpu.area");
  return node && node->getNumOperands()==4 &&
      llvm::isa<llvm::MDString>(node->getOperand(2));
}
inline bool cpuAreaBound(llvm::GlobalVariable &source) {
  return cpuAreaSymbolic(source) ||
      (cpuAreaNumber(source,0) && cpuAreaNumber(source,1) && cpuAreaNumber(source,3));
}

// Recover the same source coordinate when LLVM merges calls and drops their
// unknown metadata. These attributes describe linking only, not permissions.
inline llvm::MDNode *cpuEffectSource(llvm::CallInst &call) {
  using namespace llvm;
  if (auto *source=call.getMetadata("ebpfos.koperation.percpu-source"))return source;
  auto name=call.getFnAttr("ebpfos.koperation.percpu-source.name");
  auto addend=call.getFnAttr("ebpfos.koperation.percpu-source.offset");
  uint64_t offset;
  if (!name.isStringAttribute() || !addend.isStringAttribute() ||
      addend.getValueAsString().getAsInteger(10,offset))return nullptr;
  auto &context=call.getContext();
  return MDNode::get(context,{MDString::get(context,name.getValueAsString()),
      ConstantAsMetadata::get(ConstantInt::get(Type::getInt64Ty(context),offset))});
}

// An integer link coordinate, never storage or a runtime lookup. LLVM keeps
// the source symbol and every in-object addend/index in constant expressions.
// Census substitutes the current image's displacement before ELF emission.
inline llvm::Constant *cpuAreaDisplacement(llvm::GlobalVariable &source) {
  using namespace llvm;
  auto &context=source.getContext();
  if (!cpuAreaSymbolic(source))
    return ConstantInt::get(Type::getInt64Ty(context),cpuAreaNumber(source,2));
  auto &module=*source.getParent();
  std::string name=("__ebpfos_percpu_coordinate."+source.getName()).str();
  auto *coordinate=module.getGlobalVariable(name,true);
  if (!coordinate) {
    // An unresolved integer can be zero. Strong object linkage would let
    // LLVM fold that case away before the image supplies its coordinate.
    coordinate=new GlobalVariable(module,Type::getInt8Ty(context),false,
        GlobalValue::ExternalWeakLinkage,nullptr,name);
    coordinate->setSection(".ksyms");
    coordinate->setMetadata("ebpfos.koperation.percpu-source",MDNode::get(context,{
        MDString::get(context,source.getName()),
        ConstantAsMetadata::get(ConstantInt::get(Type::getInt64Ty(context),0))}));
  }
  return ConstantExpr::getPtrToInt(coordinate,Type::getInt64Ty(context));
}

// Loaded/formal pointers keep their actual verifier type. Peel constant field
// displacements into the payload. At a variable GEP, retain the complete source
// pointer expression as the operand: ordinary verifier pointer arithmetic and
// this_cpu_ptr must still establish a valid template root. Binding an operation
// does not prove that expression non-null, in bounds or rooted at an object.
struct CpuPointerOperand {
  llvm::Value *root;
  uint64_t offset;
  llvm::GlobalVariable *source=nullptr;
};
inline std::optional<CpuPointerOperand> cpuPointerOperand(llvm::Value *address,
    const llvm::DataLayout &layout,bool boundGlobals=false) {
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
  // Indexed global operands need the original matching-image area binding.
  // The later template-address lowering replaces their source variable with
  // that area's address plus its original symbol offset. Keep every index;
  // neither the binding nor a source array declaration proves its bounds.
  // A numeric cast is not a template producer, even with nonzero bits.
  Value *origin=base;
  while (auto *gep=dyn_cast<GEPOperator>(origin))
    origin=gep->getPointerOperand()->stripPointerCasts();
  auto *global=dyn_cast<GlobalVariable>(origin);
  if (global) {
    if (!boundGlobals || !cpuAreaBound(*global) || !global->getMetadata("ebpfos.percpu.symbol") ||
        global->isConstant() || global->isThreadLocal() ||
        !global->getValueType()->isSized())return {};
    auto size=layout.getTypeAllocSize(global->getValueType());
    unsigned start=cpuAreaNumber(*global,2),extent=cpuAreaNumber(*global,3);
    if (size.isScalable() || (!cpuAreaSymbolic(*global) &&
        (start>extent || size.getFixedValue()>extent-start)))return {};
  }
  if (origin->getType()->getPointerAddressSpace() ||
      (isa<Constant>(origin) && !global) || isa<IntToPtrInst>(origin) ||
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
