// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "idioms/source_initializer_witnesses.h"
#include "llvm/IR/GlobalVariable.h"

namespace ebpfos {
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
