// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Instructions.h"

namespace ebpfos {
// This exact tied-register asm emits no instruction and returns its input.
// Its sideeffect flag retains a dependency on the checked CFG path. Following
// the value preserves its original type/address/field obligations; it creates
// no pointer, extent, lifetime or non-NULL fact.
inline llvm::Value *addressDependencyInput(llvm::Value *value) {
  using namespace llvm;
  auto *call=dyn_cast<CallInst>(value);
  if (!call || !call->getType()->isPointerTy() || call->arg_size()!=1 ||
      call->hasOperandBundles() || call->getArgOperand(0)->getType()!=call->getType())return nullptr;
  auto *identity=dyn_cast<InlineAsm>(call->getCalledOperand());
  return identity && identity->hasSideEffects() && identity->getAsmString().empty() &&
      identity->getConstraintString()=="=r,0" ? call->getArgOperand(0) : nullptr;
}
}
