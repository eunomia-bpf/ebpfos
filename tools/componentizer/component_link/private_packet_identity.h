// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <llvm/Analysis/ValueTracking.h>
#include <llvm/IR/InlineAsm.h>
#include <llvm/IR/InstIterator.h>

namespace component_link {
// Read lowering uses an empty tied-register asm to keep checks on kernel
// addresses in place. A register-entry packet is compiler-owned stack storage:
// the exact identity operation can be folded there before ordinary inlining
// and SROA. No source object, memory clobber or executable asm is folded.
inline unsigned foldPrivatePacketIdentities(llvm::Function &function,
                                           llvm::AllocaInst &packet) {
  using namespace llvm;
  unsigned count=0;
  bool changed;
  do {
    changed=false;
    SmallVector<CallInst *,8> remove;
    for(auto &instruction:instructions(function)) {
      auto *call=dyn_cast<CallInst>(&instruction);
      auto *assembly=call ? dyn_cast<InlineAsm>(call->getCalledOperand()):nullptr;
      if(!assembly || !assembly->getAsmString().empty() ||
          assembly->getConstraintString()!="=r,0" || assembly->isAlignStack() ||
          assembly->canThrow() || call->arg_size()!=1 ||
          !call->getType()->isPointerTy() ||
          call->getType()!=call->getArgOperand(0)->getType() ||
          getUnderlyingObject(call->getArgOperand(0))!=&packet)continue;
      call->replaceAllUsesWith(call->getArgOperand(0));remove.push_back(call);
    }
    for(auto *call:remove)call->eraseFromParent();
    count+=remove.size();changed=!remove.empty();
  } while(changed);
  return count;
}
}
