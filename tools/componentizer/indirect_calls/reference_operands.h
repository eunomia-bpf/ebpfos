// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/Instructions.h"

namespace ebpfos {
// A symbol may be a machine-code immediate or part of a call's control
// interface. Those operands are not ordinary address data: replacing a
// constant symbol with a getter's SSA result changes their contract.
inline bool functionReferenceDataOperand(llvm::Use &use) {
  auto *instruction=llvm::dyn_cast<llvm::Instruction>(use.getUser());
  if(!instruction || instruction->isEHPad())return false;
  if(auto *call=llvm::dyn_cast<llvm::CallBase>(instruction)) {
    if(call->isInlineAsm() || call->hasOperandBundles() || !call->isArgOperand(&use))return false;
    if(call->paramHasAttr(call->getArgOperandNo(&use),llvm::Attribute::ImmArg))return false;
  }
  return true;
}
}
