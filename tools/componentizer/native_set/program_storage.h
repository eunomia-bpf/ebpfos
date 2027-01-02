// SPDX-License-Identifier: GPL-2.0-only OR MIT
#pragma once
#include "../idioms/source_initializer_witnesses.h"
#include "llvm/IR/GlobalVariable.h"
#include "llvm/IR/DebugInfoMetadata.h"

namespace ebpfos {
// Upstream BPF consumes these scalar declarations as CO-RE relocation
// constants. They name no Linux allocation and allocate no program memory.
inline bool isBPFFieldRelocation(llvm::GlobalVariable &global) {
 return global.isDeclaration() && global.getValueType()->isIntegerTy(64) &&
   global.hasAttribute("btf_ama") &&
   llvm::isa_and_nonnull<llvm::DICompositeType>(global.getMetadata("llvm.preserve.access.index"));
}

// A generated load caller owns its initialized map inputs. They are not
// references to Linux allocations, and grant no pointee or argument contract.
// Keep that allocation role when the caller precedes source lowering.
inline void describeProgramStorage(llvm::GlobalVariable &global) {
  global.setMetadata("ebpfos.program.storage",
      llvm::MDNode::get(global.getContext(), {}));
}
inline bool isProgramStorage(llvm::GlobalVariable &global) {
  auto *role=global.getMetadata("ebpfos.program.storage");
  if(!role || role->getNumOperands() || !global.hasLocalLinkage() ||
      !global.hasInitializer() || global.getAddressSpace() || global.isThreadLocal())
    return false;
  llvm::SmallVector<llvm::DIGlobalVariableExpression *,2> source;
  sourceGlobalDebug(global,source);
  // A source allocation cannot acquire the generated caller's role.
  return source.empty();
}
}
