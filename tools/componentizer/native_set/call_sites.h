// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/Function.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/GlobalAlias.h"
#include "llvm/IR/Module.h"

namespace ebpfos::native_set {
// The checked importer validates calls whose called operand strips to this
// source. Follow that same relation through pointer casts/zero GEPs, rather
// than scanning every image instruction again for each native symbol.
inline llvm::SmallVector<llvm::CallBase *, 8>
directCallSites(llvm::Function &source) {
  llvm::SmallVector<llvm::User *, 16> pending(source.user_begin(), source.user_end());
  llvm::SmallPtrSet<llvm::User *, 32> seen;
  llvm::SmallVector<llvm::CallBase *, 8> calls;
  while (!pending.empty()) {
    auto *user = pending.pop_back_val();
    if (!seen.insert(user).second) continue;
    if (auto *call = llvm::dyn_cast<llvm::CallBase>(user))
      if (call->getCalledOperand()->stripPointerCasts() == &source)
        calls.push_back(call);
    if (user->getType()->isPointerTy() && user->stripPointerCasts() == &source)
      pending.append(user->user_begin(), user->user_end());
  }
  return calls;
}

inline llvm::SmallPtrSet<llvm::Function *, 16>
definitionAliasTargets(llvm::Module &module) {
  llvm::SmallPtrSet<llvm::Function *, 16> targets;
  for (auto &alias : module.aliases())
    if (auto *function = llvm::dyn_cast_or_null<llvm::Function>(alias.getAliaseeObject()))
      targets.insert(function);
  return targets;
}

inline void replaceNativeSource(llvm::Function &source, llvm::Function &target) {
  assert(&source != &target);
  source.replaceAllUsesWith(&target);
  source.setSubprogram(nullptr);
  // Keeping an unused internal declaration after deleting its body makes
  // LLVM IR invalid. Source/native identity survives in the import metadata.
  source.eraseFromParent();
}
} // namespace ebpfos::native_set
