// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Support/DivisionByConstantInfo.h"
#include "llvm/TargetParser/Triple.h"
namespace ebpfos {
// LLVM's BPF cost model treats DIV as one instruction; x86 JIT expands it
// into register saves and hardware division even for a constant divisor.
// For an unsigned i32 non-add reciprocal, one ordinary i64 product and shift
// give the exact quotient for every input. Leave zero, powers of two, signed,
// wide and add-correction cases to their existing lowering.
inline unsigned lowerConstantWordDivision(llvm::Module &module) {
  using namespace llvm;
  if (!Triple(module.getTargetTriple()).isBPF())return 0;
  SmallVector<BinaryOperator *,8> work;
  for (Function &function:module)for (Instruction &instruction:instructions(function))
    if (auto *op=dyn_cast<BinaryOperator>(&instruction);op &&
        op->getOpcode()==Instruction::UDiv && op->getType()->isIntegerTy(32))work.push_back(op);
  unsigned changed=0;
  for (auto *op:work) {
    auto *divisor=dyn_cast<ConstantInt>(op->getOperand(1));
    if (!divisor || divisor->isZero() || divisor->getValue().isPowerOf2())continue;
    auto reciprocal=UnsignedDivisionByConstantInfo::get(divisor->getValue(),0,false);
    if (reciprocal.IsAdd || reciprocal.PreShift)continue;
    IRBuilder<> b(op);b.SetCurrentDebugLocation(op->getDebugLoc());
    Value *word=b.CreateZExt(op->getOperand(0),b.getInt64Ty());
    Value *product=b.CreateMul(word,b.getInt64(reciprocal.Magic.getZExtValue()));
    Value *quotient=b.CreateTrunc(b.CreateLShr(product,32+reciprocal.PostShift),b.getInt32Ty());
    op->replaceAllUsesWith(quotient);op->eraseFromParent();++changed;
  }
  return changed;
}
} // namespace ebpfos
