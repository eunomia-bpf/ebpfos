// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../../../tools/componentizer/idioms/bounded_writer_offsets.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/Operator.h"
#include "llvm/Support/KnownBits.h"
#include <optional>

namespace ebpfos {
// An array inside an immutable aggregate is not a separate allocation.
// Out-of-array indices can still address another field of the enclosing
// object, so initializer projection requires a proved source index range.
struct ConstantArrayFieldRead {
  llvm::Value *index;
  llvm::SmallVector<llvm::Constant *,32> values;
};
inline std::optional<ConstantArrayFieldRead>
constantArrayFieldRead(llvm::LoadInst &load) {
  using namespace llvm;
  if(load.isVolatile() || load.isAtomic() || load.getPointerAddressSpace() ||
      !(load.getType()->isIntegerTy() || (load.getType()->isPointerTy() &&
        !load.getType()->getPointerAddressSpace())))return std::nullopt;
  auto *address=dyn_cast<GEPOperator>(load.getPointerOperand());
  auto *global=address ? dyn_cast<GlobalVariable>(address->getPointerOperand()) : nullptr;
  auto *first=address && address->getNumIndices() ?
      dyn_cast<ConstantInt>(address->getOperand(1)) : nullptr;
  if(!global || !global->isConstant() || !global->hasDefinitiveInitializer() ||
      global->isThreadLocal() || global->getAddressSpace() || !first || !first->isZero() ||
      address->getSourceElementType()!=global->getValueType())return std::nullopt;
  const auto &layout=load.getModule()->getDataLayout();
  if(layout.getIndexSizeInBits(0)!=64 || layout.isNonIntegralAddressSpace(0))
    return std::nullopt;
  Type *type=global->getValueType();Constant *initial=global->getInitializer();
  ArrayType *rows=nullptr;Value *index=nullptr;
  SmallVector<ConstantInt *,8> members;
  bool prefix=false;
  for(unsigned i=2;i<address->getNumOperands();++i) {
    auto *fixed=dyn_cast<ConstantInt>(address->getOperand(i));
    auto *record=dyn_cast<StructType>(type);auto *array=dyn_cast<ArrayType>(type);
    uint64_t count=record && !record->isOpaque() ? record->getNumElements() :
        array ? array->getNumElements() : 0;
    if(!count)return std::nullopt;
    if(!fixed) {
      if(!prefix || !array || rows || count>32 ||
          !address->getOperand(i)->getType()->isIntegerTy() ||
          address->getOperand(i)->getType()->getIntegerBitWidth()>64)return std::nullopt;
      rows=array;index=address->getOperand(i);
    } else {
      if(fixed->getValue().getActiveBits()>32 || fixed->getZExtValue()>=count)
        return std::nullopt;
      if(rows)members.push_back(fixed);
      else {initial=initial->getAggregateElement(unsigned(fixed->getZExtValue()));prefix=true;}
    }
    if(!initial)return std::nullopt;
    type=record ? record->getElementType(unsigned(fixed->getZExtValue())) : array->getElementType();
  }
  if(!rows)return std::nullopt;
  auto known=computeKnownBits(index,layout,0,nullptr,&load);
  bool bounded=known.isNonNegative() &&
      known.getMaxValue().zextOrTrunc(64).ult(rows->getNumElements());
  if(!bounded) {
    auto range=writerIndexRange(index,load);
    if(range.isEmptySet() || range.isFullSet() || range.getSignedMin().isNegative() ||
        !range.getSignedMax().zextOrTrunc(64).ult(rows->getNumElements()))return std::nullopt;
  }
  ConstantArrayFieldRead result{index,{}};
  for(unsigned row=0;row<rows->getNumElements();++row) {
    Constant *value=initial->getAggregateElement(row);
    for(auto *member:members)
      value=value ? value->getAggregateElement(unsigned(member->getZExtValue())) : nullptr;
    // A row address may name its first scalar member without trailing zeroes.
    for(unsigned depth=0;value && value->getType()!=load.getType() && depth<16;++depth)
      value=value->getAggregateElement(0u);
    if(!value || value->getType()!=load.getType())return std::nullopt;
    result.values.push_back(value);
  }
  return result;
}
} // namespace ebpfos
