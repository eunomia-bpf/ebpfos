// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "source_assembly_value_effects.h"
#include "llvm/IR/InstIterator.h"

namespace ebpfos {
// A source CFG can enumerate normal returns only for the retained definition.
// Inline assembly must preserve that CFG, including the stack pointer. A last
// store cannot repair a hidden return/jump before it. This is a control proof,
// conservative about memory effects: an unbounded assembly store could also
// change a return slot, even without an RSP assignment. Require the complete
// existing value-preservation proof, not just MC branch flags. Nothing grants
// lifetime or read rights.
inline bool sourceRetainedDefinition(const llvm::Function &function) {
  return !function.isDeclarationForLinker() && !function.isInterposable() &&
      !function.hasFnAttribute(llvm::Attribute::Naked);
}
inline bool sourceNormalReturnsClosed(llvm::Function &function) {
  if(!sourceRetainedDefinition(function))return false;
  for(llvm::Instruction &instruction:llvm::instructions(function))
    if(auto *call=llvm::dyn_cast<llvm::CallBase>(&instruction);
        call && call->isInlineAsm() && !sourceAssemblyPreservesValues(*call))return false;
  return true;
}
} // namespace ebpfos
