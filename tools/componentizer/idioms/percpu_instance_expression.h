// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/GlobalVariable.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Operator.h"
#include "llvm/Support/KnownBits.h"
#include <optional>

namespace ebpfos {
// Recognize Linux's source CPU-instance expression without changing it.
// Its consumers must independently bind the offset array and template to
// matching native storage. This shape supplies no pointer or index proof.
struct CpuInstanceExpression { llvm::Value *templateAddress,*cpu; };
inline std::optional<CpuInstanceExpression> cpuInstanceExpression(
    llvm::IntToPtrInst &address,llvm::GlobalVariable *offsets) {
  using namespace llvm;
  if(!offsets || address.getType()->getPointerAddressSpace())return {};
  auto *sum=dyn_cast<BinaryOperator>(address.getOperand(0));
  if(!sum || sum->getOpcode()!=Instruction::Add || !sum->getType()->isIntegerTy(64))return {};
  LoadInst *load=nullptr;Value *templateAddress=nullptr;
  for(unsigned side=0;side<2;++side) {
    auto *candidate=dyn_cast<LoadInst>(sum->getOperand(side));
    auto *cast=dyn_cast<Operator>(sum->getOperand(1-side));
    if(candidate && cast && cast->getOpcode()==Instruction::PtrToInt) {
      load=candidate;templateAddress=cast->getOperand(0);break;
    }
  }
  if(!load || load->isVolatile() || load->isAtomic() || !load->getType()->isIntegerTy(64))return {};
  auto *slot=dyn_cast<GEPOperator>(load->getPointerOperand());
  auto *array=slot ? dyn_cast<ArrayType>(slot->getSourceElementType()):nullptr;
  if(!slot || slot->getPointerOperand()!=offsets || !array ||
      !array->getElementType()->isIntegerTy(64) || slot->getNumIndices()!=2)return {};
  auto first=slot->idx_begin();auto *zero=dyn_cast<ConstantInt>(first->get());
  if(!zero || !zero->isZero())return {};
  Value *cpu=(++first)->get();
  if(auto *extension=dyn_cast<CastInst>(cpu))
    if((extension->getOpcode()==Instruction::SExt || extension->getOpcode()==Instruction::ZExt) &&
        extension->getSrcTy()->isIntegerTy() && extension->getSrcTy()->getIntegerBitWidth()<=32)
      cpu=extension->getOperand(0);
  if(!cpu->getType()->isIntegerTy())return {};
  if(cpu->getType()->getIntegerBitWidth()>32 &&
      (cpu->getType()->getIntegerBitWidth()>64 ||
       computeKnownBits(cpu,address.getModule()->getDataLayout()).getMaxValue().getActiveBits()>32))return {};
  return CpuInstanceExpression{templateAddress,cpu};
}
} // namespace ebpfos
